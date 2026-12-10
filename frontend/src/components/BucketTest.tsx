"use client";

import { useEffect, useRef, useState } from "react";
import { btn, fieldLabel, input, kpiValue } from "@/lib/ui";
import { t } from "@/lib/i18n";
import { Stepper } from "./Stepper";

export function BucketTest({runs,onChange}:{runs:number[];onChange:(runs:number[])=>void}) {
  const [seconds,setSeconds]=useState(15);
  const [running,setRunning]=useState(false);
  const [litres,setLitres]=useState(10);
  const interval=useRef<ReturnType<typeof setInterval>|null>(null);
  useEffect(()=>()=>{if(interval.current)clearInterval(interval.current);},[]);
  function start(){
    if(running)return;
    setSeconds(15); setRunning(true);
    interval.current=setInterval(()=>setSeconds((old)=>{
      if(old<=1){if(interval.current)clearInterval(interval.current);interval.current=null;setRunning(false);try{const context=new AudioContext();const oscillator=context.createOscillator();oscillator.connect(context.destination);oscillator.start();setTimeout(()=>{oscillator.stop();void context.close();},300);}catch{};navigator.vibrate?.(300);return 0;}return old-1;
    }),1000);
  }
  function save(){if(running||runs.length>=3)return;onChange([...runs,litres]);}
  return <div className="flex flex-col gap-3">
    <p className="text-sm text-muted">{t("hyd.bucket_hint")}</p>
    <div className={`${kpiValue} text-8xl text-center`} aria-live="polite">{seconds}</div>
    {seconds===0&&<p className="text-base font-bold text-trip">{t("hyd.stop_flow")}</p>}
    <button className={btn.secondary} onClick={start} disabled={running||seconds<15&&seconds>0}>{t("hyd.bucket_start")}</button>
    <div className="flex flex-col gap-2"><span className={fieldLabel}>{t("hyd.bucket_litres")}</span><Stepper value={litres} step={0.5} label={t("hyd.bucket_litres")} onChange={setLitres}/></div>
    <button className={btn.secondary} onClick={save} disabled={running||runs.length>=3||seconds!==0}>{t("hyd.bucket_save")}</button>
    {runs.length>0&&<table className="w-full border-collapse text-sm"><thead><tr className="border-b-2 border-slate-900"><th className="text-left py-2">{t("hyd.run")}</th><th className="text-right py-2">{t("hyd.litres")}</th></tr></thead><tbody>{runs.map((run,index)=><tr key={`${index}-${run}`} className="border-b border-line"><td className="py-2 font-mono tabular-nums">{index+1}</td><td className="py-2 text-right font-mono tabular-nums">{run}</td></tr>)}</tbody></table>}
    <button className={btn.secondary} onClick={()=>onChange(runs.slice(0,-1))} disabled={runs.length===0}>{t("hyd.remove_last")}</button>
  </div>;
}
