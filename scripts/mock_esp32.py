#!/usr/bin/env python3
"""Send simulated ESP32 telemetry to a compiled Khet-OS session."""

from __future__ import annotations

import argparse
import json
import math
import queue
import sys
import threading
import time
import uuid
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


SEND_INTERVAL_SECONDS = 3.0
DEFAULT_BASE_URL = "http://localhost:8000"
ALLOWED_BASE_URLS = (
    "https://khet-os-api.onrender.com",
    "http://localhost:8000",
)


class ApiRequestError(RuntimeError):
    pass


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Send simulated ESP32 telemetry to a compiled Khet-OS session."
    )
    parser.add_argument("--device-id", help="Device UUID; prompted for if omitted")
    parser.add_argument("--session-id", help="Session UUID; prompted for if omitted")
    parser.add_argument(
        "--base-url",
        choices=ALLOWED_BASE_URLS,
        default=DEFAULT_BASE_URL,
        help="Khet-OS API base URL (default: local API)",
    )
    return parser.parse_args()


def prompt_uuid(label: str, supplied: str | None) -> str:
    value = supplied if supplied is not None else input(f"{label} UUID: ").strip()
    try:
        return str(uuid.UUID(value))
    except ValueError as exc:
        raise ValueError(f"{label} must be a valid UUID.") from exc


def api_request(
    base_url: str,
    path: str,
    method: str,
    headers: dict[str, str],
    body: dict[str, object] | None = None,
) -> dict[str, object]:
    data = None if body is None else json.dumps(body).encode("utf-8")
    request = Request(
        f"{base_url.rstrip('/')}{path}",
        data=data,
        headers=headers,
        method=method,
    )
    try:
        with urlopen(request, timeout=15) as response:
            response_body = response.read().decode("utf-8")
            return json.loads(response_body)
    except HTTPError as exc:
        details = exc.read().decode("utf-8", errors="replace")
        raise ApiRequestError(f"{method} {path}: HTTP {exc.code}: {details}") from exc
    except URLError as exc:
        raise ApiRequestError(f"{method} {path}: {exc.reason}") from exc
    except json.JSONDecodeError as exc:
        raise ApiRequestError(f"{method} {path}: API returned invalid JSON.") from exc


def load_profile(base_url: str, headers: dict[str, str]) -> dict[str, float]:
    response = api_request(
        base_url,
        "/v1/simulator/profile",
        "POST",
        headers,
        {},
    )
    try:
        profile = response["data"]["plan"]["simulator_profile"]
        dry_run_threshold = float(profile["dry_run_threshold_a"])
        overcurrent_threshold = float(profile["overcurrent_threshold_a"])
        expected_flow = float(profile["expected_flow_lph"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ApiRequestError(
            "Simulator profile response is missing numeric thresholds; "
            "compile the plan and try again."
        ) from exc
    if (
        not all(
            math.isfinite(value)
            for value in (dry_run_threshold, overcurrent_threshold, expected_flow)
        )
        or dry_run_threshold <= 0
        or overcurrent_threshold <= dry_run_threshold
        or expected_flow <= 0
    ):
        raise ApiRequestError("Simulator profile contains invalid thresholds.")
    return {
        "dry_run_threshold_a": dry_run_threshold,
        "overcurrent_threshold_a": overcurrent_threshold,
        "expected_flow_lph": expected_flow,
    }


def telemetry_for(command: str, profile: dict[str, float]) -> dict[str, object]:
    dry_run_threshold = profile["dry_run_threshold_a"]
    overcurrent_threshold = profile["overcurrent_threshold_a"]
    expected_flow = profile["expected_flow_lph"]
    current_by_command = {
        "n": (dry_run_threshold + overcurrent_threshold) / 2,
        "d": max(0.0, dry_run_threshold - 0.1),
        "o": overcurrent_threshold + max(0.1, overcurrent_threshold * 0.1),
    }
    return {
        "current_a": round(current_by_command[command], 2),
        "flow_lph": 0.0 if command == "d" else round(expected_flow, 2),
        "voltage_v": 230.0,
        "soil_moisture_pct": 45.0,
        "valve_id": "V1",
        "source": "esp32",
    }


def read_commands(commands: queue.Queue[str]) -> None:
    while True:
        try:
            command = input("Command [n=normal, d=dry_run, o=overcurrent, q=quit]: ")
        except EOFError:
            commands.put("q")
            return
        commands.put(command.strip().lower())


def run(base_url: str, device_id: str, session_id: str) -> int:
    headers = {
        "Content-Type": "application/json",
        "X-Device-Id": device_id,
        "X-Session-Id": session_id,
    }
    profile = load_profile(base_url, headers)
    print(
        "Profile thresholds: "
        f"dry_run={profile['dry_run_threshold_a']:.2f} A, "
        f"overcurrent={profile['overcurrent_threshold_a']:.2f} A"
    )
    print("Sending telemetry every 3 seconds. Set a mode with n, d, or o; q exits.")

    commands: queue.Queue[str] = queue.Queue()
    input_thread = threading.Thread(target=read_commands, args=(commands,), daemon=True)
    input_thread.start()
    command = "n"
    next_send = time.monotonic()
    while True:
        wait_seconds = max(0.0, next_send - time.monotonic())
        try:
            updated_command = commands.get(timeout=wait_seconds)
            if updated_command == "q":
                return 0
            if updated_command in {"n", "d", "o"}:
                command = updated_command
                print(f"Mode set to {command}.")
            else:
                print("Use n, d, o, or q.")
            continue
        except queue.Empty:
            pass

        payload = telemetry_for(command, profile)
        result = api_request(
            base_url,
            "/v1/telemetry/ingest",
            "POST",
            headers,
            payload,
        )
        print(
            f"Sent {command}: current={payload['current_a']} A, "
            f"flow={payload['flow_lph']} L/h; "
            f"fault={result.get('fault')}; received_at={result.get('received_at')}"
        )
        next_send = time.monotonic() + SEND_INTERVAL_SECONDS


def main() -> int:
    args = parse_args()
    try:
        device_id = prompt_uuid("Device", args.device_id)
        session_id = prompt_uuid("Session", args.session_id)
        return run(args.base_url, device_id, session_id)
    except ValueError as exc:
        print(f"Invalid input: {exc}", file=sys.stderr)
        return 2
    except ApiRequestError as exc:
        print(f"API error: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nStopped.")
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
