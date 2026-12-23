import type { AuditRetrofitRequest, CopilotAnswer, GateState, GateSubmitBody, HydraulicsRequest, KvkNearestRequest, Locale, PlotAnalyzeRequest, PresetApplyResponse, SimulatorProfileResponse, SoilClassifyRequest, SubsidyMatchRequest, TelemetryLatestResponse } from "@/types/khet";
interface ApiEnvelope<T> { data:T; gates:Record<string,GateState>; stage_updated_at:Record<string,string>; server_time:string }

export class ApiError extends Error {
  constructor(public status: number, public code: string, public field: string | null = null, public details: Record<string, unknown> = {}) {
    super(code);
  }
}
const base = process.env.NEXT_PUBLIC_API_BASE ?? (
  process.env.NODE_ENV === "production"
    ? "https://khet-os-api.onrender.com"
    : "http://localhost:8000"
);
export const SESSION_RECOVERY_EVENT = "khet-session-recovery";

const WAKE_TIMEOUT_MS = 30_000;
const WAKE_RETRY_DELAYS_MS = [2_000, 4_000, 8_000];

export function safeUuid(): string {
  const cryptoObject = globalThis.crypto;
  if (typeof cryptoObject?.randomUUID === "function") return cryptoObject.randomUUID();
  const bytes = new Uint8Array(16);
  cryptoObject.getRandomValues(bytes);
  bytes[6] = (bytes[6] & 0x0f) | 0x40;
  bytes[8] = (bytes[8] & 0x3f) | 0x80;
  const hex = Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
  return `${hex.slice(0,8)}-${hex.slice(8,12)}-${hex.slice(12,16)}-${hex.slice(16,20)}-${hex.slice(20)}`;
}
function deviceId() {
  let value = localStorage.getItem("khet_device_id");
  if (!value) { value = safeUuid(); localStorage.setItem("khet_device_id", value); }
  return value;
}
export function sessionId() {
  let value = localStorage.getItem("khet_session_id");
  if (!value) { value = safeUuid(); localStorage.setItem("khet_session_id", value); }
  return value;
}
export function setSessionId(value: string) { localStorage.setItem("khet_session_id", value); }
async function request<T>(path: string, init: RequestInit, wakingServer = false): Promise<T> {
  const maxAttempts = wakingServer ? WAKE_RETRY_DELAYS_MS.length + 1 : 1;
  for (let attempt = 0; attempt < maxAttempts; attempt += 1) {
    const controller = wakingServer ? new AbortController() : undefined;
    const timeout = controller
      ? setTimeout(() => controller.abort(), WAKE_TIMEOUT_MS)
      : undefined;
    let response: Response | undefined;
    let failure: unknown;
    let failed = false;
    try {
      response = await fetch(`${base}${path}`, {
        ...init,
        signal: controller?.signal ?? init.signal,
        headers: {
          "Content-Type": "application/json",
          "X-Device-Id": deviceId(),
          "X-Session-Id": sessionId(),
          ...init.headers,
        },
      });
    } catch (cause) {
      failed = true;
      failure = cause instanceof TypeError
        ? new ApiError(503, "OFFLINE_NO_RECOMPUTE")
        : cause instanceof Error && cause.name === "AbortError"
          ? new ApiError(503, "SERVER_WAKE_TIMEOUT")
          : cause;
    } finally {
      if (timeout !== undefined) clearTimeout(timeout);
    }

    if (failed) {
      if (
        wakingServer &&
        attempt < WAKE_RETRY_DELAYS_MS.length &&
        failure instanceof ApiError &&
        (failure.status === 502 || failure.status === 503)
      ) {
        await new Promise((resolve) => setTimeout(resolve, WAKE_RETRY_DELAYS_MS[attempt]));
        continue;
      }
      throw failure;
    }
    if (!response) throw new ApiError(503, "SERVER_WAKE_FAILED");
    if (!response.ok) {
      let payload: {error?:{code?:string;field?:string|null;details?:Record<string,unknown>}} | null = null;
      try { payload = await response.json(); } catch { payload = null; }
      const code = payload?.error?.code ?? "REQUEST_VALIDATION_FAILED";
      if (
        typeof window !== "undefined" &&
        ((response.status === 409 && code === "GATE_UPSTREAM_LOCKED") ||
          (response.status === 403 && code === "SESSION_FORBIDDEN"))
      ) {
        window.dispatchEvent(new Event(SESSION_RECOVERY_EVENT));
      }
      const error = new ApiError(
        response.status,
        code,
        payload?.error?.field ?? null,
        payload?.error?.details ?? {},
      );
      if (
        wakingServer &&
        attempt < WAKE_RETRY_DELAYS_MS.length &&
        (response.status === 502 || response.status === 503)
      ) {
        await new Promise((resolve) => setTimeout(resolve, WAKE_RETRY_DELAYS_MS[attempt]));
        continue;
      }
      throw error;
    }
    return response.json() as Promise<T>;
  }
  throw new ApiError(503, "SERVER_WAKE_FAILED");
}
export const post = <T>(path: string, body: unknown): Promise<T> => request<T>(path, { method: "POST", body: JSON.stringify(body) });
export const get = <T>(path: string): Promise<T> => request<T>(path, { method: "GET" });

export const analyzePlot = (body: PlotAnalyzeRequest) => post<ApiEnvelope<{plot:unknown;crop:unknown;weather:unknown}>>("/v1/plot/analyze", body);
export const kvkNearest = (body: KvkNearestRequest) => post<ApiEnvelope<{kvk:unknown;soil:unknown}>>("/v1/kvk/nearest", body);
export const soilClassify = (body: SoilClassifyRequest) => post<ApiEnvelope<{soil:unknown}>>("/v1/soil/classify", body);
export const auditRetrofit = (body: AuditRetrofitRequest) => post<ApiEnvelope<{resources:unknown}>>("/v1/audit/retrofit", body);
export const hydraulicsCheck = (body: HydraulicsRequest) => post<ApiEnvelope<{hydraulics:unknown}>>("/v1/hydraulics/check", body);
export const subsidyMatch = (body: SubsidyMatchRequest) => post<ApiEnvelope<{subsidy:unknown}>>("/v1/subsidy/match", body);
export const compilePlan = () => post<ApiEnvelope<{plan:unknown}>>("/v1/plan/compile", {});
export const simulatorProfile = () => post<ApiEnvelope<{plan:{simulator_profile:SimulatorProfileResponse}}>>("/v1/simulator/profile", {});
export const getTelemetryLatest = () => request<TelemetryLatestResponse | null>("/v1/telemetry/latest", { method: "GET" }, true);
export const submitGate = (gateId: string, body: GateSubmitBody) => post<ApiEnvelope<{gate:unknown;plan_status:string|null}>>(`/v1/gates/${gateId}/submit`, body);
export const applyPreset = (presetId: string, stage: number) => post<PresetApplyResponse>(`/v1/presets/${presetId}/apply?stage=${stage}`, {});
export const copilotAsk = (question: string, locale: Locale) => post<CopilotAnswer>("/v1/copilot/ask", {locale, question});
export const health = () => request<{data_version:string;server_time:string}>("/v1/health", { method: "GET" }, true);
