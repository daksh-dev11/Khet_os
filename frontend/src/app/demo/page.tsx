"use client";
import { Suspense, useEffect, useRef, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { useKhet } from "@/lib/session";
import { t } from "@/lib/i18n";
import { ApiError } from "@/lib/api";
function DemoInner(){
 const params=useSearchParams();const router=useRouter();const {applyPreset}=useKhet();const [error,setError]=useState<string|null>(null);const ranRef=useRef(false);
 useEffect(()=>{if(ranRef.current)return;ranRef.current=true;const preset=params.get("preset");const stage=Number(params.get("stage")??"1");if(!preset)return;void (async()=>{try{await applyPreset(preset,stage);router.replace(`/stage/${stage}`);}catch(cause){setError(cause instanceof ApiError?cause.code:"REQUEST_VALIDATION_FAILED");}})();},[params,router,applyPreset]);
 return <><p className="text-base text-ink">{t("common.server_waking")}</p>{error&&<p role="alert" className="text-base font-semibold text-trip">{t(`code.${error}`)}</p>}</>;
}
export default function DemoPage(){return <Suspense><DemoInner/></Suspense>}
