# docs/UI.md: Khet-OS UI Specification

| Field | Value |
|---|---|
| Product | Khet-OS, retrofit-first irrigation planning OS for Indian smallholders |
| Document | UI, "Daylight Field-Manual & Hardware Ledger" |
| Version / Date | 1.0.0 / 2026-12-04 |
| Depends on | Files 01, 02, 03. Field names, enum values, gate statuses, i18n keys and error codes are binding and are cited by section (§). |
| Audience | GitHub Copilot Agents (`pwa` work). Strict and prescriptive. If a rule here conflicts with a generic habit, this file wins. |
| Stack | Next.js App Router, TypeScript, Tailwind CSS **3.4** (pinned, audit P0-12), Serwist. Raw Leaflet. System fonts only. |

Normative words (MUST, MUST NOT, SHOULD) follow RFC 2119.

---

## 0. Design intent

A farmer standing in a field at noon, on a ₹6,000 phone, reads this screen like a **field manual** and fills it in like a **hardware ledger**: ruled boxes, hard borders, big numbers, one green action. A judge with 3 minutes must see numbers, gates and hardware, not marketing.

Three words: **paper, ink, relay**.
- Paper: warm off-white canvas, white ruled cards, sharp 4 px corners.
- Ink: near-black text, slate borders, tabular numbers.
- Relay: one green for "verified/go", one red for "tripped", one amber for "check this".

---

## 1. Anti-slop ban list (MUST NOT)

Copilot MUST NOT introduce any of the following. CI greps for the starred items (§14).

| Banned | Use instead |
|---|---|
| Purple, indigo, violet, pink, or any gradient `bg-gradient-*`, `from-*`, `to-*` (*) | Flat colours from §2 only |
| Dark mode: no `dark:` variants, no `prefers-color-scheme` theming, no theme toggle (*) | One daylight theme. The simulator panel (§11) is a fixed instrument, not a theme. |
| Glassmorphism: `backdrop-blur-*`, `bg-opacity-*`, translucent card fills (*) | Opaque fills |
| Hero sections, floating cards, drop-shadow stacks: `shadow-md/lg/xl/2xl` (*) | `border` only. The sole allowed shadow is none. |
| Rounded-bubble UI: `rounded-lg/xl/2xl/3xl` (*) | `rounded` (4 px) or `rounded-none`. `rounded-full` only for the 12 px amber dot. |
| Stock or decorative illustrations, emoji as UI, background patterns | Nothing. Whitespace and rules. |
| Framer Motion, any animation library, `animate-*` utilities (*) | `transition-colors duration-100` only. Honour `prefers-reduced-motion`. |
| Icon fonts, icon libraries (`lucide-react`, `react-icons`, FontAwesome) (*) | The five inline SVG icons in §4 |
| Web fonts, `next/font/google` (*) | System stack in §3 |
| WebGL, canvas charts, chart libraries | Numbers in KPI blocks. The simulator shows readouts, not graphs. |
| Tiny text: `text-xs`, `text-[11px]` on screen (*) | Minimum `text-sm` (14 px). `text-xs` allowed only inside `@media print`. |
| Colour as the only status signal | Every status carries a text label and an icon or shape (§7.4) |
| SaaS copy: "Revolutionizing", "AI-powered", "insights", "seamless", "unlock", "supercharge", "empower", "smart" as a marketing adjective, exclamation marks | Plain utility copy (§13) |
| Toasts that auto-dismiss, modals for forms, carousels, tooltips on hover | Inline banners that stay until resolved |
| Sliders (`<input type="range">`) | Steppers and pills (§6) |

---

## 2. Palette (exact, Tailwind tokens)

Add to `frontend/tailwind.config.ts`. These are the **only** custom colours. Tailwind `slate-*` and `white` remain available for the slate-ink family; no other default palette (no `indigo`, `purple`, `blue`, `emerald` classes).

```ts
import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    borderRadius: { none: "0px", DEFAULT: "4px", full: "9999px" },
    extend: {
      colors: {
        canvas: "#F6F5F0",          // page background, khadi tint
        paper: "#FFFFFF",           // card surface
        line: "#D6D3CD",            // 1px card borders, dividers
        ink: "#1C1917",             // body text on canvas/paper
        muted: "#57534E",           // secondary text (7.0:1 on canvas)
        field: { DEFAULT: "#155E3A", press: "#0F4A2D", soft: "#E6F1EA" },   // primary / verified
        warn: { DEFAULT: "#B45309", soft: "#FEF3C7" },                     // warning / subsidy / invalidated
        relay: "#16A34A",           // relay CLOSED / live (on slate-950 only)
        trip: { DEFAULT: "#DC2626", press: "#B91C1C" },                    // fault / rejected
        disabled: "#E7E5E0",
      },
      fontFamily: {
        sans: ['system-ui', '-apple-system', '"Segoe UI"', 'Roboto', '"Noto Sans Devanagari"', '"Noto Sans"', 'Mangal', 'sans-serif'],
        mono: ['ui-monospace', '"SFMono-Regular"', 'Menlo', 'Consolas', '"Roboto Mono"', 'monospace'],
      },
      minHeight: { tap: "48px" },
      minWidth: { tap: "48px" },
    },
  },
  plugins: [],
};
export default config;
```

### 2.1 Colour rules

| Token | Hex | Use | Contrast |
|---|---|---|---|
| `canvas` | `#F6F5F0` | `<body>` background | ink on it ≥ 15:1 |
| `paper` | `#FFFFFF` | every card, input, row | |
| `line` | `#D6D3CD` | card border (1 px), row dividers | decorative only |
| `ink` | `#1C1917` | all body text | |
| `muted` | `#57534E` | labels, units, hints | ≥ 7:1 on canvas |
| `field` | `#155E3A` | primary button, verified state, passed tile | white on it ≥ 7:1 |
| `field-soft` | `#E6F1EA` | verified result strip | `field` text on it ≥ 6:1 |
| `slate-900` | `#0F172A` | hard borders on inputs, secondary buttons, KPI borders, print cards | |
| `slate-950` | `#020617` | simulator panel background only | |
| `warn` on `warn-soft` | `#B45309` on `#FEF3C7` | warnings, subsidy figures, invalidated gates | 4.5:1: use `font-semibold` and at least 16 px |
| `relay` | `#16A34A` | `CLOSED` / live badge **on slate-950 only** | 3.3:1 on white: MUST NOT be text on light surfaces |
| `trip` | `#DC2626` | fault, `TRIPPED`, rejected gate, inject button | white on it 4.8:1: bold, 16 px+ |

