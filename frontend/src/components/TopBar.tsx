"use client";
import { useState } from "react";
import { t } from "@/lib/i18n";
import { btn } from "@/lib/ui";
import { useKhet } from "@/lib/session";
import { LangToggle } from "./LangToggle";
import { PresetBar } from "./PresetBar";
import { CopilotDrawer } from "./CopilotDrawer";
export function TopBar() {
  const [open,setOpen]=useState(false);const {locale}=useKhet();
  return <>
   <header lang={locale} className="sticky top-0 z-[900] bg-paper border-b-2 border-slate-900"><div className="max-w-2xl mx-auto px-4">
     <div className="flex flex-wrap items-center justify-between gap-3 min-h-[56px]"><span className="min-w-0 text-lg font-bold">{t("app.title")}</span><div className="flex flex-wrap items-center justify-end gap-2"><button className={btn.secondary} onClick={()=>setOpen(true)}>{t("help.open")}</button><LangToggle/></div></div>
    <PresetBar/>
   </div></header>
   <CopilotDrawer open={open} onClose={()=>setOpen(false)}/>
  </>;
}
