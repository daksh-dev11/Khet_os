"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import type { Envelope, GateState, Locale, PlanCompiled, PlotSection, CropSection, WeatherSection, SoilSection, KvkSection, ResourcesSection, HydraulicsSection, SubsidySection } from "@/types/khet";
import { ApiError, setSessionId } from "./api";
import { loadLocale, setLocale } from "./i18n";

export interface Snapshot {
  session_id: string; preset_id: string | null;
  plot: PlotSection | null; crop: CropSection | null; weather: WeatherSection | null;
  soil: SoilSection | null; kvk: KvkSection | null; resources: ResourcesSection | null;
  hydraulics: HydraulicsSection | null; subsidy: SubsidySection | null;
  plan: PlanCompiled | null; gates: Record<string, GateState>;
  stage_updated_at: string | null; simProfile: unknown | null;
}
function emptySnapshot(): Snapshot {
  return { session_id: crypto.randomUUID(), preset_id: null, plot:null,crop:null,weather:null,soil:null,kvk:null,resources:null,hydraulics:null,subsidy:null,plan:null,gates:{},stage_updated_at:null,simProfile:null };
}
interface ContextValue {
  locale: Locale; snapshot: Snapshot; activePresetId: string|null; online:boolean;
  setLocale: (locale:Locale)=>void; applyEnvelope:(env:Envelope<unknown>)=>void;
  callStage:<T>(fn:()=>Promise<Envelope<T>>)=>Promise<Envelope<T>|null>;
  resetSession:()=>void; loading:boolean; error:string|null;
}
const Context = createContext<ContextValue|null>(null);

export function SessionProvider({children}:{children:ReactNode}) {
  const [locale, updateLocale] = useState<Locale>(() => typeof window !== "undefined" && localStorage.getItem("khet_locale")==="hi" ? "hi" : "en");
  const [snapshot, setSnapshot] = useState<Snapshot>(emptySnapshot);
  const [online, setOnline] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string|null>(null);

  useEffect(() => {
    setOnline(navigator.onLine);
    const restore = () => setOnline(navigator.onLine);
    window.addEventListener("online", restore); window.addEventListener("offline", restore);
    const raw = localStorage.getItem("khet_snapshot_v1");
    if (raw) {
      try { const restored = JSON.parse(raw) as Snapshot; setSnapshot(restored); setSessionId(restored.session_id); } catch { localStorage.removeItem("khet_snapshot_v1"); }
    }
    void loadLocale(locale).then(() => setLocale(locale));
    return () => { window.removeEventListener("online", restore); window.removeEventListener("offline", restore); };
  }, []);

  useEffect(() => { localStorage.setItem("khet_snapshot_v1", JSON.stringify(snapshot)); setSessionId(snapshot.session_id); }, [snapshot]);

  const changeLocale = useCallback((value:Locale) => { updateLocale(value); setLocale(value); void loadLocale(value); }, []);
  const applyEnvelope = useCallback((env:Envelope<unknown>) => {
    setSnapshot((old) => {
      const next = { ...old };
      const data = env.data as Record<string, unknown>;
      for (const section of ["plot","crop","weather","soil","kvk","resources","hydraulics","subsidy","plan","simProfile"]) {
        const value = data[section];
        if (value !== null && value !== undefined) {
          const oldValue = (next as unknown as Record<string,unknown>)[section];
          if (oldValue && typeof oldValue === "object" && typeof value === "object") {
            const merged: Record<string,unknown> = { ...(oldValue as Record<string,unknown>) };
            for (const [key, item] of Object.entries(value as Record<string,unknown>)) if (item !== null) merged[key] = item;
            (next as unknown as Record<string,unknown>)[section] = merged;
          } else (next as unknown as Record<string,unknown>)[section] = value;
        }
      }
      next.gates = env.gates;
      next.stage_updated_at = env.stage_updated_at;
      return next;
    });
  }, []);
  const callStage = useCallback(async <T,>(fn:()=>Promise<Envelope<T>>) => {
    setLoading(true); setError(null);
    try { const env = await fn(); applyEnvelope(env); return env; }
    catch (cause) { setError(cause instanceof ApiError ? cause.code : "REQUEST_VALIDATION_FAILED"); return null; }
    finally { setLoading(false); }
  }, [applyEnvelope]);
  const resetSession = useCallback(() => {
    const fresh = emptySnapshot(); setSnapshot(fresh); setSessionId(fresh.session_id); localStorage.removeItem("khet_snapshot_v1");
  }, []);
  const value = useMemo(() => ({
    locale, snapshot, activePresetId:snapshot.preset_id, online, setLocale:changeLocale,
    applyEnvelope, callStage, resetSession, loading, error,
  }), [locale,snapshot,online,changeLocale,applyEnvelope,callStage,resetSession,loading,error]);
  return <Context.Provider value={value}>{children}</Context.Provider>;
}
export function useKhet() {
  const value = useContext(Context);
  if (!value) throw new Error("useKhet used outside SessionProvider");
  return value;
}