Subsidy figures use `text-warn`. The word "Subsidy" and a `₹` sign always accompany the number, so colour is never the only signal.

---

## 3. Typography

| Role | Classes |
|---|---|
| Page title (app bar) | `text-lg font-bold text-ink` |
| Stage title | `text-2xl font-bold text-ink` |
| Card section label | `text-sm font-bold uppercase tracking-wide text-muted` |
| Body | `text-base text-ink` (16 px) |
| Helper / hint | `text-sm text-muted` |
| KPI value | `text-4xl font-bold tabular-nums leading-none text-ink` |
| KPI unit | `text-base font-semibold text-muted` |
| SKU / hash / serial log | `font-mono text-sm` |

Rules:
- Every figure (LPH, ₹, A, V, ha, m, minutes, %) MUST carry `tabular-nums`.
- SKUs (`DRP-LAT-16-1P6`), `input_hash`, `device_id` and the ESP32 log MUST be `font-mono`.
- Latin digits everywhere, including Hindi mode (File 01 §9.4). Never use `hi-IN` number formatting.
- Hindi needs line height: body in Hindi uses `leading-relaxed`. Set `<html lang={locale}>`.
- No italics, no letter-spaced body text, no text under 14 px on screen.

### 3.1 Number formatting (the only "math" allowed in the browser)

`frontend/src/lib/format.ts`. Display only; values come from the server (File 01 §0 rounding).

```ts
const inr = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 0, numberingSystem: "latn" });
const int = inr;
const d1 = new Intl.NumberFormat("en-IN", { minimumFractionDigits: 1, maximumFractionDigits: 1, numberingSystem: "latn" });
const d2 = new Intl.NumberFormat("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2, numberingSystem: "latn" });

export const fmtInr = (n: number) => `₹${inr.format(n)}`;        // 126800 -> ₹1,26,800
export const fmtLph = (n: number) => int.format(n);               // 11520 -> 11,520
export const fmtHa = (n: number) => d2.format(n);                 // 2 decimals
export const fmtM = (n: number) => d1.format(n);                  // 1 decimal
export const fmtAmp = (n: number) => d2.format(n);                // 7.63
export const fmtMin = (n: number) => int.format(Math.round(n));
```

---

## 4. Icons: exactly five inline SVGs

`frontend/src/components/icons.tsx`. Each is `h-6 w-6`, `fill="none" stroke="currentColor" strokeWidth={3}`, `aria-hidden="true"`. No others MAY be added without an ADR.

| Name | Used for |
|---|---|
| `IconCheck` | passed tile, ticked gate box, verified badge |
| `IconLock` | locked tile, locked gate hint |
| `IconWarn` (triangle with bar) | warnings, invalidated, rejected |
| `IconPhone` | KVK `Call` button |
| `IconPin` | KVK `Directions`, map `Use my location` |

```tsx
const base = { width: 24, height: 24, viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: 3, strokeLinecap: "square" as const, strokeLinejoin: "miter" as const, "aria-hidden": true };
export const IconCheck = () => (<svg {...base}><path d="M4 12l5 5L20 6" /></svg>);
export const IconLock = () => (<svg {...base}><rect x="5" y="11" width="14" height="9" /><path d="M8 11V7a4 4 0 018 0v4" /></svg>);
export const IconWarn = () => (<svg {...base}><path d="M12 3L2 21h20L12 3z" /><path d="M12 10v5M12 18v.5" /></svg>);
export const IconPhone = () => (<svg {...base}><path d="M5 3h4l2 5-2.5 1.5a11 11 0 006 6L16 13l5 2v4a2 2 0 01-2 2A16 16 0 013 5a2 2 0 012-2z" /></svg>);
export const IconPin = () => (<svg {...base}><path d="M12 21s7-6.5 7-12a7 7 0 10-14 0c0 5.5 7 12 7 12z" /><circle cx="12" cy="9" r="2.5" /></svg>);
```

Print, Share, Start, Stop and Reset buttons are **text-only**.

---

## 5. Layout

### 5.1 Page shell (`app/layout.tsx`)

```tsx
<html lang={locale}>
  <body className="bg-canvas text-ink font-sans antialiased min-h-screen">
    <TopBar />
    {preset && <PresetBanner />}
    <main className="max-w-2xl mx-auto px-4 pb-24 pt-4 flex flex-col gap-4">{children}</main>
  </body>
</html>
```

- One column at every width. `max-w-2xl mx-auto px-4 pb-24` on `<main>` is mandatory. No side-by-side layouts except KPI grids (`grid-cols-2`) and the three-up Gross / Subsidy / Net row (§10, stacks to 1 column below 360 px).
- Vertical rhythm: `gap-4` between the four stage blocks. Inside cards `gap-3`.
- `pb-24` clears the bottom edge so the last Gate button is never under a browser bar.

### 5.2 TopBar (sticky)

Two rows, `sticky top-0 z-20`, opaque, hard bottom border.

```tsx
<header className="sticky top-0 z-20 bg-paper border-b-2 border-slate-900">
  <div className="max-w-2xl mx-auto px-4">
    <div className="flex items-center justify-between gap-3 min-h-[56px]">
      <span className="text-lg font-bold">{t("app.title")}</span>
      <LangToggle />
    </div>
    <PresetBar />   {/* row 2 */}
  </div>
</header>
```

**LangToggle** (label from `lang.toggle`): secondary button, `min-w-[96px]`.

**PresetBar**: one horizontally scrolling row, `-mx-4 px-4` so it bleeds to screen edges, no visible scrollbar needed but scroll MUST work by touch.

```tsx
<nav aria-label={t("preset.bar_title")}
     className="flex items-center gap-3 overflow-x-auto -mx-4 px-4 pb-3">
  {/* presets: preset ids from File 01 §7 */}
  <PillLink preset="nashik_onion_1_5ha" label={t("preset.pill.a")} />   {/* Nashik 1.5ha */}
  <PillLink preset="karnal_wheat_3_2ha" label={t("preset.pill.b")} />   {/* Karnal 3.2ha */}
  <PillLink preset="jalna_tomato_0_8ha" label={t("preset.pill.c")} />   {/* Jalna 0.8ha */}
  <span className="h-8 w-px bg-slate-900 shrink-0" aria-hidden="true" />
  {[1, 2, 3, 4, 5, 6].map(n => <StageJump key={n} n={n} />)}
</nav>
```

