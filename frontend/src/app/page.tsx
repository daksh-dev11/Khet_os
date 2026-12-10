"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { btn, card } from "@/lib/ui";
import { t } from "@/lib/i18n";
import { health } from "@/lib/api";
import { useKhet } from "@/lib/session";

export default function Home() {
  const {snapshot,resetSession}=useKhet(); const [waking,setWaking]=useState(false);
  useEffect(()=>{let timer=setTimeout(()=>setWaking(true),2000);void health().finally(()=>clearTimeout(timer));return()=>clearTimeout(timer);},[]);
  return <>
    <h1 className="text-2xl font-bold text-ink">{t("app.title")}</h1>
    <p className="text-base text-ink">{t("app.tagline")}</p>
    {waking&&<p className="text-sm text-muted">{t("common.server_waking")}</p>}
    <Link className={btn.primary} href={snapshot.session_id&&snapshot.plot?"/stage/1":"/stage/1"}>{snapshot.plot?t("common.continue_plan"):t("common.start")}</Link>
    <button className={btn.secondary} onClick={resetSession}>{t("common.new_plan")}</button>
    {[["nashik_onion_1_5ha","preset.pill.a"],["karnal_wheat_3_2ha","preset.pill.b"],["jalna_tomato_0_8ha","preset.pill.c"]].map(([id,label])=><article key={id} className={card}><h2 className="text-lg font-bold">{t(label)}</h2><Link className={btn.secondary} href={`/demo?preset=${id}&stage=6`}>{t("common.open_stage6")}</Link></article>)}
  </>;
}
