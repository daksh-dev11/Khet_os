import type { ReactNode } from "react";
import { resultCard, cardLabel, btn } from "@/lib/ui";
import { t } from "@/lib/i18n";
import { Notice } from "./Notice";

export function ComputedCard({loading,error,empty,offline,children,calculate}:{loading?:boolean;error?:string|null;empty?:boolean;offline?:boolean;children?:ReactNode;calculate?:()=>void}) {
  return <section className={resultCard}>
    <h2 className={cardLabel}>{t("common.computed")}</h2>
    {offline&&<Notice>{t("common.offline_banner")}</Notice>}
    {loading&&<Notice tone="info">{t("common.working")}</Notice>}
    {error&&<Notice tone="error">{t(`code.${error}`)}</Notice>}
    {empty&&!loading&&!error&&(
      <>
        <p className="text-base text-ink">{t("common.enter_details")}</p>
        {calculate&&<button className={btn.secondary} onClick={calculate}>{t("common.calculate")}</button>}
      </>
    )}
    {!empty&&!error&&children}
  </section>;
}