Pill recipe (`PillLink` and `StageJump`):

```
shrink-0 inline-flex items-center justify-center min-h-[48px] min-w-[48px] px-4 border-2 border-slate-900 rounded bg-paper text-base font-semibold text-ink whitespace-nowrap transition-colors duration-100 active:bg-[#EDEBE5] focus-visible:outline focus-visible:outline-4 focus-visible:outline-offset-2 focus-visible:outline-slate-900
```

Selected (active preset or current stage): `bg-slate-900 text-white`.
`StageJump` shows only the digit `1`…`6`, `aria-label={t("stage.jump") + " " + n}`.
A stage jump is `disabled` (disabled recipe, §6.1) unless that stage is reachable: previous gate is `passed`, or a preset is active (File 01 §7, the server still enforces locks with 409).

**i18n keys to add** (en/hi) in addition to File 03 §2.4: `preset.pill.a` = "Nashik 1.5ha" / "नाशिक 1.5 हे.", `preset.pill.b` = "Karnal 3.2ha" / "करनाल 3.2 हे.", `preset.pill.c` = "Jalna 0.8ha" / "जालना 0.8 हे.".

### 5.3 DEMO PRESET banner

Persistent while `session.preset_id` is set (File 01 §7). Not sticky, sits above `<main>`'s first card.

```tsx
<div className="bg-warn-soft border-y-2 border-warn">
  <div className="max-w-2xl mx-auto px-4 py-2 flex items-center justify-between gap-3">
    <span className="flex items-center gap-3 text-base font-bold text-warn"><IconWarn />{t("preset.banner")}</span>
    <button className={btn.secondary}>{t("common.reset")}</button>
  </div>
</div>
```

### 5.4 Stage screen anatomy (strict 4-block stack)

Every `/stage/[n]` screen renders, in this order and nothing else between them:

1. `ProgressRail`
2. `InputCard`
3. `ComputedCard`
4. `GateCard`

Plus the stage title (`stage.<n>.title`, `text-2xl font-bold`) above block 1 and a `Back` secondary button below block 4. Stage 6 follows §9 to §12 inside blocks 3 and 4's region. No fifth block. Banners (§8) go **inside** the block they concern.

---

## 6. Core component recipes

All recipes live in `frontend/src/lib/ui.ts` as exported string constants. Components import them. Do not inline different variants.

```ts
export const focus = "focus-visible:outline focus-visible:outline-4 focus-visible:outline-offset-2 focus-visible:outline-slate-900";
```

### 6.1 Buttons

```ts
const base = `inline-flex items-center justify-center gap-3 min-h-[48px] min-w-[48px] px-4 border-2 rounded text-base font-semibold transition-colors duration-100 ${focus} disabled:bg-disabled disabled:text-muted disabled:border-line disabled:cursor-not-allowed`;

export const btn = {
  primary:   `${base} w-full bg-field text-white border-field active:bg-field-press`,        // the one action per card
  secondary: `${base} bg-paper text-ink border-slate-900 active:bg-[#EDEBE5]`,
  danger:    `${base} w-full bg-trip text-white border-trip active:bg-trip-press`,           // ONLY "Inject dry-run fault"
  tile:      `${base} flex-col min-h-[56px] bg-paper text-ink border-slate-900 active:bg-[#EDEBE5]`, // KVK Call / Directions
};
```

Rules:
- One `btn.primary` per card. It is the gate submit or the stage's compute action.
- A disabled primary stays visible and states why in the line above it ("Tick every physical check to continue." → `code.GATE_CHECKS_INCOMPLETE`).
- Buttons are 12 px apart (`gap-3` on the parent). Icon + label inside a button use `gap-3`.

### 6.2 Cards

```ts
export const card = "bg-paper border border-line rounded p-4 flex flex-col gap-3";     // InputCard, GateCard
export const cardLabel = "text-sm font-bold uppercase tracking-wide text-muted border-b border-line pb-2";
export const resultCard = "bg-paper border-2 border-slate-900 rounded p-4 flex flex-col gap-3"; // ComputedCard
```

- Corners 4 px, 1 px `#D6D3CD` border, no shadow, no gradient. The ComputedCard is the only card with a 2 px slate border, so results visibly outrank inputs.
- Each card starts with a `cardLabel` row (e.g. "Water and pipes", "Computed", "Confirm on the ground").

### 6.3 KPI block

```ts
export const kpiGrid = "grid grid-cols-2 gap-3";
export const kpi = "border border-slate-900 bg-paper p-3 flex flex-col gap-1";
export const kpiLabel = "text-sm font-semibold text-muted";
export const kpiValue = "text-4xl font-bold tabular-nums leading-none text-ink";
export const kpiUnit = "text-base font-semibold text-muted tabular-nums";
export const kpiHero = "border-2 border-field bg-field-soft p-3 col-span-2 flex flex-col gap-1";   // one hero KPI per ComputedCard
export const kpiHeroValue = "text-5xl font-bold tabular-nums leading-none text-field";
```

```tsx
<div className={kpi}>
  <span className={kpiLabel}>{t("hyd.flow.label")}</span>
  <span><span className={kpiValue}>{fmtLph(h.q_lph)}</span> <span className={kpiUnit}>LPH</span></span>
</div>
```

Rules:
- Max **one** `kpiHero` per ComputedCard, followed by up to six `kpi` blocks.
- Unit text (`LPH`, `ha`, `A`, `min`, `m/s`, `m`) is always shown beside the number, never only in a label.
- Subsidy and Net values: `text-warn` for Subsidy, `text-ink` for Gross, `text-field` for Net payable (hero).
- Values render exactly the server field. Do not compute (e.g. never divide `total_run_minutes` by 60 in the browser).

### 6.4 Inputs, steppers, pills

```ts
export const input = `min-h-[48px] w-full border-2 border-slate-900 bg-paper px-3 text-lg tabular-nums rounded ${focus}`;
export const fieldLabel = "text-base font-semibold text-ink";
export const fieldHint = "text-sm text-muted";
export const fieldError = "text-base font-semibold text-trip flex items-center gap-3";   // icon + text, never colour alone
```

**Stepper** (numbers: budget, litres collected, HP, hours). Replaces sliders.

```tsx
<div className="flex items-stretch gap-3">
  <button type="button" aria-label="minus" className={btn.secondary + " w-14 text-2xl"}>−</button>
  <input inputMode="decimal" className={input + " text-center text-2xl"} />
  <button type="button" aria-label="plus" className={btn.secondary + " w-14 text-2xl"}>+</button>
</div>
```

