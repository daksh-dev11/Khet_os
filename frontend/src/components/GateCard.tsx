"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import type { GateState, VerificationMode } from "@/types/khet";
import { card, cardLabel, btn, fieldHint } from "@/lib/ui";
import { t } from "@/lib/i18n";
import { ApiError, submitGate } from "@/lib/api";
import { requiredChecks } from "@/lib/gates";
import { useKhet, type Snapshot } from "@/lib/session";
import { StatusBadge } from "./StatusBadge";
import { GateCheckRow } from "./GateCheckRow";
import { Notice } from "./Notice";
import { PillGroup } from "./PillGroup";

export function GateCard({gateId,snapshot,onSubmitted,extraEvidence,electrician=false,dryRunPassed=true,presetActive=false}:{gateId:"G1"|"G2"|"G3"|"G4"|"G5"|"G6";snapshot:Snapshot;onSubmitted?:()=>void;extraEvidence?:Record<string,unknown>;electrician?:boolean;dryRunPassed?:boolean;presetActive?:boolean}) {
  const {applyEnvelope}=useKhet();const router=useRouter();
  const n=Number(gateId.slice(1)); const gate=snapshot.gates[gateId];
  const status=gate?.status??"locked";
  const [checks,setChecks]=useState<Record<string,boolean>>(gate?.checks??{});
  const [mode,setMode]=useState<VerificationMode|undefined>(gate?.verification_mode??undefined);
  const [error,setError]=useState<string|null>(null);
  const keys=requiredChecks(n,snapshot);
  const all=keys.every(k=>checks[k]);
  async function submit(reconfirm=false) {
    if (!gate?.input_hash) return;
    setError(null);
    try {
      const env=await submitGate(gateId,{input_hash:gate.input_hash,checks,reconfirm,evidence:{...(extraEvidence??{})},verification_mode:mode??null});
      await applyEnvelope(env);
      onSubmitted?.();
      if(n<6)router.push(`/stage/${n+1}`);
    } catch(cause) {
      if(cause instanceof ApiError&&cause.status===409&&snapshot.gates[gateId]?.status==="passed") {
        if(n<6)router.push(`/stage/${n+1}`);
        return;
      }
      setError(cause instanceof ApiError?cause.code:"REQUEST_VALIDATION_FAILED");
    }
  }
  const next = <button className={btn.secondary} onClick={()=>router.push(`/stage/${n+1}`)}>{t("common.next_stage")}</button>;
  return <section className={card}>
    <div className="flex items-center justify-between gap-3 border-b border-line pb-2"><h2 className={cardLabel}>{t("gate.title")}</h2><StatusBadge status={status}/></div>
    {error&&<Notice tone="error"><span role="alert">{t(`code.${error}`)}</span></Notice>}
    {status==="rejected"&&gate?.rejected_reason&&<Notice tone="error">{t(`code.${gate.rejected_reason}`)}</Notice>}
    <ul className="flex flex-col gap-3">
      {keys.map((k) => (
        <GateCheckRow
          key={k}
          checkName={k}
          checked={!!checks[k]}
          onChange={(v) => setChecks((old) => ({ ...old, [k]: v }))}
          disabled={status==="locked"||status==="passed"}
        />
      ))}
    </ul>
    {electrician&&<span className="inline-flex items-center gap-2 min-h-[32px] px-3 border-2 rounded text-sm font-bold bg-paper text-ink border-slate-900">{t("common.electrician")}</span>}
    {electrician&&<PillGroup name="gate-verification-mode" value={mode??"electrician_signed"} onChange={(value)=>setMode(value as VerificationMode)} options={[{value:"electrician_signed",label:"gate.mode.electrician_signed"},...(presetActive?[{value:"preset_attested",label:"gate.mode.preset_attested"}]:[])]}/>}
    {gate?.verification_mode&&<p className="text-sm text-muted">{t(`gate.mode.${gate.verification_mode}`)}</p>}
    {gate?.verification_mode==="remote_attested"&&<Notice tone="warn">{t("common.confidence_reduced")}</Notice>}
    {status==="locked"&&<p className={fieldHint}>{t("gate.locked_hint")}</p>}
    {status==="passed"&&next}
    {status!=="locked"&&status!=="passed"&&(
      <>
        {keys.length>0&&!all&&<p className={fieldHint}>{t("code.GATE_CHECKS_INCOMPLETE")}</p>}
        <button className={btn.primary} disabled={!all||(gateId==="G6"&&!dryRunPassed)} onClick={()=>submit(status==="invalidated")}>{status==="invalidated"?t("gate.still_correct"):t("gate.confirm")}</button>
      </>
    )}
  </section>;
}
