"use client";
import { useEffect, useState } from "react";
import { StageShell } from "./StageShell";
import { InputCard } from "./InputCard";
import { ComputedCard } from "./ComputedCard";
import { GateCard } from "./GateCard";
import { MapPlot } from "./MapPlot";
import { KvkList } from "./KvkList";
import { PillGroup } from "./PillGroup";
import { Stepper } from "./Stepper";
import { fieldLabel, input, kpiHero, kpiHeroValue } from "@/lib/ui";
import { t } from "@/lib/i18n";
import { useKhet } from "@/lib/session";
import { kvkNearest, soilClassify } from "@/lib/api";
import { fmtHa } from "@/lib/format";
import type { Rating3 } from "@/types/khet";

export function Stage2(){
 const {snapshot,callStage,loading,error,online}=useKhet(); const [mode,setMode]=useState(snapshot.soil?.mode??"shc_card"); const [selected,setSelected]=useState(snapshot.kvk?.kvk_selected_id??null);
 const [values,setValues]=useState({n_kg_ha:snapshot.soil?.n_kg_ha??245,p_kg_ha:snapshot.soil?.p_kg_ha??18,k_kg_ha:snapshot.soil?.k_kg_ha??310,ph:snapshot.soil?.ph??7.6,ec_ds_m:snapshot.soil?.ec_ds_m??0.45,oc_pct:snapshot.soil?.oc_pct??0.58});
 const [status,setStatus]=useState("collected"); const [date,setDate]=useState("2026-12-02");
 useEffect(()=>{if(snapshot.gates.G1?.status==="passed")void callStage(()=>kvkNearest({kvk_selected_id:selected??undefined}) as never);},[]);
 async function calculate(){await callStage(()=>soilClassify({mode,sample_status:status,n_kg_ha:mode==="shc_card"?values.n_kg_ha:undefined,p_kg_ha:mode==="shc_card"?values.p_kg_ha:undefined,k_kg_ha:mode==="shc_card"?values.k_kg_ha:undefined,ph:mode==="shc_card"?values.ph:undefined,ec_ds_m:mode==="shc_card"?values.ec_ds_m:undefined,oc_pct:mode==="shc_card"?values.oc_pct:undefined,shc_issue_date:mode==="shc_card"?date:undefined,district_code:snapshot.plot?.district_code??null,kvk_selected_id:selected}) as never);}
 const nearest=snapshot.kvk?.nearest?.[0];
 const rating=(value:Rating3)=>t(`class.${value}`);
 return <StageShell stage={2} title={t("stage.2.title")} snapshot={snapshot} back="/stage/1">
  <InputCard>
   {snapshot.kvk&&<KvkList items={snapshot.kvk.nearest} value={selected} onChange={setSelected}/>}
   {snapshot.soil?.sampling_plan&&<MapPlot mode="view" polygon={snapshot.plot?.polygon} points={snapshot.soil.sampling_plan.points.features}/>}
   <div className="flex flex-col gap-2"><span className={fieldLabel}>{t("soil.mode")}</span><PillGroup name="soil_mode" value={mode} onChange={setMode} options={[{value:"shc_card",label:"soil.mode.shc_card"},{value:"district_baseline",label:"soil.mode.district_baseline"}]}/></div>
   {mode==="district_baseline" ? <p className="text-base text-warn">{t("soil.provisional_banner")}</p>:<div className="flex flex-col gap-3">{Object.entries(values).map(([key,value])=>{const labels:Record<string,string>={n_kg_ha:"field.n",p_kg_ha:"field.p",k_kg_ha:"field.k",ph:"field.ph",ec_ds_m:"field.ec",oc_pct:"field.oc"};return <div key={key} className="flex flex-col gap-2"><label className={fieldLabel}>{t(labels[key])}</label><Stepper value={value} step={key==="ph"||key==="ec_ds_m"||key==="oc_pct"?0.1:1} label={t(labels[key])} onChange={v=>setValues(old=>({...old,[key]:v}))}/></div>;})}<label className="flex flex-col gap-2"><span className={fieldLabel}>{t("field.shc_date")}</span><input type="date" className={input} value={date} onChange={e=>setDate(e.target.value)}/></label></div>}
   <div className="flex flex-col gap-2"><span className={fieldLabel}>{t("field.sample_status")}</span><PillGroup name="sample" value={status} onChange={setStatus} options={[{value:"not_collected",label:"sample.not_collected"},{value:"collected",label:"sample.collected"},{value:"submitted_to_kvk",label:"sample.submitted_to_kvk"}]}/></div>
  </InputCard>
  <ComputedCard empty={!snapshot.soil?.n_class} loading={loading} error={error} offline={!online} calculate={calculate}>
   {snapshot.soil?.n_class&&<><div className={kpiHero}><span className="text-sm font-semibold text-muted">{t("kvk.distance_label")}</span><span className={kpiHeroValue}>{nearest?.distance_km??0}</span><span className="text-base font-semibold text-muted">{t("unit.km")}</span></div><p className="text-base">{rating(snapshot.soil.n_class)} · {rating(snapshot.soil.p_class)} · {rating(snapshot.soil.k_class)}</p><p className="text-base">{rating(snapshot.soil.oc_class)} · {fmtHa(snapshot.soil.sampling_plan?.composite_samples??0)}</p><button className="min-h-[48px] w-full border-2 border-field rounded bg-field px-4 text-base font-bold text-white" onClick={calculate}>{t("common.calculate")}</button></>}
  </ComputedCard>
  <GateCard gateId="G2" snapshot={snapshot} extraEvidence={selected?{kvk_selected_id:selected}:{}}/>
 </StageShell>;
}