**Radio pill group** (crop, water source, pump type, comfort level, method). Native radio, visually hidden, label is the target.

```tsx
<div role="radiogroup" className="flex flex-wrap gap-3">
  <label className="relative">
    <input type="radio" name="crop_id" value="onion" className="peer sr-only" />
    <span className={`flex items-center justify-center min-h-[48px] min-w-[48px] px-4 border-2 border-slate-900 rounded bg-paper text-base font-semibold
      peer-checked:bg-slate-900 peer-checked:text-white peer-focus-visible:outline peer-focus-visible:outline-4 peer-focus-visible:outline-offset-2 peer-focus-visible:outline-slate-900`}>
      {t("crop.onion")}
    </span>
  </label>
</div>
```

**Yes/No toggle** (has pump, has filter, has spare phone): two radio pills `Yes` / `No` side by side (`grid grid-cols-2 gap-3`). No switch widgets.

**Select**: native `<select>` with the `input` recipe plus `appearance-auto`. Used only for `state_code`, `sowing_date` (native `<input type="date">`) and enums with more than 6 values.

### 6.5 Status badge (text + shape, never colour alone)

```ts
export const badge = "inline-flex items-center gap-2 min-h-[32px] px-3 border-2 rounded text-sm font-bold";
export const badgeTone = {
  passed:      "bg-field text-white border-field",
  awaiting:    "bg-paper text-ink border-slate-900",
  rejected:    "bg-paper text-trip border-trip",
  invalidated: "bg-warn-soft text-warn border-warn",
  locked:      "bg-disabled text-muted border-line",
  info:        "bg-paper text-ink border-slate-900",
};
```

Badges are not tap targets (32 px height is allowed because they are not interactive). Anything tappable follows the 48 px rule.

---

## 7. Stage blocks

### 7.1 ProgressRail

Six numbered tiles. Not "pills": rectangular 4 px tiles to match the ledger. Gate statuses are File 01 §2.2 (`locked`, `active`, `awaiting_hitl`, `passed`, `rejected`, `invalidated`).

```tsx
<ol className="grid grid-cols-6 gap-2" aria-label="progress">
  {[1,2,3,4,5,6].map(n => <RailTile key={n} n={n} status={gates[`G${n}`].status} current={n === stage} />)}
</ol>
```

`gap-2` (8 px) is the **only** permitted exception to `gap-3`: six 48 px tiles plus five 12 px gaps (348 px) do not fit a 360 px phone with `px-4`; 8 px still meets File 01 §9.1 (≥ 8 px). Tiles are `aspect-square min-h-[48px] min-w-[48px]`.

```ts
const tile = `relative flex items-center justify-center min-h-[48px] min-w-[48px] aspect-square border-2 rounded text-lg font-bold tabular-nums ${focus}`;
export const railTone = {
  locked:        `${tile} bg-disabled text-muted border-line`,                       // shows IconLock instead of digit
  active:        `${tile} bg-paper text-ink border-slate-900`,
  awaiting_hitl: `${tile} bg-paper text-ink border-slate-900 border-b-8 border-b-field`,   // thick green underline = waiting on you
  passed:        `${tile} bg-field text-white border-field`,                         // shows IconCheck instead of digit
  rejected:      `${tile} bg-paper text-trip border-trip`,                           // digit + IconWarn badge text via aria-label
  invalidated:   `${tile} bg-warn-soft text-warn border-warn`,                       // digit + amber dot
};
export const amberDot = "absolute top-1 right-1 h-3 w-3 rounded-full bg-warn";        // invalidated only
```

- `current` tile adds `ring-4 ring-slate-900 ring-offset-2 ring-offset-canvas`.
- Each tile has `aria-label="Stage 4, Verified"` using `gate.status.<status>` strings.
- Tiles are `<a>` links to `/stage/n` when reachable, otherwise `<span aria-disabled="true">`.

### 7.2 InputCard

`card` recipe. Layout: `cardLabel`, then fields stacked, `gap-4` between fields. One field = label, control, optional hint, optional `fieldError`.
- Guided mode (`resources.ui_mode = "guided"`, File 01 §6.3.2): **one field per screen**, Hindi first, a `Read aloud` secondary button (`speechSynthesis`, text-only) under each label, and a `Next` primary button. Standard mode shows all fields of the stage.
- The inputs card never shows computed numbers except echoes of the farmer's own entry.

### 7.3 ComputedCard

`resultCard` recipe. Order inside: `cardLabel` ("Computed"), source badge row (if any), `kpiHero`, `kpiGrid`, advisory banners (§8).
- Empty state before compute: one line "Enter the details above and press Calculate." plus `btn.secondary` Calculate. No skeleton shimmer.
- While loading: the button text becomes "Working…" and the button is disabled. No spinner animation.
- After a domain reject (R17, `data = {}`): the card shows a `trip` error line using `t("code." + gate.rejected_reason)` and no KPIs.
- Offline: show the last verified result with the `code.OFFLINE_NO_RECOMPUTE` banner and a `preview`/`stale` badge (§8).

Per-stage KPI sets (fields from File 01 §6):

| Stage | Hero KPI | KPIs |
|---|---|---|
| 1 | `plot.area_ha` ha | `area_acres`, `area_bigha` (with `plot.factor_used`), `days_after_sowing`, `kc_today`, `net_irrigation_need_7d_mm` mm |
| 2 | nearest KVK `distance_km` km | soil classes as badges (`n_class`…`oc_class`), `composite_samples` |
| 3 | `budget_inr_per_ha` ₹/ha | `budget_band` badge, `gateway_qualified` badge, per-asset `reuse_status` badge |
| 4 | `q_lph` LPH | `velocity_m_s` m/s + class badge, `hf_per_100m` m/100 m + class badge, `zone_count`, `zone_area_ha` ha, `zone_run_minutes` min, `total_run_minutes` min, `water_sufficiency` badge, `deficit_pct` % |
| 5 | `net_payable_inr` ₹ | Gross, Subsidy, `affordable` badge, `kusum.indicative_cfa_inr` ₹ |
| 6 | `delta_line_count` lines + `gross_inr` ₹ | `zone_count`, `rated_current_a` A, `dry_run_threshold_a` A |

### 7.4 GateCard

The physical verification checklist. `card` recipe, with a header row: `cardLabel` "Confirm on the ground" (`gate.title`) and the gate status badge (`gate.status.<status>`) right-aligned.

