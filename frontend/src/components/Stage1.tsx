"use client";
import { useEffect, useState } from "react";
import { StageShell } from "./StageShell";
import { InputCard } from "./InputCard";
import { ComputedCard } from "./ComputedCard";
import { GateCard } from "./GateCard";
import { MapPlot } from "./MapPlot";
import { PillGroup } from "./PillGroup";
import { Stepper } from "./Stepper";
import { KpiBlock } from "./KpiBlock";
import { Notice } from "./Notice";
import { fieldLabel, fieldHint, kpiGrid, kpiHero, kpiHeroValue, input } from "@/lib/ui";
import { fmtHa, fmtInr, fmtM } from "@/lib/format";
import { t } from "@/lib/i18n";
import { useKhet } from "@/lib/session";
import { analyzePlot } from "@/lib/api";
import { previewAreaHa } from "@/lib/preview/turf";

export function Stage1() {
 const {snapshot,callStage,online}=useKhet();
 const existing=snapshot.plot; const [pin,setPin]=useState<{lat:number;lng:number;accuracy_m:number|null}|null>(existing?.pin??null);
 const [ring,setRing]=useState<number[][]>(existing?.polygon?.coordinates[0]?.slice(0,-1).map(p=>[p[1],p[0]])??[]);
 const [crop,setCrop]=useState(snapshot.crop?.crop_id??"onion");
 const [date,setDate]=useState(snapshot.crop?.sowing_date??"2026-12-02");
 const [stateCode,setStateCode]=useState(existing?.state_code??"MH");
 const [district,setDistrict]=useState(existing?.district_code??"");
 const [bigha,setBigha]=useState<number|null>(null);
 const [preview,setPreview]=useState<number|null>(null);
 useEffect(()=>{setPreview(previewAreaHa(ring));},[ring]);
 useEffect(()=>{
  if(!snapshot.plot)return;
  setPin(snapshot.plot.pin??null);
  setRing(snapshot.plot.polygon?.coordinates[0]?.slice(0,-1).map(p=>[p[1],p[0]])??[]);
  if(snapshot.plot.state_code)setStateCode(snapshot.plot.state_code);
  setDistrict(snapshot.plot.district_code??"");
  if(snapshot.crop?.crop_id)setCrop(snapshot.crop.crop_id);
  if(snapshot.crop?.sowing_date)setDate(snapshot.crop.sowing_date);
 },[snapshot.preset_id,snapshot.stage_updated_at]);
 async function calculate(){if(!pin||ring.length<3)return;const closed=[...ring.map(p=>[p[1],p[0]]),[ring[0][1],ring[0][0]]];await callStage<{plot:unknown;crop:unknown;weather:unknown}>(()=>analyzePlot({locale:"en",preset_id:snapshot.preset_id??undefined,pin,polygon:{type:"Polygon",coordinates:[closed]},state_code:stateCode||null,bigha_state_code:stateCode||null,district_code:district||null,ha_per_bigha_override:bigha,crop_id:crop,sowing_date:date}));}
 const plot=snapshot.plot;
 return <StageShell stage={1} title={t("stage.1.title")} snapshot={snapshot} back="/">
  <InputCard>
   <p className="text-base">{t("plot.draw_hint")}</p>
   <MapPlot mode="draw" polygon={existing?.polygon} pin={pin??undefined} onChange={(next,value)=>{setRing(next);setPin(value)}}/>
   {preview!==null&&<div className={`${kpiHero}`}><span className="text-sm font-semibold text-muted">{t("common.preview")}</span><span className={kpiHeroValue}>{fmtHa(preview)}</span><span className="text-base font-semibold text-muted">ha</span></div>}
   {!online&&<Notice tone="info">{t("code.OFFLINE_AREA_PREVIEW")}</Notice>}
   <label className="flex flex-col gap-2"><span className={fieldLabel}>{t("field.state")}</span><select className={input} value={stateCode} onChange={e=>setStateCode(e.target.value)}>{["MH","HR","PB","RJ","GJ","UP","MP","KA"].map(v=><option key={v} value={v}>{v}</option>)}</select>{plot?.validation_flags.includes("BORDER_STATE_AMBIGUOUS")&&<span className={fieldHint}>{t("common.state_checked")}</span>}</label>
   <div className="flex flex-col gap-2"><span className={fieldLabel}>{t("plot.crop")}</span><PillGroup name="crop" value={crop} onChange={setCrop} options={["onion","wheat","tomato","chilli","maize"].map(v=>({value:v,label:`crop.${v}`}))}/></div>
   <label className="flex flex-col gap-2"><span className={fieldLabel}>{t("plot.sowing_date")}</span><input type="date" className={input} value={date} onChange={e=>setDate(e.target.value)}/></label>
   <div className="flex flex-col gap-2"><span className={fieldLabel}>{t("field.bigha_override")}</span><Stepper value={bigha??0} step={0.01} label={t("field.bigha_override")} onChange={setBigha}/></div>
  </InputCard>
  <ComputedCard empty={!plot} loading={false} offline={!online} calculate={calculate}>
   {plot&&<>
    <div className={kpiHero}><span className="text-sm font-semibold text-muted">{t("card.area")}</span><span className={kpiHeroValue}>{fmtHa(plot.area_ha)}</span><span className="text-base font-semibold text-muted">ha</span></div>
    <div className={kpiGrid}><KpiBlock label={t("plot.area_acres")} value={fmtHa(plot.area_acres)} unit="acres"/><KpiBlock label={t("plot.area_bigha")} value={fmtHa(plot.area_bigha)} unit="bigha"/><KpiBlock label={t("crop.days_after_sowing")} value={snapshot.crop?.days_after_sowing??0} unit="d"/><KpiBlock label={t("crop.kc_today")} value={snapshot.crop?.kc_today??0} unit="kc"/></div>
    {snapshot.weather?.source==="climatology_fallback"&&<Notice tone="warn">{t("common.estimated_weather")}</Notice>}
    <button className="min-h-[48px] w-full border-2 border-field rounded bg-field px-4 text-base font-bold text-white" onClick={calculate}>{t("common.calculate")}</button>
   </>}
  </ComputedCard>
  <GateCard gateId="G1" snapshot={snapshot} extraEvidence={{}}/>
 </StageShell>;
}
