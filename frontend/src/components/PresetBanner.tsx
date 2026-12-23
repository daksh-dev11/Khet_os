"use client";
import { useRouter } from "next/navigation";
import { useKhet } from "@/lib/session";
import { btn, provenanceBadge } from "@/lib/ui";
import { t } from "@/lib/i18n";
import { IconWarn } from "./icons";
export function PresetBanner() {
  const {activePresetId,resetSession}=useKhet(); const router=useRouter();
  if (!activePresetId) return null;
  return <div className="bg-warn-soft border-y-2 border-warn"><div className="max-w-2xl mx-auto px-4 py-2 flex flex-wrap items-center justify-between gap-3">
    <div className="flex flex-wrap items-center gap-3"><span className="flex items-center gap-3 text-base font-bold text-warn"><IconWarn/>{t("preset.banner")}</span><span className={provenanceBadge}>{t("common.reference_seed_data")}</span></div>
    <button className={btn.secondary} onClick={()=>{resetSession();router.push("/");}}>{t("common.reset")}</button>
  </div></div>;
}
