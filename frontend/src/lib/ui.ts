export const focus = "focus-visible:outline focus-visible:outline-4 focus-visible:outline-offset-2 focus-visible:outline-slate-900";
const base = `inline-flex items-center justify-center gap-3 min-h-[48px] min-w-[48px] px-4 border-2 rounded text-base font-semibold transition-colors duration-100 ${focus} disabled:bg-disabled disabled:text-muted disabled:border-line disabled:cursor-not-allowed`;
export const btn = {
  primary: `${base} w-full bg-field text-white border-field active:bg-field-press`,
  secondary: `${base} bg-paper text-ink border-slate-900 active:bg-[#EDEBE5]`,
  danger: `${base} w-full bg-trip text-white border-trip active:bg-trip-press`,
  tile: `${base} flex-col min-h-[56px] bg-paper text-ink border-slate-900 active:bg-[#EDEBE5]`,
};
export const card = "bg-paper border border-line rounded p-4 flex flex-col gap-3";
export const cardLabel = "text-sm font-bold uppercase tracking-wide text-muted border-b border-line pb-2";
export const resultCard = "bg-paper border-2 border-slate-900 rounded p-4 flex flex-col gap-3";
export const kpiGrid = "grid grid-cols-2 gap-3";
export const kpi = "border border-slate-900 bg-paper p-3 flex flex-col gap-1";
export const kpiLabel = "text-sm font-semibold text-muted";
export const kpiValue = "text-4xl font-bold tabular-nums leading-none text-ink";
export const kpiUnit = "text-base font-semibold text-muted tabular-nums";
export const kpiHero = "border-2 border-field bg-field-soft p-3 col-span-2 flex flex-col gap-1";
export const kpiHeroValue = "text-5xl font-bold tabular-nums leading-none text-field";
export const input = `min-h-[48px] w-full border-2 border-slate-900 bg-paper px-3 text-lg tabular-nums rounded ${focus}`;
export const fieldLabel = "text-base font-semibold text-ink";
export const fieldHint = "text-sm text-muted";
export const fieldError = "text-base font-semibold text-trip flex items-center gap-3";
export const badge = "inline-flex items-center gap-2 min-h-[32px] px-3 border-2 rounded text-sm font-bold";
export const provenanceBadge = "inline-flex items-center min-h-[32px] px-2 border border-line rounded text-sm font-medium text-muted";
export const badgeTone = {
  passed: "bg-field text-white border-field", awaiting: "bg-paper text-ink border-slate-900",
  rejected: "bg-paper text-trip border-trip", invalidated: "bg-warn-soft text-warn border-warn",
  locked: "bg-disabled text-muted border-line", info: "bg-paper text-ink border-slate-900",
};
export const tile = `relative flex items-center justify-center min-h-[48px] min-w-[48px] aspect-square border-2 rounded text-lg font-bold tabular-nums ${focus}`;
export const railTone = {
  locked: `${tile} bg-disabled text-muted border-line`,
  active: `${tile} bg-paper text-ink border-slate-900`,
  awaiting_hitl: `${tile} bg-paper text-ink border-slate-900 border-b-8 border-b-field`,
  passed: `${tile} bg-field text-white border-field`,
  rejected: `${tile} bg-paper text-trip border-trip`,
  invalidated: `${tile} bg-warn-soft text-warn border-warn`,
};
export const amberDot = "absolute top-1 right-1 h-3 w-3 rounded-full bg-warn";
const notice = "flex items-start gap-3 border-2 rounded p-3 text-base font-semibold";
export const noticeTone = {
  warn: `${notice} bg-warn-soft border-warn text-warn`,
  error: `${notice} bg-paper border-trip text-trip`,
  info: `${notice} bg-paper border-slate-900 text-ink`,
  ok: `${notice} bg-field-soft border-field text-field`,
};
export const printCard = "print-card bg-paper border-2 border-slate-900 rounded-none p-4 flex flex-col gap-3 text-ink";
export const tearLine = "border-t-2 border-dashed border-slate-900 my-1";
export const cardHeadRow = "flex items-baseline justify-between gap-3 border-b-2 border-slate-900 pb-2";
export const cardTitle = "text-xl font-bold tracking-wide";
export const skuCell = "font-mono text-sm font-bold";
export const cardKV = "grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-base";
export const simPanel = "bg-slate-950 text-slate-100 font-mono border-2 border-slate-900 rounded p-4 flex flex-col gap-3";
export const simHead = "flex items-center justify-between gap-3 border-b border-slate-700 pb-2";
export const simTitle = "text-sm font-bold uppercase tracking-widest text-slate-300";
export const simDevice = "text-sm text-slate-400";
export const simReadout = "border border-slate-700 bg-slate-900 p-3 flex flex-col gap-1";
export const simLabel = "text-sm font-bold uppercase text-slate-300";
export const simValue = "text-5xl font-bold tabular-nums leading-none text-slate-100";
export const simUnit = "text-base font-bold text-slate-300";
export const simBtn = "inline-flex items-center justify-center min-h-[48px] min-w-[48px] px-4 border-2 border-slate-100 rounded bg-slate-950 text-slate-100 text-base font-bold active:bg-slate-800 focus-visible:outline focus-visible:outline-4 focus-visible:outline-offset-2 focus-visible:outline-white disabled:border-slate-600 disabled:text-slate-500";
export const simInject = "inline-flex items-center justify-center w-full min-h-[64px] px-4 border-4 border-white rounded bg-trip text-white text-xl font-bold active:bg-trip-press focus-visible:outline focus-visible:outline-4 focus-visible:outline-offset-2 focus-visible:outline-white disabled:bg-slate-800 disabled:text-slate-500 disabled:border-slate-600";
export const relayClosed = "inline-flex items-center gap-3 min-h-[40px] px-3 border-2 border-relay bg-slate-950 text-relay text-lg font-bold";
export const relayTripped = "inline-flex items-center gap-3 min-h-[40px] px-3 border-2 border-trip bg-trip text-white text-lg font-bold";
export const simLog = "bg-black border border-slate-700 p-3 h-40 overflow-y-auto text-sm leading-relaxed text-slate-300";
