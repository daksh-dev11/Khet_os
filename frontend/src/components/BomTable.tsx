"use client";
import type { BomLine, OptionalLine, ReusedItem } from "@/types/khet";
import { fmtInr } from "@/lib/format";
import { t } from "@/lib/i18n";
import { useKhet } from "@/lib/session";
import { provenanceBadge, skuCell } from "@/lib/ui";

function Table({lines}:{lines:BomLine[]|OptionalLine[]|ReusedItem[]}) {
 const {locale}=useKhet();
 return <table className="w-full border-collapse text-sm"><thead><tr className="border-b-2 border-slate-900"><th className="text-left py-2">SKU</th><th className="text-left py-2">{t("bom.item")}</th><th className="text-right py-2">{t("bom.qty")}</th><th className="text-right py-2">{t("bom.amount")}</th></tr></thead><tbody>{lines.map(line=>{const quantity="delta_qty" in line?line.delta_qty:"reused_qty" in line?line.reused_qty:null;const unit="unit" in line?line.unit:null;const name=locale==="hi"?line.name_hi:line.name_en;return <tr key={line.sku_id} className="border-b border-line"><td className={`${skuCell} py-2`}>{line.sku_id}</td><td className="py-2 pr-2">{name}</td><td className="py-2 text-right font-mono tabular-nums">{quantity===null?"—":`${quantity}${unit?` ${unit}`:""}`}</td><td className="py-2 text-right font-mono tabular-nums">{"line_total_inr" in line?fmtInr(line.line_total_inr):"—"}</td></tr>;})}</tbody></table>;
}
export function BomTable({delta,reused,optional}:{delta:BomLine[];reused:ReusedItem[];optional:OptionalLine[]}) {
 return <div className="flex flex-col gap-3">
  <section className="border border-slate-900"><div className="border-b-2 border-slate-900 p-3 flex items-center justify-between gap-2"><h3 className="text-sm font-bold uppercase">{t("plan.delta_bom")}</h3><span className={provenanceBadge}>{t("common.reference_seed_data")}</span><span className="border-2 border-field text-field px-2 py-1 text-sm font-bold">PMKSY</span></div><div className="p-3"><Table lines={delta}/></div></section>
  <section className="border border-slate-900"><div className="bg-field-soft border-b-2 border-slate-900 p-3 flex items-center justify-between gap-2"><h3 className="text-sm font-bold uppercase">{t("plan.reused")}</h3><span className={provenanceBadge}>{t("common.reference_seed_data")}</span></div><div className="p-3"><Table lines={reused}/></div></section>
  <section className="border border-slate-900"><div className="bg-warn-soft border-b-2 border-warn p-3 flex items-center justify-between gap-2"><h3 className="text-sm font-bold uppercase text-warn">{t("plan.optional")}</h3><span className={provenanceBadge}>{t("common.reference_seed_data")}</span></div><div className="p-3"><Table lines={optional}/><p className="text-sm text-warn mt-2">{t("plan.not_counted")}</p></div></section>
 </div>;
}
