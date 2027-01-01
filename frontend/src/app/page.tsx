"use client";
import Link from "next/link";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { btn, card, provenanceBadge } from "@/lib/ui";
import { t } from "@/lib/i18n";
import { ApiError } from "@/lib/api";
import { useKhet } from "@/lib/session";

export default function Home() {
  const {snapshot,resetSession,applyPreset}=useKhet(); const [presetError,setPresetError]=useState<string|null>(null);const router=useRouter();
  async function openPreset(presetId:string,targetStage:number){setPresetError(null);try{await applyPreset(presetId,targetStage);router.push(`/stage/${targetStage}`);}catch(cause){setPresetError(cause instanceof ApiError?cause.code:"REQUEST_VALIDATION_FAILED");}}
  return <>
    <h1 className="text-2xl font-bold text-ink">{t("app.title")}</h1>
    <p className="text-base text-ink">{t("app.tagline")}</p>
    <Link className={btn.primary} href={snapshot.session_id&&snapshot.plot?"/stage/1":"/stage/1"}>{snapshot.plot?t("common.continue_plan"):t("common.start")}</Link>
    <button className={btn.secondary} onClick={()=>{resetSession();router.push("/stage/1");}}>{t("common.new_plan")}</button>
    {presetError&&<p role="alert" className="text-base font-semibold text-trip">{t(`code.${presetError}`)}</p>}
    {[["nashik_onion_1_5ha","preset.pill.a"],["karnal_wheat_3_2ha","preset.pill.b"],["jalna_tomato_0_8ha","preset.pill.c"]].map(([id,label])=><article key={id} className={card}><h2 className="text-lg font-bold">{t(label)}</h2><span className={provenanceBadge}>{t("common.reference_seed_data")}</span><button type="button" className={btn.secondary} onClick={()=>void openPreset(id,6)}>{t("common.open_stage6")}</button></article>)}
  </>;
}
