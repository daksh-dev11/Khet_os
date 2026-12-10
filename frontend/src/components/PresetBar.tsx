"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { t } from "@/lib/i18n";
import { useKhet } from "@/lib/session";
import { isStageReachable } from "@/lib/gates";
const presets=[["nashik_onion_1_5ha","preset.pill.a"],["karnal_wheat_3_2ha","preset.pill.b"],["jalna_tomato_0_8ha","preset.pill.c"]] as const;
export function PresetBar() {
  const {snapshot}=useKhet(); const pathname=usePathname();
  const stageMatch=pathname.match(/\/stage\/([1-6])/); const current=stageMatch?Number(stageMatch[1]):1;
  const pill="shrink-0 inline-flex items-center justify-center min-h-[48px] min-w-[48px] px-4 border-2 border-slate-900 rounded bg-paper text-base font-semibold text-ink whitespace-nowrap transition-colors duration-100 active:bg-[#EDEBE5] focus-visible:outline focus-visible:outline-4 focus-visible:outline-offset-2 focus-visible:outline-slate-900";
  return <nav aria-label={t("preset.bar_title")} className="flex items-center gap-3 overflow-x-auto -mx-4 px-4 pb-3">
    {presets.map(([id,label])=><Link key={id} href={`/demo?preset=${id}&stage=${current}`} className={`${pill} ${snapshot.preset_id===id?"bg-slate-900 text-white":""}`}>{t(label)}</Link>)}
    <span className="h-8 w-px bg-slate-900 shrink-0" aria-hidden="true"/>
    {[1,2,3,4,5,6].map(n=>{
      const reachable=isStageReachable(n,snapshot);
      const href=snapshot.preset_id?`/demo?preset=${snapshot.preset_id}&stage=${n}`:`/stage/${n}`;
      return reachable?<Link key={n} aria-label={`${t("stage.jump")} ${n}`} href={href} className={`${pill} ${pathname===`/stage/${n}`?"bg-slate-900 text-white":""}`}>{n}</Link>:<span key={n} aria-disabled="true" aria-label={`${t("stage.jump")} ${n}`} className={`${pill} bg-disabled text-muted border-line`}>{n}</span>;
    })}
  </nav>;
}
