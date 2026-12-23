"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useState } from "react";
import { t } from "@/lib/i18n";
import { useKhet } from "@/lib/session";
import { isStageReachable } from "@/lib/gates";
import { ApiError } from "@/lib/api";
import { Notice } from "./Notice";
const presets=[["nashik_onion_1_5ha","preset.pill.a"],["karnal_wheat_3_2ha","preset.pill.b"],["jalna_tomato_0_8ha","preset.pill.c"]] as const;
export function PresetBar() {
  const {snapshot,applyPreset}=useKhet(); const pathname=usePathname();const router=useRouter();const [busy,setBusy]=useState(false);const [error,setError]=useState<string|null>(null);
  const stageMatch=pathname.match(/\/stage\/([1-6])/); const current=stageMatch?Number(stageMatch[1]):1;
  const pill="shrink-0 inline-flex items-center justify-center min-h-[48px] min-w-[48px] px-4 border-2 border-slate-900 rounded bg-paper text-base font-semibold text-ink whitespace-nowrap transition-colors duration-100 active:bg-[#EDEBE5] focus-visible:outline focus-visible:outline-4 focus-visible:outline-offset-2 focus-visible:outline-slate-900";
  async function navigateWithPreset(presetId:string,targetStage:number){setBusy(true);setError(null);try{await applyPreset(presetId,targetStage);router.push(`/stage/${targetStage}`);}catch(cause){setError(cause instanceof ApiError?cause.code:"REQUEST_VALIDATION_FAILED");}finally{setBusy(false);}}
  return <nav aria-label={t("preset.bar_title")} className="scrollbar-hidden flex items-center gap-3 overflow-x-auto -mx-4 px-4 pb-3">
    {presets.map(([id,label])=><button key={id} type="button" disabled={busy} onClick={()=>void navigateWithPreset(id,current)} className={`${pill} ${snapshot.preset_id===id?"bg-slate-900 text-white":""}`}>{t(label)}</button>)}
    <span className="h-8 w-px bg-slate-900 shrink-0" aria-hidden="true"/>
    {[1,2,3,4,5,6].map(n=>{
      const reachable=isStageReachable(n,snapshot);
      return reachable?(snapshot.preset_id?<button key={n} type="button" disabled={busy} aria-label={`${t("stage.jump")} ${n}`} onClick={()=>void navigateWithPreset(snapshot.preset_id!,n)} className={`${pill} ${pathname===`/stage/${n}`?"bg-slate-900 text-white":""}`}>{n}</button>:<Link key={n} aria-label={`${t("stage.jump")} ${n}`} href={`/stage/${n}`} className={`${pill} ${pathname===`/stage/${n}`?"bg-slate-900 text-white":""}`}>{n}</Link>):<span key={n} aria-disabled="true" aria-label={`${t("stage.jump")} ${n}`} className={`${pill} bg-disabled text-muted border-line`}>{n}</span>;
    })}
    {error&&<Notice tone="error">{t(`code.${error}`)}</Notice>}
  </nav>;
}
