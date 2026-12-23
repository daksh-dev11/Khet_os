"use client";
import dynamic from "next/dynamic";
import { useEffect, useRef, useState } from "react";
import { StageShell } from "./StageShell";
import { ComputedCard } from "./ComputedCard";
import { GateCard } from "./GateCard";
import { ZoneMap } from "./ZoneMap";
import { BomTable } from "./BomTable";
import { HandoverCards } from "./HandoverCards";
import { SimulatorPanel } from "./SimulatorPanel";
import { PillGroup } from "./PillGroup";
import { Notice } from "./Notice";
import { kpiGrid,kpi,kpiLabel,kpiValue,badge,badgeTone,btn,card } from "@/lib/ui";
import { fmtInr,fmtAmp } from "@/lib/format";
import { t } from "@/lib/i18n";
import { useKhet } from "@/lib/session";
import { compilePlan,simulatorProfile } from "@/lib/api";
import type { PlanCompiled,SimulatorProfile,SimulatorProfileResponse } from "@/types/khet";

function playbackProfile(profile:SimulatorProfileResponse):SimulatorProfile {
 return {
  basis:profile.profile_basis,
  rated_current_a:profile.rated_current_a,
  dry_run_threshold_a:profile.dry_run_threshold_a,
  overcurrent_threshold_a:profile.overcurrent_threshold_a,
  dry_run_confirm_s:profile.dry_run_confirm_s,
  dry_run_sim_current_a:profile.dry_run_sim_current_a,
  series:profile.current_a_series.map((current,index)=>{
   const zone=profile.zones[index%profile.zones.length];
   return {tick:index,zone_id:zone.zone_id,valve_id:zone.valve_id,current_a:current,flow_lph:profile.flow_lph_series[index]};
  }),
 };
}
export function Stage6(){
 const {snapshot,callStage,loading,error,online,locale}=useKhet();
 const plan=snapshot.plan;
 const gate=snapshot.gates.G5;
 const [profile,setProfile]=useState<SimulatorProfile|null>(()=>snapshot.simProfile as SimulatorProfile|null??(plan?.simulator_profile?playbackProfile(plan.simulator_profile):null));
 const profileRequestStarted=useRef(false);
 const [tested,setTested]=useState(false);
 const [mode,setMode]=useState("electrician_signed");
 useEffect(()=>{
  if(gate?.status==="passed"&&!plan)void callStage<{plan:unknown}>(compilePlan);
 },[gate?.status,plan,callStage]);
 useEffect(()=>{
  if(!plan)return;
  const cached=snapshot.simProfile as SimulatorProfile|null;
  if(cached){setProfile(cached);return;}
  if(plan.simulator_profile){
   setProfile(playbackProfile(plan.simulator_profile));
   return;
  }
  if(!online||profileRequestStarted.current)return;
  profileRequestStarted.current=true;
  void callStage<{plan:{simulator_profile:SimulatorProfileResponse}}>(simulatorProfile).then(env=>{
   if(env){
    setProfile(playbackProfile(env.data.plan.simulator_profile));
   }else{
    profileRequestStarted.current=false;
   }
  });
 },[plan,online,snapshot.simProfile,callStage]);
 async function recompile(){await callStage<{plan:unknown}>(compilePlan);}
 if(gate?.status!=="passed"){
  return <StageShell stage={6} title={t("stage.6.title")} snapshot={snapshot} back="/stage/5"><section className={card}><Notice tone="warn"><span className="inline-flex items-center gap-3">{t("gate.locked_hint")}</span></Notice></section></StageShell>;
 }
 if(!plan)return <StageShell stage={6} title={t("stage.6.title")} snapshot={snapshot} back="/stage/5"><ComputedCard loading={loading} error={error} empty={true} calculate={recompile}/><GateCard gateId="G6" snapshot={snapshot}/></StageShell>;
 const profileValue=profile;
 const zones=plan.zones;
 const schedule=plan.schedule_7d;
 const scheduleValid=Array.isArray(schedule)&&schedule.every(day=>Array.isArray(day.tasks));
 return <StageShell stage={6} title={t("stage.6.title")} snapshot={snapshot} back="/stage/5">
  <ComputedCard loading={loading} error={error} offline={!online}>
   <div className="flex flex-col gap-3">
    <div className="border-2 border-field bg-field-soft p-3 flex flex-col gap-1"><span className="text-sm font-semibold text-muted">{t("plan.delta_line_count")}</span><span className="text-5xl font-bold tabular-nums text-field">{plan.delta_bom.length}</span><span className="text-4xl font-bold tabular-nums text-field">{fmtInr(plan.gross_inr)}</span></div>
    <div className={kpiGrid}><div className={kpi}><span className={kpiLabel}>{t("plan.zones")}</span><span className={kpiValue}>{plan.zone_count}</span></div><div className={kpi}><span className={kpiLabel}>{t("sim.rated_current")}</span><span className={kpiValue}>{fmtAmp(plan.electrician_card.rated_current_a)}</span><span className="text-base tabular-nums">A</span></div><div className={kpi}><span className={kpiLabel}>{t("sim.dry_threshold")}</span><span className={kpiValue}>{fmtAmp(plan.electrician_card.dry_run_threshold_a)}</span><span className="text-base tabular-nums">A</span></div></div>
    {plan.flags.map(code=>code==="PLAN_BACK_TO_STAGE5"?<Notice tone="warn" key={code}>{t("code.PLAN_BUDGET_EXCEEDED")} <a className="underline" href="/stage/5">{t("plan.back_to_stage5")}</a></Notice>:<Notice tone={code==="PLAN_BOM_EMPTY"?"ok":code==="DEFICIT_IRRIGATION"?"warn":"info"} key={code}>{t(`code.${code}`)}</Notice>)}
    {plan.confidence==="reduced"&&<Notice tone="warn">{t("common.confidence_reduced")}</Notice>}
    {plan.status==="commissioned"&&<span className={`${badge} ${badgeTone.passed}`}>{t("plan.commissioned")}</span>}
    <ZoneMap zones={zones} polygon={snapshot.plot?.polygon}/>
    <div className="flex flex-col border-t-2 border-slate-900">{zones.map(zone=>{
      const slot=plan.irrigation_schedule.find(item=>item.zone_id===zone.zone_id);
      return <div key={zone.zone_id} className="min-h-[56px] border-b border-line flex items-center font-mono text-sm tabular-nums">{zone.zone_id} · {zone.valve_id} · {zone.area_ha.toFixed(2)} ha · {Math.round(slot?.run_minutes??zone.run_minutes)} min · {slot?.start_time_local??zone.start_time_local}</div>;
    })}</div>
    <BomTable delta={plan.delta_bom} reused={plan.reused_items} optional={plan.optional_lines}/>
    <section className="flex flex-col gap-2"><h3 className="text-sm font-bold uppercase text-muted border-b border-line pb-2">{t("plan.schedule")}</h3>{scheduleValid?schedule.map(day=><article key={day.day} className="min-h-[56px] border-b border-line py-2"><p className="text-sm font-bold tabular-nums">{day.day} · {day.date} · {t(`plan.owner.${day.owner}`)}</p><p className="text-base font-bold">{locale==="hi"?day.title_hi:day.title_en}</p>{day.tasks.map((task,index)=><p key={index} className="text-sm">{locale==="hi"?task.hi:task.en}</p>)}</article>):<Notice tone="error">{t("code.REQUEST_VALIDATION_FAILED")}</Notice>}</section>
    <HandoverCards mandi={plan.mandi_card} electrician={plan.electrician_card} delta={plan.delta_bom}/>
    {!profileValue&&<Notice tone="warn">{t("code.SIM_PROFILE_UNAVAILABLE")}</Notice>}
    {profileValue&&<SimulatorPanel profile={profileValue} onTested={setTested}/>}
    <button className={btn.secondary} onClick={()=>void recompile()}>{t("plan.compile")}</button>
   </div>
  </ComputedCard>
  <GateCard gateId="G6" snapshot={snapshot} electrician dryRunPassed={tested} presetActive={!!snapshot.preset_id} extraEvidence={{dry_run_fault_test_passed:tested}}/>
 </StageShell>;
}