```tsx
<section className={card} aria-labelledby="gate-title">
  <div className="flex items-center justify-between gap-3 border-b border-line pb-2">
    <h2 id="gate-title" className="text-sm font-bold uppercase tracking-wide text-muted">{t("gate.title")}</h2>
    <StatusBadge status={gate.status} />
  </div>
  <ul className="flex flex-col gap-3">{keys.map(k => <GateCheckRow key={k} k={k} />)}</ul>
  <ModeLine />                  {/* gate.mode.<verification_mode>, text-sm text-muted */}
  <p className={fieldHint}>{missingHint}</p>
  <button className={btn.primary} disabled={!allTicked}>{t("gate.confirm")}</button>
</section>
```

**GateCheckRow** (thick checkbox, full-width row, ≥ 56 px, whole row tappable). Check keys and strings: `required_checks(n, session)` (File 02 §2.3.5) and `check.<key>` i18n.

```tsx
<li>
  <label className="relative flex items-center gap-3 w-full min-h-[56px] px-3 py-2 bg-paper border-2 border-slate-900 rounded cursor-pointer active:bg-[#EDEBE5]">
    <input type="checkbox" className="peer sr-only" checked={v} onChange={...} />
    <span aria-hidden="true"
      className="flex h-8 w-8 shrink-0 items-center justify-center border-[3px] border-slate-900 bg-paper text-transparent
                 peer-checked:bg-field peer-checked:border-field peer-checked:text-white
                 peer-focus-visible:outline peer-focus-visible:outline-4 peer-focus-visible:outline-offset-2 peer-focus-visible:outline-slate-900">
      <IconCheck />
    </span>
    <span className="text-base font-semibold text-ink leading-snug">{t(`check.${k}`)}</span>
  </label>
</li>
```

Gate behaviour (UI side):
- `locked`: whole GateCard `opacity-100`, rows `disabled`, shows `IconLock` + `gate.locked_hint`. Never greyed to unreadable.
- `awaiting_hitl`: rows enabled, primary enabled only when every row is ticked **and** the server returned `input_hash`.
- `invalidated`: rows keep their ticks; the primary becomes `gate.still_correct` (one tap, `reconfirm: true`, File 02 §2.3.5) with a `badgeTone.invalidated` header badge.
- `rejected`: a `trip` error line with `t("code." + rejected_reason)` above the rows; rows editable.
- `passed`: header badge `passed`, rows read-only (ticks remain), mode line shown, primary replaced by a `btn.secondary` "Next stage".
- The client never computes `input_hash`; it echoes the server's value.
- G1 `verification_mode` line: `gate.mode.on_site` or `gate.mode.remote_attested` (the latter in a `warn` banner "reduced confidence").
- G6 rows 3 to 6 are labelled "Electrician" (small `badge info`), since the electrician ticks them (File 01 §6.6.7).

---

## 8. Banners and notices

One component, `Notice`, inline inside the card that owns it. Never a toast, never a modal.

```ts
const notice = "flex items-start gap-3 border-2 rounded p-3 text-base font-semibold";
export const noticeTone = {
  warn:  `${notice} bg-warn-soft border-warn text-warn`,          // advisories, provisional, estimated, reduced confidence
  error: `${notice} bg-paper border-trip text-trip`,              // rejected, blocks
  info:  `${notice} bg-paper border-slate-900 text-ink`,          // preview, offline
  ok:    `${notice} bg-field-soft border-field text-field`,       // verified
};
```

Each notice starts with `IconWarn` (warn and error) or `IconCheck` (ok) and carries text from i18n `code.<CODE>` or `common.*`. Required notices:

| Situation | Tone | Key |
|---|---|---|
| Unsynced turf area | info + `preview` badge | `common.preview`, `code.OFFLINE_AREA_PREVIEW` |
| Weather fallback | warn | `common.estimated_weather` |
| Soil baseline mode | warn | `soil.provisional_banner` |
| Offline | info | `common.offline_banner` |
| Seed data | info (under every KPI group using prices/subsidy) | `common.indicative` |
| `HYD_FRICTION_MARGINAL`, `HYD_VELOCITY_EXCESSIVE`, advisory flags | warn | `code.<flag>` |
| `HYD_FRICTION_HIGH`, `HYD_WATER_DEFICIT`, `PLAN_BUDGET_EXCEEDED` | warn | `code.<flag>` (required action stated in the text) |
| Any `rejected_reason` / HTTP error | error | `code.<CODE>` (unknown code falls back to `code.REQUEST_VALIDATION_FAILED`) |
| ESRI imagery | always on map | Leaflet attribution control (§9.1), never hidden |

Error text is only ever `t("code." + error.code)`. Never print a stack trace, SQL, or raw message.

---

## 9. Stage-specific input widgets

### 9.1 Map (Stage 1, Stage 6)

- Raw Leaflet inside a `"use client"` component loaded with `next/dynamic({ ssr: false })`; `useEffect` mounts and returns `() => map.remove()`; markers are `L.divIcon` (no default PNG icons). Tile layer `crossOrigin: true` (File 02 §3.1).
- Map frame: `border-2 border-slate-900 rounded h-[360px] w-full`. Polygon stroke `#155E3A`, 3 px, fill `#155E3A` at 0.15. Zone polygons use the five-colour CSS ledger palette below, stroke 3 px, fill opacity 0.25, with a bold `Z1`…`Z6` label `divIcon` (`bg-paper border border-slate-900 px-1 font-bold`).

  Zone colours (no purple, no pink): `#155E3A`, `#B45309`, `#0F172A`, `#0E7490`, `#7C2D12`, `#4D7C0F`. Colour is never the only identifier; the label is.
- Controls under the map, `grid grid-cols-2 gap-3`, each `btn.secondary` 48 px: `Use my location` (`IconPin`), `Undo`, `Clear`, and `Move pin to centre` (when `PLOT_PIN_OUTSIDE_POLYGON`). Leaflet's own zoom control is replaced by two 48 px buttons `+` / `−` (`zoomControl: false`). Attribution control stays on, `text-sm`, with at least 48 px of padding clearance.
- Hint line `plot.draw_hint` above the map, `text-base`.

### 9.2 KVK list (Stage 2)

Three ledger rows (`card` without outer gap), each: KVK name (`text-lg font-bold`), district, `kvk.distance` (`tabular-nums`), optional `kvk.approximate` badge. Under it, `grid grid-cols-2 gap-3` with `btn.tile` **Call** (`IconPhone`, `tel_uri`) and **Directions** (`IconPin`, `geo_uri`). If `phone` is null: show `kvk.phone_missing`, hide Call. A radio pill row selects `kvk_selected_id`.

