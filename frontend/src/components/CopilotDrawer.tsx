"use client";
import { useEffect, useState } from "react";
import { copilotAsk } from "@/lib/api";
import { copilotFaq,t } from "@/lib/i18n";
import { useKhet } from "@/lib/session";
import { fmtInr,fmtLph,fmtAmp,fmtHa,fmtM } from "@/lib/format";
import { badge,badgeTone,btn,input } from "@/lib/ui";

interface Message {source:"llm"|"fallback";answer:string;hash:string;error:string|null}
export function CopilotDrawer({open,onClose}:{open:boolean;onClose:()=>void}) {
 const {locale,snapshot,online}=useKhet();
 const [question,setQuestion]=useState(""); const [messages,setMessages]=useState<Message[]>([]);
 useEffect(()=>{if(open)setQuestion("");},[open]);
 if(!open)return null;
 function offlineAnswer(q:string){
  const text=q.toLowerCase();
  const items=copilotFaq();
  const item=items.find(candidate=>candidate.keywords.some(keyword=>text.includes(keyword.toLowerCase())))??items[0];
  if(!item)return t("copilot.faq_offline");
  const values:Record<string,string>={
   gross:fmtInr(snapshot.subsidy?.gross_inr??0),subsidy:fmtInr(snapshot.subsidy?.pmksy_subsidy_inr??0),net:fmtInr(snapshot.subsidy?.net_payable_inr??0),
   lph:fmtLph(snapshot.hydraulics?.q_lph??0),zone_count:String(snapshot.plan?.zone_count??snapshot.hydraulics?.zone_count??0),
   rated:fmtAmp(snapshot.plan?.electrician_card.rated_current_a??((snapshot.simProfile && typeof snapshot.simProfile==="object" && "rated_current_a" in snapshot.simProfile)?(snapshot.simProfile as {rated_current_a:number}).rated_current_a:0)),
   threshold:fmtAmp(snapshot.plan?.electrician_card.dry_run_threshold_a??0),area:fmtHa(snapshot.plot?.area_ha??0),
  };
  let answer=item.answer;
  for(const [key,value] of Object.entries(values))answer=answer.replaceAll(`{${key}}`,value);
  return answer;
 }
 async function ask(){
  if(!question.trim())return;
  if(!snapshot.plan){setMessages(old=>[...old,{source:"fallback",answer:t("copilot.read_only"),hash:"",error:null}]);return;}
  try{
   if(!navigator.onLine||!online)throw new Error("OFFLINE_NO_RECOMPUTE");
   const answer=await copilotAsk(question,locale);setMessages(old=>[...old,{source:answer.source,answer:answer.answer,hash:answer.summary_hash,error:answer.error}]);
  }catch(cause:any){
   const code=cause?.code as string|undefined;
   if(code==="COPILOT_RATE_LIMITED"||code==="COPILOT_NO_VERIFIED_SUMMARY"){setMessages(old=>[...old,{source:"fallback",answer:t(`code.${code}`),hash:"",error:code}]);return;}
   setMessages(old=>[...old,{source:"fallback",answer:`${offlineAnswer(question)} ${t("copilot.faq_offline")}`,hash:"",error:code??"OFFLINE_NO_RECOMPUTE"}]);
  }
 }
 return <div className="fixed inset-0 z-[1000] bg-paper text-ink flex flex-col" role="dialog" aria-modal="true" aria-label={t("copilot.title")}>
  <header className="border-b-2 border-slate-900 p-4 flex items-center justify-between"><h2 className="text-lg font-bold">{t("copilot.title")}</h2><button className={btn.secondary} onClick={onClose}>{t("common.close")}</button></header>
  <div className="flex-1 overflow-y-auto p-4 flex flex-col gap-3">{!snapshot.plan&&<p className="text-base">{t("copilot.read_only")}</p>}{messages.map((message,index)=><div key={index} className="border-b border-line py-3"><div className="flex flex-wrap items-center gap-2"><p className="font-mono text-sm">{t("copilot.source")}: {t(`copilot.source.${message.source}`)}{message.hash?` · ${t("copilot.summary_hash")} ${message.hash.slice(0,16)}`:""}</p>{message.source==="fallback"&&message.error==="COPILOT_OFFLINE_FAQ"&&<span className={`${badge} ${badgeTone.info}`}>{t("copilot.offline_safe_badge")}</span>}</div><p className="text-base leading-relaxed">{message.answer}</p></div>)}</div>
  <div className="border-t-2 border-slate-900 p-4 flex flex-col gap-3"><input className={input} value={question} onChange={e=>setQuestion(e.target.value)} placeholder={t("copilot.placeholder")} disabled={!snapshot.plan}/><button className={btn.primary} onClick={()=>void ask()} disabled={!snapshot.plan||!question.trim()}>{t("copilot.ask")}</button></div>
 </div>;
}
