"use client";
import { useEffect, useState } from "react";
import { StageShell } from "./StageShell";
import { InputCard } from "./InputCard";
import { ComputedCard } from "./ComputedCard";
import { GateCard } from "./GateCard";
import { Stepper } from "./Stepper";
import { PillGroup } from "./PillGroup";
import { FieldWizard } from "./FieldWizard";
import { Notice } from "./Notice";
import { fieldLabel, kpiGrid, kpiHero, kpiHeroValue, badge, badgeTone, input } from "@/lib/ui";
import { fmtInr } from "@/lib/format";
import { t } from "@/lib/i18n";
import { useKhet } from "@/lib/session";
import { auditRetrofit } from "@/lib/api";

export function Stage3(){
 const {snapshot,callStage,online,setLocale}=useKhet();
 const existing=snapshot.resources;
 const [comfort,setComfort]=useState(existing?.smartphone_comfort??"medium");
 const [budget,setBudget]=useState(existing?.budget_inr??100000);
 const [network,setNetwork]=useState(existing?.network_type??"3g");
 const [spare,setSpare]=useState(existing?.has_spare_android??true);
 const [android,setAndroid]=useState(existing?.spare_android?.android_version??11);
 const [ram,setRam]=useState(existing?.spare_android?.ram_gb??3);
 const pump=existing?.inventory.pump; const main=existing?.inventory.mainline;
 const [pumpPresent,setPumpPresent]=useState(pump?.present??true);
 const [pumpType,setPumpType]=useState(pump?.pump_type??"electric_3phase");
 const [hp,setHp]=useState(pump?.hp??5);
 const [starter,setStarter]=useState(pump?.starter_type??"dol");
 const [age,setAge]=useState(pump?.age_years??4);
 const [mainPresent,setMainPresent]=useState(main?.present??true);
 const [diameter,setDiameter]=useState(main?.diameter_mm??63);
 const [length,setLength]=useState(main?.length_m??120);
 const [material,setMaterial]=useState(main?.material??"pvc");
 const [filter,setFilter]=useState(existing?.inventory.filter.present??false);
 const [sump,setSump]=useState(existing?.inventory.sump_tank_l??0);
 const [drip,setDrip]=useState(existing?.inventory.existing_drip_ha??0);
 const [sprinkler,setSprinkler]=useState(existing?.inventory.existing_sprinkler_ha??0);
 useEffect(()=>{if(comfort==="low")setLocale("hi");},[comfort,setLocale]);
 async function calculate(){
  await callStage<{resources:unknown}>(()=>auditRetrofit({budget_inr:budget,smartphone_comfort:comfort,network_type:network,has_spare_android:spare,spare_android:spare?{android_version:android,ram_gb:ram}:null,inventory:{pump:{present:pumpPresent,pump_type:pumpPresent?pumpType:null,hp:pumpPresent?hp:null,starter_type:pumpPresent?starter:null,age_years:pumpPresent?age:0},mainline:{present:mainPresent,diameter_mm:mainPresent?diameter:null,length_m:mainPresent?length:null,material:mainPresent?material:null},filter:{present:filter},sump_tank_l:sump,existing_drip_ha:drip,existing_sprinkler_ha:sprinkler}}));
 }
 const fields=[
  {label:t("field.budget_inr"),control:<Stepper value={budget} step={1000} label={t("field.budget_inr")} onChange={setBudget}/>},
  {label:t("field.network"),control:<PillGroup name="network" value={network} onChange={setNetwork} options={[{value:"none",label:"network.none"},{value:"2g",label:"network.2g"},{value:"3g",label:"network.3g"},{value:"4g",label:"network.4g"}]} />},
  {label:t("field.pump_type"),control:<PillGroup name="pump" value={pumpPresent?"yes":"no"} onChange={v=>setPumpPresent(v==="yes")} options={[{value:"yes",label:"common.yes"},{value:"no",label:"common.no"}]}/>},
 ];
 return <StageShell stage={3} title={t("stage.3.title")} snapshot={snapshot} back="/stage/2">
  <InputCard>
   <div className="flex flex-col gap-2"><span className={fieldLabel}>{t("comfort.label")}</span><PillGroup name="comfort" value={comfort} onChange={setComfort} options={[{value:"low",label:"comfort.low"},{value:"medium",label:"comfort.medium"},{value:"high",label:"comfort.high"}]}/></div>
   {comfort==="low"?<FieldWizard fields={fields} onNext={calculate}/>:<>
    <div className="flex flex-col gap-2"><span className={fieldLabel}>{t("field.budget_inr")}</span><Stepper value={budget} step={1000} label={t("field.budget_inr")} onChange={setBudget}/></div>
    <div className="flex flex-col gap-2"><span className={fieldLabel}>{t("field.network")}</span><PillGroup name="network" value={network} onChange={setNetwork} options={[{value:"none",label:"network.none"},{value:"2g",label:"network.2g"},{value:"3g",label:"network.3g"},{value:"4g",label:"network.4g"}]}/></div>
    <div className="flex flex-col gap-2"><span className={fieldLabel}>{t("field.has_spare_android")}</span><PillGroup name="spare" value={spare?"yes":"no"} onChange={v=>setSpare(v==="yes")} options={[{value:"yes",label:"common.yes"},{value:"no",label:"common.no"}]}/>{spare&&<><Stepper value={android} step={1} label={t("field.android_version")} onChange={setAndroid}/><Stepper value={ram} step={0.5} label={t("field.ram")} onChange={setRam}/></>}</div>
    <div className="flex flex-col gap-2"><span className={fieldLabel}>{t("field.pump_type")}</span><PillGroup name="pump_present" value={pumpPresent?"yes":"no"} onChange={v=>setPumpPresent(v==="yes")} options={[{value:"yes",label:"common.yes"},{value:"no",label:"common.no"}]}/>{pumpPresent&&<><PillGroup name="pump_type" value={pumpType} onChange={setPumpType} options={[{value:"electric_3phase",label:"pump.electric_3phase"},{value:"electric_1phase",label:"pump.electric_1phase"},{value:"diesel",label:"pump.diesel"},{value:"solar",label:"pump.solar"}]}/><Stepper value={hp} step={0.5} label={t("field.pump_hp")} onChange={setHp}/><PillGroup name="starter" value={starter} onChange={setStarter} options={[{value:"dol",label:"starter.dol"},{value:"star_delta",label:"starter.star_delta"},{value:"vfd",label:"starter.vfd"},{value:"none",label:"starter.none"},{value:"unknown",label:"starter.unknown"}]}/><Stepper value={age} step={1} label={t("field.pump_age")} onChange={setAge}/></>}</div>
    <div className="flex flex-col gap-2"><span className={fieldLabel}>{t("field.pipe_dia")}</span><PillGroup name="main" value={mainPresent?"yes":"no"} onChange={v=>setMainPresent(v==="yes")} options={[{value:"yes",label:"common.yes"},{value:"no",label:"common.no"}]}/>{mainPresent&&<><PillGroup name="diameter" value={String(diameter)} onChange={v=>setDiameter(Number(v))} options={[32,40,50,63,75,90,110].map(v=>({value:String(v),label:String(v)}))}/><Stepper value={length} step={1} label={t("field.pipe_len")} onChange={setLength}/><PillGroup name="material" value={material} onChange={setMaterial} options={[{value:"pvc",label:"material.pvc"},{value:"hdpe",label:"material.hdpe"},{value:"gi",label:"material.gi"},{value:"unknown",label:"material.unknown"}]}/></>}</div>
    <div className="flex flex-col gap-2"><span className={fieldLabel}>{t("field.has_filter")}</span><PillGroup name="filter" value={filter?"yes":"no"} onChange={v=>setFilter(v==="yes")} options={[{value:"yes",label:"common.yes"},{value:"no",label:"common.no"}]}/></div>
    <Stepper value={sump} step={100} label={t("resources.inventory.sump_tank_l")} onChange={setSump}/><Stepper value={drip} step={0.1} label={t("field.existing_drip")} onChange={setDrip}/><Stepper value={sprinkler} step={0.1} label={t("field.existing_sprinkler")} onChange={setSprinkler}/>
   </>}
  </InputCard>
  <ComputedCard empty={!snapshot.resources} loading={false} offline={!online} calculate={calculate}>
   {snapshot.resources&&<><div className={kpiHero}><span className="text-sm font-semibold text-muted">{t("resources.budget_inr_per_ha")}</span><span className={kpiHeroValue}>{fmtInr(snapshot.resources.budget_inr_per_ha)}</span><span className="text-base font-semibold text-muted">{t("unit.inr_per_ha")}</span></div><p className={`${badge} ${badgeTone.info}`}>{t(`band.${snapshot.resources.budget_band}`)}</p>{snapshot.resources.retrofit_flags.map(code=><Notice tone="warn" key={code}>{t(`code.${code}`)}</Notice>)}<button className="min-h-[48px] w-full border-2 border-field rounded bg-field px-4 text-base font-bold text-white" onClick={calculate}>{t("common.calculate")}</button></>}
  </ComputedCard>
  <GateCard gateId="G3" snapshot={snapshot}/>
 </StageShell>;
}
