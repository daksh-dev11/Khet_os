"use client";
import type { BomLine, MandiCard, ElectricianCard } from "@/types/khet";
import { t, getLocale } from "@/lib/i18n";
import { fmtInr, fmtHa } from "@/lib/format";
import { btn, printCard, tearLine, cardHeadRow, cardTitle, cardKV, skuCell } from "@/lib/ui";

export function HandoverCards({mandi,electrician,delta}:{mandi:MandiCard;electrician:ElectricianCard;delta:BomLine[]}) {
 function print(which:"mandi"|"electrician"|"both"){document.body.dataset.print=which;if(typeof window.print==="function"){window.print();window.addEventListener("afterprint",()=>{delete document.body.dataset.print;},{once:true});}else{alert(t("code.CARD_PRINT_UNSUPPORTED"));}}
 function textForMandi(){const locale=getLocale();const lines=mandi.docs_required.map(item=>locale==="hi"?item.hi:item.en);return `${t("card.mandi")}\n${t("card.area")}: ${fmtHa(mandi.area_ha)} ${t("common.ha")}\n${t("plan.zones")}: ${mandi.zone_count}\n${t("sub.gross")}: ${fmtInr(mandi.gross_inr)}\n${locale==="hi"?mandi.bis_note.hi:mandi.bis_note.en}\n${lines.join("\n")}`;}
 async function share(){const text=textForMandi();try{if(navigator.share)await navigator.share({text});else window.open(`https://wa.me/?text=${encodeURIComponent(text)}`,"_blank","noopener,noreferrer");}catch{}}
 return <div className="print-area flex flex-col gap-3">
  <article className={`${printCard} card-mandi`}>
   <div className={cardHeadRow}><h2 className={cardTitle}>{t("card.mandi")}</h2><span className="text-sm font-mono">{mandi.issued_on}</span></div>
   <div className={cardKV}><span>{t("card.area")}</span><b className="tabular-nums">{fmtHa(mandi.area_ha)} {t("common.ha")}</b><span>{t("plan.zones")}</span><b className="tabular-nums">{mandi.zone_count}</b><span>{t("sub.gross")}</span><b className="tabular-nums">{fmtInr(mandi.gross_inr)}</b></div>
   <table className="w-full border-collapse text-sm"><thead><tr className="border-b-2 border-slate-900"><th className="text-left py-2">SKU</th><th className="text-left py-2">BIS</th><th className="text-right py-2">{t("bom.qty")}</th></tr></thead><tbody>{delta.map(line=><tr key={line.sku_id} className="border-b border-line"><td className={`${skuCell} py-2`}>{line.sku_id}</td><td className="py-2">{line.bis_standard_ref??"—"}</td><td className="py-2 text-right tabular-nums">{line.delta_qty} {line.unit}</td></tr>)}</tbody></table>
   <div className="border-4 border-slate-900 p-3 text-base font-bold">{mandi.disclaimer.en}<br/>{mandi.disclaimer.hi}</div><div className="flex gap-2"><span className="inline-block h-4 w-4 border-2 border-slate-900"/><span className="text-sm">{mandi.bis_note.en}</span></div><div className="text-sm">{mandi.bis_note.hi}</div><div className={tearLine}/>
  </article>
  <article className={`${printCard} card-electrician`}>
   <div className={cardHeadRow}><h2 className={cardTitle}>{t("card.electrician")}</h2><span className="border-2 border-slate-900 px-2 py-1 text-sm font-bold">{t("common.electrician")}</span></div>
   <div className={cardKV}><span>{t("sim.rated_current")}</span><b className="tabular-nums">{electrician.rated_current_a} A</b><span>{t("sim.dry_threshold")}</span><b className="tabular-nums">{electrician.dry_run_threshold_a} A</b><span>{t("sim.over_threshold")}</span><b className="tabular-nums">{electrician.overcurrent_threshold_a} A</b><span>{t("card.starter")}</span><b>{t(`starter.${electrician.starter_type}`)}</b></div>
   <div className="grid grid-cols-1 gap-2 text-base">{electrician.wiring_steps.map(step=><div key={step.step}><span className="inline-block h-4 w-4 border-2 border-slate-900 mr-2"/>{getLocale()==="hi"?step.text.hi:step.text.en}</div>)}</div>
   <div className="border-4 border-slate-900 p-3 text-base font-bold">{electrician.safety_line.en}<br/>{electrician.safety_line.hi}</div><div className={tearLine}/>
  </article>
  <div className="grid grid-cols-2 gap-3"><button className={btn.secondary} onClick={()=>print("both")}>{t("plan.print")}</button><button className={btn.secondary} onClick={()=>void share()}>{t("plan.share")}</button></div>
 </div>;
}
