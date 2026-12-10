import { IconCheck } from "./icons";
import { t } from "@/lib/i18n";
export function GateCheckRow({checkName,checked,onChange,disabled=false}:{checkName:string;checked:boolean;onChange:(v:boolean)=>void;disabled?:boolean}) {
  return <li><label className="relative flex items-center gap-3 w-full min-h-[56px] px-3 py-2 bg-paper border-2 border-slate-900 rounded cursor-pointer active:bg-[#EDEBE5]">
    <input type="checkbox" className="peer sr-only" checked={checked} disabled={disabled} onChange={(e)=>onChange(e.target.checked)}/>
    <span aria-hidden="true" className="flex h-8 w-8 shrink-0 items-center justify-center border-[3px] border-slate-900 bg-paper text-transparent peer-checked:bg-field peer-checked:border-field peer-checked:text-white peer-focus-visible:outline peer-focus-visible:outline-4 peer-focus-visible:outline-offset-2 peer-focus-visible:outline-slate-900"><IconCheck/></span>
    <span className="text-base font-semibold text-ink leading-snug">{t(`check.${checkName}`)}</span>
  </label></li>;
}
