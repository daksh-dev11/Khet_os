import type { ReactNode } from "react";
import { card, cardLabel } from "@/lib/ui";
import { t } from "@/lib/i18n";
export function InputCard({children}:{children:ReactNode}) { return <section className={`${card} gap-4`}><h2 className={cardLabel}>{t("common.enter_details")}</h2>{children}</section>; }
