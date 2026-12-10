from __future__ import annotations

import datetime as dt

from app.models.common import BilingualText


def _add_minutes(clock: str, minutes: int) -> str:
    hour, minute = (int(x) for x in clock.split(":"))
    total = hour * 60 + minute + minutes
    total %= 24 * 60
    return f"{total // 60:02d}:{total % 60:02d}"


def irrigation_schedule(session: dict) -> tuple[list[dict], list[str]]:
    hyd = session["hydraulics"]
    zones = session["plan"].get("zones", [])
    effective_minutes = hyd["effective_run_hours"] * 60
    total = sum(float(z["run_minutes"]) for z in zones)
    flags = []
    scale = 1.0
    if total > effective_minutes:
        scale = effective_minutes / total
        if hyd["deficit_resolution"] == "accept_deficit_irrigation":
            flags.append("DEFICIT_IRRIGATION")
        else:
            flags.append("SCHEDULE_SCALED")

    schedule = []
    cumulative = 0
    for zone in zones:
        run_minutes = float(zone["run_minutes"]) * scale
        start = _add_minutes(hyd["power_start_local"], int(cumulative))
        schedule.append({
            "zone_id": zone["zone_id"],
            "start_time_local": start,
            "run_minutes": run_minutes,
        })
        cumulative += run_minutes
    return schedule, flags


def schedule_7d(data, clock) -> list[dict]:
    owners = [
        "farmer",
        "mandi_and_farmer",
        "farmer",
        "electrician",
        "farmer_and_electrician",
        "farmer",
        "farmer",
    ]
    plan_text_en = data.i18n["en"]["plan_text"]
    plan_text_hi = data.i18n["hi"]["plan_text"]
    result = []
    today = clock.today_ist()
    for day in range(1, 8):
        title_en = plan_text_en[f"schedule.{day}.title"]
        title_hi = plan_text_hi[f"schedule.{day}.title"]
        tasks = []
        number = 1
        while f"schedule.{day}.task.{number}" in plan_text_en:
            key = f"schedule.{day}.task.{number}"
            tasks.append(BilingualText(en=plan_text_en[key], hi=plan_text_hi[key]).dump())
            number += 1
        result.append({
            "day": day,
            "date": today + dt.timedelta(days=day),
            "owner": owners[day - 1],
            "title_en": title_en,
            "title_hi": title_hi,
            "tasks": tasks,
        })
    return result
