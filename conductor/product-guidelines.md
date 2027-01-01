# Product Guidelines: Khet-OS

## Design System: "Daylight Field-Manual & Hardware Ledger"
Visual rules in `docs/UI.md` take absolute precedence over generic habits. Think **paper, ink, relay**:
- **Paper:** Warm off-white canvas (`#F6F5F0`), white ruled cards (`#FFFFFF`), 1px slate borders (`#D6D3CD`), sharp `4px` corners (`rounded`).
- **Ink:** Near-black body text (`#1C1917`), muted secondary text (`#57534E`), tabular numbers for KPIs and ledger rows.
- **Relay:** Field green (`#155E3A`) for primary/verified actions, Trip red (`#DC2626`) for faults/rejected gates, Warn amber (`#B45309`) for warnings/subsidies/invalidated states.

## Strict UI & Accessibility Rules
- **Single Daylight Theme:** No dark mode (`dark:`), no glassmorphism (`backdrop-blur-*`), no drop-shadow stacks (`shadow-md/lg/xl/2xl`), no gradients (`bg-gradient-*`), no purple/indigo/pink accents.
- **Touch & Readability:** Minimum `48px × 48px` tap targets (`min-h-tap`, `min-w-tap`). Minimum `14px` (`text-sm`) on screen (`text-xs` allowed only inside `@media print`).
- **No Sliders or Hover Tooltips:** Use steppers and pill groups (`Stepper`, `PillGroup`). Use inline banners that stay until resolved rather than auto-dismissing toasts or form modals.
- **No Color-Only Status:** Every status indicator must pair color with a clear text label and icon/shape.
- **Zero Heavy Media/Libs:** System fonts only (including Devanagari fallbacks), inline SVG icons only (no `lucide-react` / `react-icons`), no Framer Motion or `animate-*`, no WebGL or canvas chart libraries.
- **ESRI Attribution:** Map tiles must always display attribution.

## Voice, Tone & Copy
- **Plain Utility Copy:** Write like a field manual and hardware ledger—direct, factual, and scannable.
- **No Marketing Fluff:** Avoid words like "Revolutionizing", "AI-powered", "seamless", "unlock", "supercharge", "empower", "smart" (as a marketing adjective), and exclamation marks.
- **Bilingual Integrity (EN/HI):** Hindi text must come strictly from `public/data/i18n.hi.json`. Never machine-write inline Hindi strings in code. Every `KhetError` provides both `message_en` and `message_hi`.

## Data & Honesty Conventions
- **Binding Identifiers:** `snake_case` JSON/Pydantic fields and enum values with explicit unit suffixes (`_ha`, `_m`, `_mm`, `_lph`, `_inr`, `_hp`, `_a`, `_v`, `_km`, `_pct`).
- **Rounding & Display:** Coordinates stored to 6 decimals, hydraulics to 4. UI displays ha/acres to 2 decimals, LPH as integer, metres to 1 decimal, INR as integer with Indian digit grouping (`1,12,500`).
- **Offline Preview Labeling:** Any client-side `@turf/area` calculation must be explicitly labeled `preview` until overridden by the Python backend.
- **No Invented Data:** Never invent phone numbers, institutions, or placeholder values.
