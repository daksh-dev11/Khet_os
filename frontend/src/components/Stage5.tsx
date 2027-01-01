"use client";
import { useState } from "react";
import { StageShell } from "./StageShell";
import { InputCard } from "./InputCard";
import { ComputedCard } from "./ComputedCard";
import { GateCard } from "./GateCard";
import { Stepper } from "./Stepper";
import { PillGroup } from "./PillGroup";
import { Notice } from "./Notice";
import { fieldLabel, kpiGrid, kpi, kpiLabel, kpiValue, kpiHero, kpiHeroValue, badge, badgeTone, input } from "@/lib/ui";
import { fmtInr, fmtHa, fmtAmp } from "@/lib/format";
import { t } from "@/lib/i18n";
import { useKhet } from "@/lib/session";
import { subsidyMatch } from "@/lib/api";

export function Stage5(){
 const {snapshot,callStage,loading,error,online,locale}=useKhet();
 const sub=snapshot.subsidy;
 const hyd=snapshot.hydraulics;
 const [land,setLand]=useState<number|null>(snapshot.plot?.area_ha!=null?Number(snapshot.plot.area_ha.toFixed(2)):null);
 const [quote,setQuote]=useState<string>(sub?.dealer_quote_inr!=null?String(sub.dealer_quote_inr):"");
 const [pursued,setPursued]=useState(true);
 const [docs,setDocs]=useState({land_record:false,id_proof:false,bank_passbook:false,dealer_quote:false});
 const [bis,setBis]=useState(false);
 const [upsize,setUpsize]=useState(false);
 const [phases,setPhases]=useState<string[]>([]);
 const zoneCount=hyd?.zone_count??0;
 const forceHigh=!!hyd?.flags.includes("HYD_FRICTION_HIGH");
 const upsized=forceHigh||upsize;
 async function calculate(){
  await callStage<{subsidy:unknown}>(()=>subsidyMatch({total_landholding_ha:land,dealer_quote_inr:quote?Number(quote):null,subsidy_pursued:pursued,docs_ready:{land_record:docs.land_record,id_proof:docs.id_proof,bank_passbook:docs.bank_passbook,dealer_quote:docs.dealer_quote},bis_marks_verified:bis,phase_zone_ids:phases,upsize_mainline:upsized}));
 }
 const missing=[...(!docs.land_record?[t("field.doc.land_record")]:[]),...(!docs.id_proof?[t("field.doc.id_proof")]:[]),...(!docs.bank_passbook?[t("field.doc.bank_passbook")]:[]),...(!docs.dealer_quote?[t("field.doc.dealer_quote")]:[])];
 return <StageShell stage={5} title={t("stage.5.title")} snapshot={snapshot} back="/stage/4">
  <InputCard>
   <div className="flex flex-col gap-2"><span className={fieldLabel}>{t("field.total_landholding")}</span>{land===null?<button className="min-h-[48px] border-2 border-slate-900 rounded bg-paper px-4" onClick={()=>setLand(snapshot.plot?.area_ha??null)}>{t("common.use_plot_area")}</button>:<Stepper value={land} step={0.1} label={t("field.total_landholding")} onChange={setLand}/>}</div>
   <div className="flex flex-col gap-2"><label className={fieldLabel} htmlFor="quote">{t("field.dealer_quote")}</label><input id="quote" className="min-h-[48px] w-full border-2 border-slate-900 bg-paper px-3 text-lg tabular-nums rounded" inputMode="numeric" value={quote} onChange={e=>setQuote(e.target.value)}/></div>
   <PillGroup name="pursued" value={pursued?"yes":"no"} onChange={v=>setPursued(v==="yes")} options={[{value:"yes",label:"common.yes"},{value:"no",label:"common.no"}]}/>
   <div className="flex flex-col gap-2"><span className={fieldLabel}>{t("field.docs_ready")}</span>{(["land_record","id_proof","bank_passbook","dealer_quote"] as const).map(key=><label key={key} className="flex items-center gap-3 min-h-[48px]"><input type="checkbox" className="h-6 w-6 border-2 border-slate-900" checked={docs[key]} onChange={e=>setDocs(old=>({...old,[key]:e.target.checked}))}/><span className="text-base">{t(`field.doc.${key}`)}</span></label>)}</div>
   <PillGroup name="bis" value={bis?"yes":"no"} onChange={v=>setBis(v==="yes")} options={[{value:"yes",label:"common.yes"},{value:"no",label:"common.no"}]}/>
   {hyd?.flags.includes("HYD_FRICTION_MARGINAL")&&!forceHigh&&<PillGroup name="upsize" value={upsize?"yes":"no"} onChange={v=>setUpsize(v==="yes")} options={[{value:"yes",label:"common.yes"},{value:"no",label:"common.no"}]}/>}
   {forceHigh&&<Notice tone="warn">{t("sub.upsize_forced")}</Notice>}
   <div className="flex flex-col gap-2"><span className={fieldLabel}>{t("sub.phase_zones")}</span>{Array.from({length:zoneCount},(_,i)=>`Z${i+1}`).map(zone=><label key={zone} className={`flex items-center gap-3 min-h-[48px] px-3 border rounded ${sub?.affordable===false?"border-warn bg-warn-soft":"border-line"}`}><input type="checkbox" className="h-6 w-6 border-2 border-slate-900" checked={phases.includes(zone)} onChange={e=>setPhases(old=>e.target.checked?[...old,zone]:old.filter(v=>v!==zone))}/><span className="text-base">{zone}</span></label>)}</div>
  </InputCard>
  <ComputedCard loading={loading} error={error} empty={!sub} offline={!online} calculate={calculate}>
   {sub&&<>
    {sub.affordable===false&&<Notice tone="warn">{t("code.SUB_NOT_AFFORDABLE")}</Notice>}
    {sub.flags.includes("SUB_BIS_NOT_VERIFIED")&&<Notice tone="error">{t("code.SUB_BIS_NOT_VERIFIED")}</Notice>}
    {sub.flags.includes("SUB_DOCS_INCOMPLETE")&&<Notice tone="error">{t("code.SUB_DOCS_INCOMPLETE")} — {missing.join(", ")}</Notice>}
    <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
     <div className="border-2 border-slate-900 p-3 flex flex-col gap-1"><span className={kpiLabel}>{t("sub.gross")}</span><span className={kpiValue}>{fmtInr(sub.gross_inr)}</span></div>
     <div className="border-2 border-warn bg-warn-soft p-3 flex flex-col gap-1"><span className={kpiLabel}>{t("sub.subsidy")}</span><span className="text-4xl font-bold tabular-nums text-warn">{t("sub.subsidy")} {fmtInr(sub.pmksy_subsidy_inr)}</span></div>
     <div className={kpiHero}><span className={kpiLabel}>{t("sub.net")}</span><span className={kpiHeroValue}>{fmtInr(sub.net_payable_inr)}</span></div>
    </div>
    <p className="text-base tabular-nums">{t("sub.rate")} {sub.subsidy_rate_pct}%</p>
    {sub.not_subsidised_inr>0&&<p className="text-base tabular-nums">{t("sub.not_subsidised")} {fmtInr(sub.not_subsidised_inr)}</p>}
    <span className={`${badge} ${badgeTone.info}`}>{t(`sub.price_basis.${sub.price_basis}`)}</span>
    <span className={`${badge} ${sub.affordable?badgeTone.passed:badgeTone.rejected}`}>{t(sub.affordable?"sub.affordable":"sub.not_affordable")}</span>
    <p className="text-sm text-muted">{t("common.indicative")}</p>
    <div className="border-t-2 border-slate-900 pt-3 flex flex-col gap-2"><h3 className="text-sm font-bold uppercase text-muted">{t("sub.kusum")}</h3><p className="text-base font-bold">{sub.kusum.component??t("sub.kusum_none")}</p><p className="text-base tabular-nums">{sub.kusum.eligible_hp_for_cfa===null?"—":`${sub.kusum.eligible_hp_for_cfa} HP`}</p><p className="text-base tabular-nums">{sub.kusum.indicative_cfa_inr===null?"—":fmtInr(sub.kusum.indicative_cfa_inr)}</p><p className="text-sm text-muted">{locale==="hi"?sub.kusum.note_hi:sub.kusum.note}</p>{sub.kusum.component==="C"&&<p className="text-base font-bold">{t("sub.keep_pump")}</p>}</div>
    <button className="min-h-[48px] w-full border-2 border-field rounded bg-field px-4 text-base font-bold text-white" onClick={calculate}>{t("common.calculate")}</button>
   </>}
  </ComputedCard>
  <GateCard gateId="G5" snapshot={snapshot} extraEvidence={{scheme_mode:sub?.scheme_mode??"informational"}}/>
 </StageShell>;
}
