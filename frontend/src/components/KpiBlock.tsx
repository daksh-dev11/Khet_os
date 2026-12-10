import type { ReactNode } from "react";
import { kpi, kpiLabel, kpiValue, kpiUnit } from "@/lib/ui";
export function KpiBlock({label,value,unit}:{label:string;value:ReactNode;unit:string}) {
  return <div className={kpi}><span className={kpiLabel}>{label}</span><span><span className={kpiValue}>{value}</span>{" "}<span className={kpiUnit}>{unit}</span></span></div>;
}
