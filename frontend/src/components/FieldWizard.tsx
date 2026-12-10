"use client";
import type { ReactNode } from "react";
import { useState } from "react";
import { btn } from "@/lib/ui";
import { t, getLocale } from "@/lib/i18n";
export function FieldWizard({fields,onNext}:{fields:Array<{label:string;control:ReactNode}>;onNext:()=>void}) {
  const [index,setIndex]=useState(0); const field=fields[index];
  function speak(){if(typeof window!=="undefined"&&window.speechSynthesis){const utterance=new SpeechSynthesisUtterance(field.label);utterance.lang=getLocale()==="hi"?"hi-IN":"en-IN";speechSynthesis.speak(utterance);}}
  return <div className="flex flex-col gap-4"><h2 className="text-base font-semibold text-ink">{field.label}</h2>{field.control}<button className={btn.secondary} onClick={speak}>{t("common.read_aloud")}</button><div className="flex gap-3"><button className={btn.secondary} disabled={index===0} onClick={()=>setIndex(index-1)}>{t("common.back")}</button><button className={btn.primary} onClick={()=>index===fields.length-1?onNext():setIndex(index+1)}>{index===fields.length-1?t("common.next"):t("common.next")}</button></div></div>;
}
