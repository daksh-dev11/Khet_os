"use client";
import { btn } from "@/lib/ui";
import { t, getLocale } from "@/lib/i18n";
import { useKhet } from "@/lib/session";
export function LangToggle() {
  const {locale,setLocale}=useKhet();
  return <button className={`${btn.secondary} min-w-[96px]`} onClick={()=>setLocale(locale==="en"?"hi":"en")}>{getLocale()==="en"?"हिन्दी":"English"}</button>;
}