Soil protocol: numbered list `soil.protocol.1`…`6`, `text-base`, `list-decimal pl-6`, `gap-2`.

### 9.3 Inventory (Stage 3)

Each asset (pump, mainline, filter, spare phone) is a `card` with a Yes/No pill pair (`audit.has_*`). When Yes, fields appear beneath it (steppers, pill groups). `resources.inventory.sump_tank_l`, `existing_drip_ha`, `existing_sprinkler_ha` are steppers. Camera nameplate photo: a `btn.secondary` "Take photo" that stores to IndexedDB only; show the stored filename in `font-mono`, never upload.

### 9.4 Bucket test (Stage 4)

```tsx
<div className="bg-paper border-2 border-slate-900 rounded p-4 flex flex-col items-center gap-3">
  <div className="text-8xl font-bold tabular-nums leading-none" aria-live="off">{secondsLeft}</div>   {/* 15 → 0, no animation */}
  <button className={btn.primary}>{t("hyd.bucket_start")}</button>
</div>
```

- Container size: radio pills `10 / 15 / 20 / 30 / 40 / 60 / 100 / 200 L` (File 01 §6.4.1).
- Litres collected: the stepper (step 0.5 L), then `btn.secondary` `hyd.bucket_save`.
- Saved runs: a ruled table `border border-slate-900`, columns `Run`, `Litres in 15 s`. `font-mono tabular-nums`. 2 to 3 rows. Median and `q_lph` appear only in the ComputedCard after the server returns them.
- At 0: beep + `navigator.vibrate(300)`; the number turns `text-trip` and the label "Stop the flow now" shows (text, not colour alone).

---

## 10. Stage 5 three-up ledger

Gross, Subsidy, Net side by side (this is the human check `net_payable_accepted`):

```tsx
<div className="grid grid-cols-3 gap-3 max-[359px]:grid-cols-1">
  <div className="border border-slate-900 bg-paper p-3"><div className={kpiLabel}>{t("sub.gross")}</div><div className="text-2xl font-bold tabular-nums">{fmtInr(s.gross_inr)}</div></div>
  <div className="border-2 border-warn bg-warn-soft p-3"><div className={kpiLabel}>{t("sub.subsidy")}</div><div className="text-2xl font-bold tabular-nums text-warn">{fmtInr(s.pmksy_subsidy_inr)}</div></div>
  <div className="border-2 border-field bg-field-soft p-3"><div className={kpiLabel}>{t("sub.net")}</div><div className="text-2xl font-bold tabular-nums text-field">{fmtInr(s.net_payable_inr)}</div></div>
</div>
```

Below it a one-line rate: `Subsidy rate {subsidy_rate_pct} %` (value from server). The PM-KUSUM block is a separate `card` labelled `sub.kusum`, showing `component`, `eligible_hp_for_cfa` HP, `indicative_cfa_inr`, and the `note`.

---

## 11. Stage 6 signature components

### 11.1 Zone map and Delta BOM

- Zone list under the map: tappable rows, `min-h-[56px]`, `border border-line` ledger rows: `Z1 · V1 · 0.50 ha · 164 min · 06:00`, `tabular-nums`.
- Delta BOM table (`plan.delta_bom`), ledger style:

```
w-full border-2 border-slate-900 text-base tabular-nums
thead th: bg-slate-900 text-white text-left px-3 py-2 text-sm font-bold
tbody tr: border-t border-line
tbody td: px-3 py-2 align-top
SKU cell: font-mono text-sm font-bold
PMKSY-eligible lines: trailing text label "PMKSY" in a `badge info` (not just colour)
```

- "You keep these (do not buy)" (`plan.reused`) is a second table with `bg-field-soft` header text `text-field font-bold`. "Optional extras" (`plan.optional`) is a third with a `warn` header. Optional lines are never counted in the gross total, and the heading says so.
- On narrow screens the BOM table scrolls inside `overflow-x-auto` with the SKU column `sticky left-0 bg-paper`.

### 11.2 Handover cards (Mandi and Electrician)

They MUST look like physical A5 receipts: hard slate border, dashed tear-lines, bold monospace SKUs, white background, no colour needed to be read in print. Both always show Hindi and English (order follows `locale`).

```ts
export const printCard = "print-card bg-paper border-2 border-slate-900 rounded-none p-4 flex flex-col gap-3 text-ink";
export const tearLine = "border-t-2 border-dashed border-slate-900 my-1";
export const cardHeadRow = "flex items-baseline justify-between gap-3 border-b-2 border-slate-900 pb-2";
export const cardTitle = "text-xl font-bold tracking-wide";                         // KHET-OS मंडी कार्ड / MANDI CARD
export const skuCell = "font-mono text-sm font-bold";
export const cardKV = "grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-base";       // key / value ledger
```

**Mandi card layout** (matches File 01 §6.6.3 sample header):
1. Head row: title left, `issued_on` right (`tabular-nums`).
2. KV ledger: crop (hi + en), area ha + acres, zones `3 × 0.50 ha`.
3. `tearLine`
4. Delta BOM table: columns `SKU` (mono, bold), `Item`, `Qty`, `Unit`, `₹`. BIS-required lines show the text `BIS` and `bis_standard_ref` in mono. Footer row `Total` with `gross_inr`.
5. `tearLine`
6. "Reused items: do not sell" list, then "Documents for subsidy" checklist (`☐` is **not** used: draw boxes with `inline-block h-4 w-4 border-2 border-slate-900`), then `bis_note`.
7. Disclaimer (`disclaimer`, `text-sm`), dated.

**Electrician card layout:**
1. Head row title + `plan.confidence` text if reduced.
2. KV ledger: `starter_type`, `rated_current_a` A, `dry_run_threshold_a` A, `overcurrent_threshold_a` A. If `electrician_check_flag`: a bordered line "Starter unknown. Electrician must check."
3. `tearLine`
4. Numbered wiring steps (`wiring_steps[]`), each step `grid grid-cols-[32px_1fr] gap-3`, step number in a `h-8 w-8 border-2 border-slate-900 text-center font-bold tabular-nums` box.
5. Safety line in a `border-4 border-slate-900 p-3 font-bold text-lg` box: `safety_line` hi + en. It is the loudest element on the card.

Buttons under the cards (screen only): `Print` (`window.print()`), `Share on WhatsApp` (Web Share API, falls back to text per `CARD_PRINT_UNSUPPORTED`), each `btn.secondary`.

