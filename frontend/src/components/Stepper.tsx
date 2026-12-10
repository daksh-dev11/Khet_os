import { btn, input } from "@/lib/ui";
export function Stepper({value,onChange,step=1,label}:{value:number;onChange:(n:number)=>void;step?:number;label:string}) {
  return <div className="flex items-stretch gap-3">
    <button type="button" aria-label={`${label} minus`} className={`${btn.secondary} w-14 text-2xl`} onClick={()=>onChange(Number((value-step).toFixed(2)))}>-</button>
    <input aria-label={label} inputMode="decimal" className={`${input} text-center text-2xl`} value={Number.isFinite(value)?value:""} onChange={(e)=>onChange(Number(e.target.value))}/>
    <button type="button" aria-label={`${label} plus`} className={`${btn.secondary} w-14 text-2xl`} onClick={()=>onChange(Number((value+step).toFixed(2)))}>+</button>
  </div>;
}
