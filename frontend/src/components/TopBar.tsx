"use client";
import { t } from "@/lib/i18n";
import { LangToggle } from "./LangToggle";
import { PresetBar } from "./PresetBar";
export function TopBar() {
  return <header className="sticky top-0 z-20 bg-paper border-b-2 border-slate-900"><div className="max-w-2xl mx-auto px-4">
    <div className="flex items-center justify-between gap-3 min-h-[56px]"><span className="text-lg font-bold">{t("app.title")}</span><LangToggle/></div>
    <PresetBar/>
  </div></header>;
}
