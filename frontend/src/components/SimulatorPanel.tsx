"use client";
import type { SimulatorProfile } from "@/types/khet";
import { useSimulator } from "@/lib/sim/useSimulator";
import { fmtAmp, fmtLph } from "@/lib/format";
import { t } from "@/lib/i18n";
import { simPanel,simHead,simTitle,simDevice,simReadout,simLabel,simValue,simUnit,relayClosed,relayTripped,simBtn,simInject,simLog } from "@/lib/ui";
import { IconCheck } from "./icons";
import { Notice } from "./Notice";

export function SimulatorPanel({profile,onTested}:{profile:SimulatorProfile|null;onTested:(value:boolean)=>void}) {
 const {state,dispatch}=useSimulator(profile);
 if(state.dry_run_fault_test_passed)onTested(true);
 return <section className={simPanel} role="region" aria-label={t("sim.title")}>
  {state.banner&&<div role="alert" className="border-2 border-trip bg-trip text-white p-3 text-base font-bold">{t("sim.dry_run_banner")}</div>}
  <div className={simHead}><span className={simTitle}>KHET-ESP32-SIM-01</span><span className={simDevice}>{t("sim.title")}</span></div>
  <div className="grid grid-cols-2 gap-3"><div className={simReadout}><span className={simLabel}>Current (A)</span><span className={simValue}>{fmtAmp(state.current_a)}</span></div><div className={simReadout}><span className={simLabel}>Flow (LPH)</span><span className={simValue}>{fmtLph(state.flow_lph)}</span><span className={simUnit}>LPH</span></div></div>
  <div className="flex flex-wrap items-center gap-3"><span className={state.relay==="closed"?relayClosed:relayTripped}>RELAY {state.relay==="closed"?"CLOSED":"TRIPPED"}</span><span className="text-base">{state.zone_id} / {state.valve_id}</span><span className="text-base">PUMP {state.pump_state==="on"?"ON":"OFF"}</span><span className="text-sm">TRIP &lt; {fmtAmp(profile?.dry_run_threshold_a??0)} A</span></div>
  <div className="grid grid-cols-2 gap-3"><button className={simBtn} onClick={()=>dispatch({type:"START"})} disabled={state.running}>{t("sim.start")}</button><button className={simBtn} onClick={()=>dispatch({type:"STOP"})}>{t("sim.stop")}</button><button className={simBtn} onClick={()=>dispatch({type:"NEXT_ZONE"})}>{t("sim.next_zone")}</button><button className={simBtn} onClick={()=>dispatch({type:"SET_SPEED",speed:state.speed===1?5:1})}>{t("sim.speed")} {state.speed}x</button></div>
  <button className={simInject} onClick={()=>dispatch({type:"INJECT_DRY_RUN"})} disabled={!state.running||state.cooldown_left_s>0}>{t("sim.inject_dry_run")}</button>
  <button className={simBtn} onClick={()=>dispatch({type:"RESET"})} disabled={state.cooldown_left_s>0}>{state.cooldown_left_s>0?t("sim.cooldown").replace("{s}",String(state.cooldown_left_s)):t("sim.reset")}</button>
  <pre className={simLog}>{state.log.join("\n")}</pre>
  {state.dry_run_fault_test_passed&&<p className="flex items-center gap-3 text-base font-bold text-relay"><IconCheck/> {t("sim.test_done")}</p>}
  <div className="text-ink"><Notice tone="warn">{t("sim.logic_note")}</Notice></div>
 </section>;
}