**Print CSS** (`app/globals.css`, below the Tailwind layers):

```css
@page { size: A5 portrait; margin: 8mm; }

@media print {
  html, body { background: #fff !important; }
  body * { visibility: hidden; }
  .print-area, .print-area * { visibility: visible; }
  .print-area { position: absolute; left: 0; top: 0; width: 100%; }
  header, nav, footer, .no-print { display: none !important; }

  .print-card { break-inside: avoid; page-break-after: always; border: 2px solid #000 !important; color: #000 !important; background: #fff !important; }
  .print-card:last-child { page-break-after: auto; }
  .print-card * { color: #000 !important; background: transparent !important; }
  .print-card .text-xs, .print-card .text-sm { font-size: 9pt !important; }
  .print-card table { border-collapse: collapse; }
  .print-card th, .print-card td { border: 1px solid #000; }

  body[data-print="mandi"] .card-electrician { display: none !important; }
  body[data-print="electrician"] .card-mandi { display: none !important; }
}
```

The Print button sets `document.body.dataset.print = "mandi" | "electrician" | "both"` before calling `window.print()` and clears it in `onafterprint`. Wrap both cards in `<div className="print-area">`, give them `card-mandi` / `card-electrician` classes plus `printCard`.

### 11.3 ESP32 Dry-Run Simulator Panel

A fixed instrument: dark slate, monospaced, like a bench controller. It is the **only** dark surface in the app, is not a theme, and never changes with system settings. Data and logic: File 02 §4.2 (`lib/sim/engine.ts`, `useSimulator`). The UI only renders `state`.

```ts
export const simPanel = "bg-slate-950 text-slate-100 font-mono border-2 border-slate-900 rounded p-4 flex flex-col gap-3";
export const simHead = "flex items-center justify-between gap-3 border-b border-slate-700 pb-2";
export const simTitle = "text-sm font-bold uppercase tracking-widest text-slate-300";
export const simDevice = "text-sm text-slate-400";                                           // KHET-ESP32-SIM-01
export const simReadout = "border border-slate-700 bg-slate-900 p-3 flex flex-col gap-1";
export const simLabel = "text-sm font-bold uppercase text-slate-300";
export const simValue = "text-5xl font-bold tabular-nums leading-none text-slate-100";
export const simUnit = "text-base font-bold text-slate-300";
export const simBtn = "inline-flex items-center justify-center min-h-[48px] min-w-[48px] px-4 border-2 border-slate-100 rounded bg-slate-950 text-slate-100 text-base font-bold active:bg-slate-800 focus-visible:outline focus-visible:outline-4 focus-visible:outline-offset-2 focus-visible:outline-white disabled:border-slate-600 disabled:text-slate-500";
export const simInject = "inline-flex items-center justify-center w-full min-h-[64px] px-4 border-4 border-white rounded bg-trip text-white text-xl font-bold active:bg-trip-press focus-visible:outline focus-visible:outline-4 focus-visible:outline-offset-2 focus-visible:outline-white disabled:bg-slate-800 disabled:text-slate-500 disabled:border-slate-600";
export const relayClosed = "inline-flex items-center gap-3 min-h-[40px] px-3 border-2 border-relay bg-slate-950 text-relay text-lg font-bold";
export const relayTripped = "inline-flex items-center gap-3 min-h-[40px] px-3 border-2 border-trip bg-trip text-white text-lg font-bold";
export const simLog = "bg-black border border-slate-700 p-3 h-40 overflow-y-auto text-sm leading-relaxed text-slate-300";
```

Structure, top to bottom:

```tsx
<section className={simPanel} aria-labelledby="sim-title">
  <div className={simHead}>
    <h2 id="sim-title" className={simTitle}>{t("sim.title")}</h2>
    <span className={simDevice}>KHET-ESP32-SIM-01</span>
  </div>

  {state.banner && (
    <div role="alert" className="border-4 border-white bg-trip text-white p-3 text-lg font-bold leading-snug">
      {t("sim.dry_run_banner")}            {/* bilingual string, always both languages */}
    </div>
  )}

  <div className="grid grid-cols-2 gap-3">
    <div className={simReadout}><span className={simLabel}>Current (A)</span>
      <span><span className={simValue}>{fmtAmp(last.current_a)}</span> <span className={simUnit}>A</span></span></div>
    <div className={simReadout}><span className={simLabel}>Flow (LPH)</span>
      <span><span className={simValue}>{fmtLph(last.flow_lph)}</span> <span className={simUnit}>LPH</span></span></div>
  </div>

  <div className="flex flex-wrap items-center gap-3">
    <span className={state.relay === "closed" ? relayClosed : relayTripped}>
      {state.relay === "closed" ? "RELAY CLOSED" : "RELAY TRIPPED"}
    </span>
    <span className="text-base font-bold">{last.zone_id} / {last.valve_id}</span>
    <span className="text-base font-bold">PUMP {state.pump_state.toUpperCase()}</span>
    <span className="text-sm text-slate-300">TRIP &lt; {profile.dry_run_threshold_a} A</span>
  </div>

  <div className="grid grid-cols-2 gap-3">
    <button className={simBtn}>{t("sim.start")}</button>
    <button className={simBtn}>{t("sim.stop")}</button>
    <button className={simBtn}>{t("sim.next_zone")}</button>
    <button className={simBtn}>{t("sim.speed")} 1× / 5×</button>
  </div>

  <button className={simInject}>{t("sim.inject_dry_run")}</button>     {/* "Inject Dry-Run Fault" */}
  <button className={simBtn} disabled={state.cooldown_left_s > 0}>
    {state.cooldown_left_s > 0 ? t("sim.cooldown").replace("{s}", String(state.cooldown_left_s)) : t("sim.reset")}
  </button>

  <pre className={simLog} aria-live="off">{state.log.join("\n")}</pre>
</section>
```

Rules:
- Readouts update **once per second** (1 Hz) from the reducer. No tweening, no animation, no sparklines.
- Relay status is always text (`RELAY CLOSED` / `RELAY TRIPPED`) **and** a colour. In the tripped state the badge fills solid red so it is visible in sunlight.
- `Inject Dry-Run Fault` is the single red `simInject` button: full width, 64 px tall, enabled only while `phase = "running"`. It is the only `danger`-coloured action in the app.
- Telemetry values come from the server-computed profile series. The panel performs no engineering arithmetic.
- The bilingual banner text is the i18n `sim.dry_run_banner` value and is announced by `role="alert"`.
- Show `Dry-run test: done` (text + `IconCheck`) when `dry_run_fault_test_passed` is true; this feeds G6 evidence.
- After the panel: a `warn` Notice "The simulator shows the logic. A licensed electrician must test the live cut-off (G6)." (`card.safety` plus `code`-style text from i18n).

