"use client";
import type { MandiCard, ElectricianCard } from "@/types/khet";
import { t, getLocale } from "@/lib/i18n";
import { fmtInr, fmtHa } from "@/lib/format";
import { btn, printCard, tearLine, cardHeadRow, cardTitle, cardKV, skuCell } from "@/lib/ui";

export function HandoverCards({mandi,electrician}:{mandi:MandiCard;electrician:ElectricianCard}) {
 function print(which:"mandi"|"electrician"|"both"){document.body.dataset.print=which;if(typeof window.print==="function"){window.print();window.addEventListener("afterprint",()=>{delete document.body.dataset.print;},{once:true});}else{alert(t("code.CARD_PRINT_UNSUPPORTED"));}}
 function textForMandi(){const locale=getLocale();const title=locale==="hi"?"मंडी कार्ड":"Mandi card";const lines=locale==="hi"?mandi.docs_checklist_hi:mandi.docs_checklist_en;return `${title}\n${fmtHa(mandi.area_ha)} ha\n${mandi.zone_count} zones\nGross ${fmtInr(mandi.gross_inr)}\n${(locale==="hi"?mandi.bis_note_hi:mandi.bis_note_en)}\n${lines.join("\n")}`;}
 async function share(){const text=textForMandi();try{if(navigator.share)await navigator.share({text});else window.open(`https://wa.me/?text=${encodeURIComponent(text)}`,"_blank","noopener,noreferrer");}catch{}}
 return <div className="print-area flex flex-col gap-3">
  <article className={`${printCard} card-mandi`}>
   <div className={cardHeadRow}><h2 className={cardTitle}>{getLocale()==="hi"?t("card.mandi"):"Mandi card"}</h2><span className="text-sm font-mono">{mandi.issued_on}</span></div>
   <div className={cardKV}><span>Area</span><b className="tabular-nums">{fmtHa(mandi.area_ha)} ha</b><span>Zones</span><b className="tabular-nums">{mandi.zone_count}</b><span>Gross</span><b className="tabular-nums">{fmtInr(mandi.gross_inr)}</b></div>
   <table className="w-full border-collapse text-sm"><thead><tr className="border-b-2 border-slate-900"><th className="text-left py-2">SKU</th><th className="text-left py-2">BIS</th><th className="text-right py-2">Qty</th></tr></thead><tbody>{mandi.delta_bom.map(line=><tr key={line.sku_id} className="border-b border-line"><td className={`${skuCell} py-2`}>{line.sku_id}</td><td className="py-2">{line.bis_standard_ref??"—"}</td><td className="py-2 text-right tabular-nums">{line.qty} {line.unit}</td></tr>)}</tbody></table>
   <div className="border-4 border-slate-900 p-3 text-base font-bold">{mandi.disclaimer_en}<br/>{mandi.disclaimer_hi}</div><div className="flex gap-2"><span className="inline-block h-4 w-4 border-2 border-slate-900"/><span className="text-sm">{mandi.bis_note_en}</span></div><div className="text-sm">{mandi.bis_note_hi}</div><div className={tearLine}/>
  </article>
  <article className={`${printCard} card-electrician`}>
   <div className={cardHeadRow}><h2 className={cardTitle}>{getLocale()==="hi"?t("card.electrician"):"Electrician card"}</h2><span className="border-2 border-slate-900 px-2 py-1 text-sm font-bold">{t("common.electrician")}</span></div>
   <div className={cardKV}><span>{t("sim.rated_current")}</span><b className="tabular-nums">{electrician.rated_current_a} A</b><span>{t("sim.dry_threshold")}</span><b className="tabular-nums">{electrician.dry_run_threshold_a} A</b><span>{t("sim.over_threshold")}</span><b className="tabular-nums">{electrician.overcurrent_threshold_a} A</b><span>{t("card.starter")}</span><b>{electrician.starter_type}</b></div>
   <div className="grid grid-cols-1 gap-2 text-base">{electrician.wiring_steps_en.map((line,index)=><div key={`${line}-${index}`}><span className="inline-block h-4 w-4 border-2 border-slate-900 mr-2"/>{getLocale()==="hi"?electrician.wiring_steps_hi[index]:line}</div>)}</div>
   <div className="border-4 border-slate-900 p-3 text-base font-bold">{electrician.safety_line_en}<br/>{electrician.safety_line_hi}</div><div className={tearLine}/>
  </article>
  <div className="grid grid-cols-2 gap-3"><button className={btn.secondary} onClick={()=>print("both")}>{t("plan.print")}</button><button className={btn.secondary} onClick={()=>void share()}>{t("plan.share")}</button></div>
 </div>;
}
