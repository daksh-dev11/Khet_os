"use client";
import Link from "next/link";
import { t } from "@/lib/i18n";
import { useKhet } from "@/lib/session";
import { btn } from "@/lib/ui";
export default function OfflinePage(){useKhet();return <><p className="text-base text-ink">{t("common.offline_banner")}</p><Link className={btn.secondary} href="/stage/6">{t("stage.6.title")}</Link></>}
