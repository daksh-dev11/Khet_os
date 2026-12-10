"use client";
import { Suspense, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { applyPreset } from "@/lib/api";
import { useKhet } from "@/lib/session";
import { t } from "@/lib/i18n";
function DemoInner(){
 const params=useSearchParams();const router=useRouter();const {applyEnvelope}=useKhet();const [error,setError]=useState<string|null>(null);
 useEffect(()=>{const preset=params.get("preset");const stage=Number(params.get("stage")??"1");if(!preset)return;void applyPreset(preset,stage).then(env=>{applyEnvelope(env);router.replace(`/stage/${env.stage_reached}`);}).catch(cause=>setError(cause.code??"REQUEST_VALIDATION_FAILED"));},[params,router,applyEnvelope]);
 return <><p className="text-base text-ink">{t("common.server_waking")}</p>{error&&<p className="text-base font-semibold text-trip">{t(`code.${error}`)}</p>}</>;
}
export default function DemoPage(){return <Suspense><DemoInner/></Suspense>}
