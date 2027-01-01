"use client";
import { useState } from "react";
import { StageShell } from "./StageShell";
import { InputCard } from "./InputCard";
import { ComputedCard } from "./ComputedCard";
import { GateCard } from "./GateCard";
import { Stepper } from "./Stepper";
import { PillGroup } from "./PillGroup";
import { BucketTest } from "./BucketTest";
import { Notice } from "./Notice";
import { fieldLabel, kpiGrid, kpi, kpiLabel, kpiValue, kpiUnit, kpiHero, kpiHeroValue, badge, badgeTone, input } from "@/lib/ui";
import { fmtLph, fmtM, fmtHa, fmtMin } from "@/lib/format";
import { t } from "@/lib/i18n";
import { useKhet } from "@/lib/session";
import { hydraulicsCheck } from "@/lib/api";
import type { HydraulicsRequest } from "@/types/khet";

export function Stage4(){
 const {snapshot,callStage,loading,error,online}=useKhet();
 const hyd=snapshot.hydraulics; const pump=snapshot.resources?.inventory.pump;
 const [water,setWater]=useState("open_well");
 const [plannedHp,setPlannedHp]=useState(pump?.hp??5); const [plannedType,setPlannedType]=useState("electric_3phase");
 const [diameter,setDiameter]=useState(63); const [material,setMaterial]=useState("pvc"); const [distance,setDistance]=useState(120);
 const [power,setPower]=useState("three_phase"); const [powerHours,setPowerHours]=useState(10); const [powerStart,setPowerStart]=useState("06:00");
 const [method,setMethod]=useState(snapshot.crop?.recommended_method??"drip"); const [container,setContainer]=useState(60);
 const [runs,setRuns]=useState<number[]>([]); const [deficit,setDeficit]=useState(""); const [plannedArea,setPlannedArea]=useState(snapshot.plot?.area_ha??null);
 async function calculate(){
  const body:HydraulicsRequest={water_source:water,pump_hp:pump?.present?pump.hp??null:null,planned_pump_hp:pump?.present?null:plannedHp,planned_pump_type:pump?.present?null:plannedType,pipe_diameter_mm:diameter,pipe_material:material,distance_m:distance,power_source:power,power_start_local:powerStart,power_hours_per_day:powerHours,container_capacity_l:container,bucket_runs_l:runs,irrigation_method:method,planned_area_ha:deficit==="reduce_area"?(plannedArea??undefined):undefined,deficit_resolution:deficit||undefined};
  await callStage<{hydraulics:unknown}>(()=>hydraulicsCheck(body));
 }
 const rejected=snapshot.gates.G4?.status==="rejected";
 return <StageShell stage={4} title={t("stage.4.title")} snapshot={snapshot} back="/stage/3">
  <InputCard>
   <div className="flex flex-col gap-2"><span className={fieldLabel}>{t("field.water_source")}</span><PillGroup name="water" value={water} onChange={setWater} options={[{value:"open_well",label:"water.open_well"},{value:"borewell",label:"water.borewell"},{value:"canal",label:"water.canal"},{value:"tank",label:"water.tank"},{value:"municipal",label:"water.municipal"}]}/></div>
   {pump?.present?<div className="flex flex-col gap-2"><span className={fieldLabel}>{t("field.pump_hp")}</span><p className="text-2xl font-bold tabular-nums">{pump.hp??"—"} HP</p></div>:<><div className="flex flex-col gap-2"><span className={fieldLabel}>{t("field.planned_pump_hp")}</span><Stepper value={plannedHp} step={0.5} label={t("field.planned_pump_hp")} onChange={setPlannedHp}/></div><PillGroup name="planned_type" value={plannedType} onChange={setPlannedType} options={[{value:"electric_3phase",label:"pump.electric_3phase"},{value:"electric_1phase",label:"pump.electric_1phase"},{value:"diesel",label:"pump.diesel"},{value:"solar",label:"pump.solar"}]}/></>}
   <div className="flex flex-col gap-2"><span className={fieldLabel}>{t("field.pipe_dia")}</span><PillGroup name="diameter" value={String(diameter)} onChange={v=>setDiameter(Number(v))} options={[32,40,50,63,75,90,110].map(v=>({value:String(v),label:String(v)}))}/></div>
   <div className="flex flex-col gap-2"><span className={fieldLabel}>{t("field.pipe_material")}</span><PillGroup name="material" value={material} onChange={setMaterial} options={[{value:"pvc",label:"material.pvc"},{value:"hdpe",label:"material.hdpe"},{value:"gi",label:"material.gi"},{value:"unknown",label:"material.unknown"}]}/></div>
   <div className="flex flex-col gap-2"><span className={fieldLabel}>{t("field.pipe_len")}</span><Stepper value={distance} step={1} label={t("field.pipe_len")} onChange={setDistance}/></div>
   <div className="flex flex-col gap-2"><span className={fieldLabel}>{t("field.power_source")}</span><PillGroup name="power" value={power} onChange={setPower} options={[{value:"three_phase",label:"power.three_phase"},{value:"single_phase",label:"power.single_phase"},{value:"diesel",label:"power.diesel"},{value:"solar",label:"power.solar"}]}/></div>
   <div className="flex flex-col gap-2"><span className={fieldLabel}>{t("field.power_hours")}</span><Stepper value={powerHours} step={0.5} label={t("field.power_hours")} onChange={setPowerHours}/></div>
   <div className="flex flex-col gap-2"><label className={fieldLabel} htmlFor="power-start">{t("field.power_start")}</label><input id="power-start" type="time" className={input} value={powerStart} onChange={e=>setPowerStart(e.target.value)}/></div>
   <div className="flex flex-col gap-2"><span className={fieldLabel}>{t("field.irrigation_method")}</span><PillGroup name="method" value={method} onChange={setMethod} options={[{value:"drip",label:"method.drip"},{value:"sprinkler",label:"method.sprinkler"},{value:"surface",label:"method.surface"}]}/></div>
   <div className="flex flex-col gap-2"><span className={fieldLabel}>{t("field.container")}</span><PillGroup name="container" value={String(container)} onChange={v=>setContainer(Number(v))} options={[10,15,20,30,40,60,100,200].map(v=>({value:String(v),label:String(v)}))}/></div>
   <BucketTest runs={runs} onChange={setRuns}/>
  </InputCard>
  <ComputedCard loading={loading} error={error} empty={!hyd} offline={!online} calculate={calculate}>
   {hyd&&<>
    {rejected&&snapshot.gates.G4?.rejected_reason==="HYD_WATER_DEFICIT" ? <><Notice tone="warn">{t("code.HYD_WATER_DEFICIT")}</Notice><PillGroup name="deficit" value={deficit} onChange={setDeficit} options={[{value:"accept_deficit_irrigation",label:"deficit.accept"},{value:"reduce_area",label:"deficit.reduce"},{value:"add_second_source",label:"deficit.add_second_source"}]}/>{deficit==="reduce_area"&&<div className="flex flex-col gap-2"><span className={fieldLabel}>{t("field.planned_area")}</span><Stepper value={plannedArea??snapshot.plot?.area_ha??0} step={0.05} label={t("field.planned_area")} onChange={setPlannedArea}/></div>}</>:null}
    {rejected&&snapshot.gates.G4?.rejected_reason&&snapshot.gates.G4.rejected_reason!== "HYD_WATER_DEFICIT"&&<Notice tone="error">{t(`code.${snapshot.gates.G4.rejected_reason}`)}</Notice>}
    <div className={kpiHero}><span className={kpiLabel}>{t("hyd.flow")}</span><span className={kpiHeroValue}>{fmtLph(hyd.q_lph)}</span><span className={kpiUnit}>LPH</span></div>
    <div className={kpiGrid}>
     <div className={kpi}><span className={kpiLabel}>{t("hyd.velocity")}</span><span className={kpiValue}>{fmtM(hyd.velocity_m_s)}</span><span className={`${badge} ${badgeTone.info}`}>{t(`class.${hyd.velocity_class}`)}</span></div>
     <div className={kpi}><span className={kpiLabel}>{t("hyd.friction")}</span><span className={kpiValue}>{fmtM(hyd.hf_per_100m)}</span><span className={`${badge} ${badgeTone.info}`}>{t(`class.${hyd.friction_class}`)}</span></div>
     <div className={kpi}><span className={kpiLabel}>{t("plan.zones")}</span><span className={kpiValue}>{hyd.zone_count}</span></div>
     <div className={kpi}><span className={kpiLabel}>{t("common.ha")}</span><span className={kpiValue}>{fmtHa(hyd.zone_area_ha)}</span></div>
     <div className={kpi}><span className={kpiLabel}>{t("hyd.zone_minutes")}</span><span className={kpiValue}>{fmtMin(hyd.zone_run_minutes)}</span><span className={kpiUnit}>min</span></div>
     <div className={kpi}><span className={kpiLabel}>{t("hyd.total_minutes")}</span><span className={kpiValue}>{fmtMin(hyd.total_run_minutes)}</span><span className={kpiUnit}>min</span></div>
    </div>
    <span className={`${badge} ${hyd.water_sufficiency==="sufficient"?badgeTone.passed:badgeTone.rejected}`}>{t(`suff.${hyd.water_sufficiency}`)}</span>
    <p className="text-base tabular-nums">{t("hyd.deficit_pct")} {fmtM(hyd.deficit_pct)}%</p>
    {hyd.flags.map(code=><Notice key={code} tone={code==="HYD_DIESEL_HOURS_MISSING"?"warn":"info"}>{t(`code.${code}`)}</Notice>)}
    <button className="bg-field text-white border-field min-h-[48px] px-4 border-2 rounded" onClick={calculate}>{t("common.calculate")}</button>
   </>}
  </ComputedCard>
  <GateCard gateId="G4" snapshot={snapshot} extraEvidence={{bucket_runs_l:runs}}/>
 </StageShell>;
}
