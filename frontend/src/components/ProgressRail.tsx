import Link from "next/link";
import type { Snapshot } from "@/lib/session";
import { railTone, amberDot } from "@/lib/ui";
import { isStageReachable } from "@/lib/gates";
import { t } from "@/lib/i18n";
import { IconCheck, IconLock, IconWarn } from "./icons";

export function ProgressRail({stage,snapshot}:{stage:number;snapshot:Snapshot}) {
  return <ol className="grid grid-cols-6 gap-2" aria-label="progress">
    {[1,2,3,4,5,6].map(n => {
      const status = snapshot.gates[`G${n}`]?.status ?? (n===1?"active":"locked");
      const reachable = isStageReachable(n,snapshot);
      const content = status==="locked"?<IconLock/>:status==="passed"?<IconCheck/>:<>{n}{status==="rejected"&&<span className="absolute top-1 right-1"><IconWarn/></span>}{status==="invalidated"&&<span className={amberDot}/>}</>;
      const className = `${railTone[status]} ${n===stage?"ring-4 ring-slate-900 ring-offset-2 ring-offset-canvas":""}`;
      const label = `Stage ${n}, ${t(`gate.status.${status}`)}`;
      return <li key={n}>{reachable?<Link href={snapshot.preset_id?`/demo?preset=${snapshot.preset_id}&stage=${n}`:`/stage/${n}`} aria-label={label} className={className}>{content}</Link>:<span aria-disabled="true" aria-label={label} className={className}>{content}</span>}</li>;
    })}
  </ol>;
}
