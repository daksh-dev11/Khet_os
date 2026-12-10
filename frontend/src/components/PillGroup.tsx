import { t } from "@/lib/i18n";
export function PillGroup({name,value,options,onChange}:{name:string;value:string;options:Array<{value:string;label:string}>;onChange:(value:string)=>void}) {
  return <div role="radiogroup" className="flex flex-wrap gap-3">{options.map(option=><label key={option.value} className="relative">
    <input type="radio" name={name} value={option.value} checked={value===option.value} onChange={()=>onChange(option.value)} className="peer sr-only"/>
    <span className="flex items-center justify-center min-h-[48px] min-w-[48px] px-4 border-2 border-slate-900 rounded bg-paper text-base font-semibold peer-checked:bg-slate-900 peer-checked:text-white peer-focus-visible:outline peer-focus-visible:outline-4 peer-focus-visible:outline-offset-2 peer-focus-visible:outline-slate-900">{t(option.label)}</span>
  </label>)}</div>;
}
