import Link from "next/link";
import type { ReactNode } from "react";
import { t } from "@/lib/i18n";
import { btn } from "@/lib/ui";
import { ProgressRail } from "./ProgressRail";
import type { Snapshot } from "@/lib/session";

export function StageShell({stage,title,snapshot,back,children}:{stage:number;title:string;snapshot:Snapshot;back:string;children:ReactNode}) {
  return <>
    <h1 className="text-2xl font-bold text-ink">{title}</h1>
    <ProgressRail stage={stage} snapshot={snapshot}/>
    {children}
    <Link href={back} className={btn.secondary}>{t("common.back")}</Link>
  </>;
}
