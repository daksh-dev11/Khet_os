"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import type { Envelope, GateState, Locale, PlanCompiled, PlotSection, CropSection, WeatherSection, SoilSection, KvkSection, ResourcesSection, HydraulicsSection, SubsidySection, PresetApplyResponse } from "@/types/khet";
import { ApiError, applyPreset as requestPreset, safeUuid, setSessionId } from "./api";
import { loadLocale, setLocale } from "./i18n";

export interface Snapshot {
  session_id: string; preset_id: string | null;
  plot: PlotSection | null; crop: CropSection | null; weather: WeatherSection | null;
  soil: SoilSection | null; kvk: KvkSection | null; resources: ResourcesSection | null;
  hydraulics: HydraulicsSection | null; subsidy: SubsidySection | null;
  plan: PlanCompiled | null; gates: Record<string, GateState>;
  stage_updated_at: Record<string, string> | null; simProfile: unknown | null;
}
function emptySnapshot(): Snapshot {
  return { session_id: safeUuid(), preset_id: null, plot:null,crop:null,weather:null,soil:null,kvk:null,resources:null,hydraulics:null,subsidy:null,plan:null,gates:{},stage_updated_at:null,simProfile:null };
}
function sameStageUpdatedAt(left: Record<string, string> | null, right: Record<string, string> | null): boolean {
  if (left === right) return true;
  if (!left || !right) return false;
  const keys = Object.keys(left);
  return keys.length === Object.keys(right).length && keys.every((key) => left[key] === right[key]);
}
interface ContextValue {
  locale: Locale; snapshot: Snapshot; activePresetId: string|null; online:boolean; i18nVersion:number;
  setLocale: (locale:Locale)=>void; applyEnvelope:(env:Envelope<unknown> & {preset_id?:string})=>Promise<void>;
  applyPreset:(presetId:string,stage:number)=>Promise<PresetApplyResponse>;
  callStage:<T>(fn:()=>Promise<Envelope<T>>)=>Promise<Envelope<T>|null>;
  resetSession:()=>void; loading:boolean; ready:boolean; error:string|null;
}
const Context = createContext<ContextValue|null>(null);

export function SessionProvider({children}:{children:ReactNode}) {
  const [locale, updateLocale] = useState<Locale>(() => typeof window !== "undefined" && localStorage.getItem("khet_locale")==="hi" ? "hi" : "en");
  const [snapshot, setSnapshot] = useState<Snapshot>(emptySnapshot);
  const [online, setOnline] = useState(true);
  const [loading, setLoading] = useState(false);
  const [ready, setReady] = useState(false);
  const [error, setError] = useState<string|null>(null);
  const pendingSnapshotCommits = useRef<Array<{stage_updated_at:Record<string,string>;resolve:()=>void}>>([]);
  const readyWaiters = useRef<Array<()=>void>>([]);
  const [i18nVersion,setI18nVersion] = useState(0);

  useEffect(() => {
    setOnline(navigator.onLine);
    const restore = () => setOnline(navigator.onLine);
    window.addEventListener("online", restore); window.addEventListener("offline", restore);
    const raw = localStorage.getItem("khet_snapshot_v1");
    if (raw) {
      try { const restored = JSON.parse(raw) as Snapshot; setSnapshot(restored); setSessionId(restored.session_id); } catch { localStorage.removeItem("khet_snapshot_v1"); }
    }
    setReady(true);
    return () => { window.removeEventListener("online", restore); window.removeEventListener("offline", restore); };
  }, []);

  useEffect(() => {
    if (!ready) return;
    localStorage.setItem("khet_snapshot_v1", JSON.stringify(snapshot));
    setSessionId(snapshot.session_id);
    readyWaiters.current.splice(0).forEach((resolve) => resolve());
    pendingSnapshotCommits.current = pendingSnapshotCommits.current.filter((pending) => {
      if (!sameStageUpdatedAt(pending.stage_updated_at, snapshot.stage_updated_at)) return true;
      pending.resolve();
      return false;
    });
  }, [snapshot,ready]);

  useEffect(() => {
    let active = true;
    void (async () => {
      await loadLocale("en");
      if (!active) return;
      if (locale === "hi") await loadLocale("hi");
      if (!active) return;
      setLocale(locale);
      setI18nVersion((version)=>version+1);
    })();
    return () => { active = false; };
  }, [locale]);
  const changeLocale = useCallback((value:Locale) => { updateLocale(value); }, []);
  const waitForReady = useCallback(() => ready
    ? Promise.resolve()
    : new Promise<void>((resolve) => readyWaiters.current.push(resolve)), [ready]);
  const applyEnvelope = useCallback((env:Envelope<unknown> & {preset_id?:string}) => new Promise<void>((resolve) => {
    pendingSnapshotCommits.current.push({stage_updated_at:env.stage_updated_at,resolve});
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
      if (env.preset_id !== undefined) next.preset_id = env.preset_id;
      next.gates = env.gates;
      next.stage_updated_at = env.stage_updated_at;
      return next;
    });
  }), []);
  const commitPreset = useCallback(async (presetId:string, stage:number) => {
    await waitForReady();
    const env = await requestPreset(presetId, stage);
    await applyEnvelope(env);
    return env;
  }, [applyEnvelope,waitForReady]);
  const callStage = useCallback(async <T,>(fn:()=>Promise<Envelope<T>>) => {
    setLoading(true); setError(null);
    try { const env = await fn(); await applyEnvelope(env); return env; }
    catch (cause) { setError(cause instanceof ApiError ? cause.code : "REQUEST_VALIDATION_FAILED"); return null; }
    finally { setLoading(false); }
  }, [applyEnvelope]);
  const resetSession = useCallback(() => {
    const fresh = emptySnapshot(); setSnapshot(fresh); setSessionId(fresh.session_id); localStorage.removeItem("khet_snapshot_v1");
  }, []);
  const value = useMemo(() => ({
    locale, snapshot, activePresetId:snapshot.preset_id, online, i18nVersion, setLocale:changeLocale,
    applyEnvelope, applyPreset:commitPreset, callStage, resetSession, loading, ready, error,
  }), [locale,snapshot,online,i18nVersion,changeLocale,applyEnvelope,commitPreset,callStage,resetSession,loading,ready,error]);
  return <Context.Provider value={value}>{children}</Context.Provider>;
}
export function useKhet() {
  const value = useContext(Context);
  if (!value) throw new Error("useKhet used outside SessionProvider");
  return value;
}
