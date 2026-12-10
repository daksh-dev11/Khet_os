"use client";
import { useRouter } from "next/navigation";
import { useKhet } from "@/lib/session";
import { btn } from "@/lib/ui";
import { t } from "@/lib/i18n";
import { IconWarn } from "./icons";
export function PresetBanner() {
  const {activePresetId,resetSession}=useKhet(); const router=useRouter();
  if (!activePresetId) return null;
  return <div className="bg-warn-soft border-y-2 border-warn"><div className="max-w-2xl mx-auto px-4 py-2 flex items-center justify-between gap-3">
    <span className="flex items-center gap-3 text-base font-bold text-warn"><IconWarn/>DEMO PRESET</span>
    <button className={btn.secondary} onClick={()=>{resetSession();router.push("/");}}>{t("common.reset")}</button>
  </div></div>;
}
