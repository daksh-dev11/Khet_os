"use client";
import type { KvkItem } from "@/types/khet";
import { t } from "@/lib/i18n";
import { btn, badge, badgeTone } from "@/lib/ui";
import { IconPhone, IconPin } from "./icons";
export function KvkList({items,value,onChange}:{items:KvkItem[];value:string|null;onChange:(id:string)=>void}) {
  return <div className="flex flex-col gap-3">{items.map(item=><div key={item.kvk_id} className="bg-paper border border-line rounded p-3 flex flex-col gap-3">
    <label className="flex items-center gap-3 min-h-[48px]"><input type="radio" name="kvk" checked={value===item.kvk_id} onChange={()=>onChange(item.kvk_id)} className="peer sr-only"/><span className="h-8 w-8 border-[3px] border-slate-900 peer-checked:bg-field"/><span><span className="text-lg font-bold text-ink">{item.name}</span><span className="block text-sm text-muted">{item.district} · {t("kvk.distance",{km:item.distance_km})}</span></span>{item.coord_precision==="district_hq"&&<span className={`${badge} ${badgeTone.info}`}>{t("kvk.approximate")}</span>}</label>
    <div className="grid grid-cols-2 gap-3">{item.phone? <a className={btn.tile} href={item.tel_uri ?? `tel:${item.phone}`}><IconPhone/>{t("kvk.call")}</a>:<span className="text-sm text-muted">{t("kvk.phone_missing")}</span>}<a className={btn.tile} href={item.geo_uri}><IconPin/>{t("kvk.directions")}</a></div>
  </div>)}</div>;
}
