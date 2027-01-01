"use client";
import { useEffect, useState } from "react";
import type { SimulatorProfile } from "@/types/khet";
import { useSimulator } from "@/lib/sim/useSimulator";
import { fmtAmp, fmtLph } from "@/lib/format";
import { t } from "@/lib/i18n";
import { ApiError, getTelemetryLatest } from "@/lib/api";
import { simPanel,simHead,simTitle,simDevice,simReadout,simLabel,simValue,simUnit,relayClosed,relayTripped,simBtn,simInject,simLog } from "@/lib/ui";
import type { TelemetryLatestResponse } from "@/types/khet";
import { useKhet } from "@/lib/session";
import { IconCheck } from "./icons";
import { Notice } from "./Notice";

export function SimulatorPanel({profile,onTested}:{profile:SimulatorProfile|null;onTested:(value:boolean)=>void}) {
 const {state,dispatch}=useSimulator(profile);
 const {locale}=useKhet();
 const [liveHardware,setLiveHardware]=useState(false);
 const [telemetry,setTelemetry]=useState<TelemetryLatestResponse|null>(null);
 const [telemetryUnavailable,setTelemetryUnavailable]=useState(false);
 useEffect(()=>{
  if(!liveHardware)return;
  let active=true;
  let polling=false;
  const poll=async()=>{
   if(polling)return;
   polling=true;
   try {
    const latest=await getTelemetryLatest();
    if(active){setTelemetry(latest);setTelemetryUnavailable(false);}
   } catch(cause) {
    if(active){
     setTelemetry(null);
     setTelemetryUnavailable(true);
     if(!(cause instanceof ApiError))console.error("Live telemetry request failed",cause);
    }
   } finally {polling=false;}
  };
  void poll();
  const interval=window.setInterval(()=>void poll(),3000);
  return ()=>{active=false;window.clearInterval(interval);};
 },[liveHardware]);
 useEffect(()=>{
  if(liveHardware&&state.running)dispatch({type:"STOP"});
 },[liveHardware,state.running,dispatch]);
 useEffect(()=>{
  if(state.dry_run_fault_test_passed)onTested(true);
 },[state.dry_run_fault_test_passed,onTested]);
 return <section className={simPanel} role="region" aria-label={t("sim.title")}>
  {!liveHardware&&state.banner&&<div role="alert" className="border-2 border-trip bg-trip text-white p-3 text-base font-bold">{t("sim.dry_run_banner")}</div>}
  <div className={simHead}><span className={simTitle}>KHET-ESP32-SIM-01</span><span className={simDevice}>{t("sim.title")}</span></div>
  <button type="button" className={simBtn} aria-pressed={liveHardware} onClick={()=>{
   const next=!liveHardware;
   setLiveHardware(next);
   if(next){setTelemetry(null);setTelemetryUnavailable(false);}
  }}>{t("sim.live_hardware")}: {liveHardware?t("common.yes"):t("common.no")}</button>
  {liveHardware?<>
   {telemetryUnavailable&&<Notice tone="warn">{t("sim.live_unavailable")}</Notice>}
   {telemetry?<>
    <div className="grid grid-cols-2 gap-3">
     <div className={simReadout}><span className={simLabel}>{t("sim.current")}</span><span className={simValue}>{fmtAmp(telemetry.current_a)}</span></div>
     <div className={simReadout}><span className={simLabel}>{t("sim.flow")}</span><span className={simValue}>{fmtLph(telemetry.flow_lph)}</span><span className={simUnit}>LPH</span></div>
     <div className={simReadout}><span className={simLabel}>{t("sim.voltage")}</span><span className={simValue}>{new Intl.NumberFormat(locale==="hi"?"hi-IN":"en-IN",{maximumFractionDigits:1,numberingSystem:"latn"}).format(telemetry.voltage_v)}</span><span className={simUnit}>V</span></div>
     <div className={simReadout}><span className={simLabel}>{t("sim.soil_moisture")}</span><span className={simValue}>{new Intl.NumberFormat(locale==="hi"?"hi-IN":"en-IN",{maximumFractionDigits:1,numberingSystem:"latn"}).format(telemetry.soil_moisture_pct)}</span><span className={simUnit}>%</span></div>
    </div>
    {telemetry.valve_id&&<span className="text-base">{telemetry.valve_id}</span>}
    {telemetry.fault&&<div role="alert" className="inline-flex min-h-[48px] items-center gap-2 border-2 border-trip bg-trip px-3 text-base font-bold text-white">{t("sim.live_cutoff")}: {t(telemetry.fault==="dry_run"?"sim.live_fault_dry_run":"sim.live_fault_overcurrent")}</div>}
   </>:!telemetryUnavailable&&<p role="status" className="text-base">{t("sim.live_waiting")}</p>}
  </>:<>
   <div className="grid grid-cols-2 gap-3"><div className={simReadout}><span className={simLabel}>{t("sim.current")}</span><span className={simValue}>{fmtAmp(state.current_a)}</span></div><div className={simReadout}><span className={simLabel}>{t("sim.flow")}</span><span className={simValue}>{fmtLph(state.flow_lph)}</span><span className={simUnit}>LPH</span></div></div>
   <div className="flex flex-wrap items-center gap-3"><span className={state.relay==="closed"?relayClosed:relayTripped}>{t(state.relay==="closed"?"sim.relay_closed":"sim.relay_tripped")}</span><span className="text-base">{state.zone_id} / {state.valve_id}</span><span className="text-base">{t(state.pump_state==="on"?"sim.pump_on":"sim.pump_off")}</span><span className="text-sm">{t("sim.trip_below",{a:fmtAmp(profile?.dry_run_threshold_a??0)})}</span></div>
   <div className="grid grid-cols-2 gap-3"><button className={simBtn} onClick={()=>dispatch({type:"START"})} disabled={state.running}>{t("sim.start")}</button><button className={simBtn} onClick={()=>dispatch({type:"STOP"})}>{t("sim.stop")}</button><button className={simBtn} onClick={()=>dispatch({type:"NEXT_ZONE"})}>{t("sim.next_zone")}</button><button className={simBtn} onClick={()=>dispatch({type:"SET_SPEED",speed:state.speed===1?5:1})}>{t("sim.speed")} {state.speed}x</button></div>
   <button className={simInject} onClick={()=>dispatch({type:"INJECT_DRY_RUN"})} disabled={!state.running||state.cooldown_left_s>0}>{t("sim.inject_dry_run")}</button>
   <button className={simBtn} onClick={()=>dispatch({type:"RESET"})} disabled={state.cooldown_left_s>0}>{state.cooldown_left_s>0?t("sim.cooldown").replace("{s}",String(state.cooldown_left_s)):t("sim.reset")}</button>
   <pre className={simLog}>{state.log.join("\n")}</pre>
   {state.dry_run_fault_test_passed&&<p className="flex items-center gap-3 text-base font-bold text-relay"><IconCheck/> {t("sim.test_done")}</p>}
   <div className="text-ink"><Notice tone="warn">{t("sim.logic_note")}</Notice></div>
  </>}
 </section>;
}
