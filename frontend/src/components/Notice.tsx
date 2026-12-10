import { IconCheck, IconWarn } from "./icons";
import { noticeTone } from "@/lib/ui";

export function Notice({tone="info", children}:{tone?:keyof typeof noticeTone;children:React.ReactNode}) {
  let icon = <IconWarn />;
  if (tone === "ok") icon = <IconCheck />;
  if (tone === "info") icon = <></>;
  return <div className={noticeTone[tone]}>{icon}{children}</div>;
}
