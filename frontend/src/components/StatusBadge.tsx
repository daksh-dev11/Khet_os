import type { GateStatus } from "@/types/khet";
import { badge, badgeTone } from "@/lib/ui";
import { t } from "@/lib/i18n";
import { IconCheck, IconLock, IconWarn } from "./icons";

export function StatusBadge({status}:{status:GateStatus}) {
  const tone = status==="active" ? badgeTone.awaiting : badgeTone[status as keyof typeof badgeTone];
  return <span className={`${badge} ${tone}`}>
    {status==="passed"&&<IconCheck/>}{status==="locked"&&<IconLock/>}{(status==="rejected"||status==="invalidated")&&<IconWarn/>}
    {t(`gate.status.${status}`)}
  </span>;
}