### 11.4 Co-Pilot drawer

Opened by `Help` (`help.open`) in the TopBar. A full-screen sheet on phones (`fixed inset-0 z-30 bg-canvas`, opaque, no blur, no overlay transparency) with a top bar `Close` button (48 px). Before Stage 6 compiles: shows only `copilot.read_only`. Messages: ledger rows `border border-line bg-paper p-3`, farmer question `font-semibold`, answer `font-normal`, with a source line `font-mono text-sm`: `source: llm` / `source: fallback` and `summary_hash` truncated to 16 chars. Input = `input` recipe + `btn.primary` Ask. Offline: `copilot.faq_offline` notice; FAQ answers come from `copilot_faq` with placeholder substitution only.

---

## 12. Motion, focus, accessibility

- Allowed motion: `transition-colors duration-100` on buttons and rows. Nothing else. The bucket countdown changes digits; it does not animate.
- `@media (prefers-reduced-motion: reduce) { * { transition: none !important; } }` in `globals.css`.
- Focus: every interactive element uses `focus` (4 px slate outline, 2 px offset). On slate-950 use white outline (`simBtn`).
- Touch: every button, checkbox row, radio pill, map control, stepper, link and select is `min-h-[48px] min-w-[48px]` with at least 12 px (`gap-3`) between neighbours (rail exception in §7.1). `Playwright` audit T-NFR1 checks `getBoundingClientRect()` ≥ 48 for `button, a, input, select, label`.
- Text scales to 200% with no horizontal scroll: no fixed widths on text containers, `min-w-0` on flex children, tables scroll inside `overflow-x-auto`.
- Contrast ≥ 4.5:1 for all text, ≥ 7:1 for primary actions.
- Colour is never the sole signal: statuses carry a word (`Verified`, `Locked`, `Needs a fix`, `Please re-confirm`, `RELAY TRIPPED`) and an icon/shape.
- Forms: every control has a visible `<label>`; groups use `role="radiogroup"` / `<fieldset>`; errors use `aria-describedby`.

---

## 13. Copy rules (plain utility language)

1. Every string is an i18n key; no literal English in JSX except the fixed instrument labels in §11.3 (`Current (A)`, `Flow (LPH)`, `RELAY CLOSED`, `RELAY TRIPPED`, `PUMP ON/OFF`), which stay English on purpose, like a hardware label.
2. Buttons are verbs: `Calculate`, `Save run`, `Confirm and continue`, `Print`, `Share on WhatsApp`, `Inject Dry-Run Fault`, `Reset`. No "Get started", no "Learn more", no "Let's go".
3. Labels state the thing and its unit: "Pump power (HP)", "Distance from source to field (m)".
4. Errors say what to do: "Draw the full field." "Do at least 2 runs." They never blame the user and never say "Oops".
5. Never use: revolutionize, AI-powered, insights, seamless, smart (as marketing), unlock, empower, journey, magic, effortless, !, emoji.
6. The Co-Pilot is labelled `Field Co-Pilot` (`copilot.title`), never "AI assistant". Its answers are labelled by source.
7. Money is always `₹` plus Indian grouping (`₹1,26,800`). Prices and subsidy carry `common.indicative` once per screen.
8. Hindi strings come only from the i18n files. Never machine-write Hindi in components.

---

## 14. Implementation checklist for Copilot

Files to create (frontend only):

```
frontend/tailwind.config.ts            # §2
frontend/src/app/globals.css           # @tailwind layers + print CSS (§11.2) + reduced-motion (§12)
frontend/src/lib/ui.ts                 # all class recipes from §6, §7, §8, §11
frontend/src/lib/format.ts             # §3.1
frontend/src/components/icons.tsx      # §4 (five icons only)
frontend/src/components/{TopBar,PresetBar,LangToggle,PresetBanner,ProgressRail,InputCard,ComputedCard,GateCard,GateCheckRow,Notice,StatusBadge,Stepper,PillGroup,KpiBlock}.tsx
frontend/src/components/{MapPlot,ZoneMap,BucketTest,KvkList,BomTable,HandoverCards,SimulatorPanel,CopilotDrawer}.tsx
```

`globals.css` starts with:

```css
@tailwind base;
@tailwind components;
@tailwind utilities;

html { -webkit-text-size-adjust: 100%; }
@media (prefers-reduced-motion: reduce) { * { transition: none !important; animation: none !important; } }
```

**CI grep (add to `frontend/scripts/check-ui.mjs`, run in `npm run lint`)**: fail the build if any `.tsx`/`.css` under `src/` matches:

```
bg-gradient|from-\[|to-\[|from-(purple|indigo|violet|fuchsia|pink)|dark:|prefers-color-scheme|backdrop-blur|bg-opacity|shadow-(md|lg|xl|2xl)|rounded-(lg|xl|2xl|3xl)|text-xs|animate-|framer-motion|lucide|react-icons|fontawesome|next/font|<input[^>]*type="range"
```

(Exceptions: `text-xs` inside the print block of `globals.css`; `dark:` never.) Also fail if `src/components/icons.tsx` exports more than five icons, or if any class `min-h-` smaller than `[48px]` appears on a `<button>`, `<a>` or `<label>` outside `badge`.

**Acceptance (UI definition of done):**

1. Every stage screen shows exactly ProgressRail → InputCard → ComputedCard → GateCard.
2. Top bar is sticky, with Nashik / Karnal / Jalna pills, Stage 1 to 6 jumpers and the language toggle, all ≥ 48 px.
3. Primary button colour is `#155E3A`, canvas `#F6F5F0`, cards white with 1 px `#D6D3CD` borders and ≤ 4 px corners.
4. All LPH, ₹, A and ha figures render in `tabular-nums` with Indian grouping and Latin digits.
5. Stage 6 shows two print-clean A5 cards and the simulator panel; a dry-run inject trips the relay, shows the bilingual red banner, and `Reset` waits out the 10 s cooldown.
6. No banned class, library, gradient, blur, shadow, dark variant or icon font exists in the repo (CI grep green).
7. Initial JS stays under the budget in File 02 §5.2 (as amended by audit P0-12). This file adds no dependencies.

End of docs/UI.md
