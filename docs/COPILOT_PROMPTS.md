# docs/COPILOT_PROMPTS.md: Khet-OS v1 Execution Playbook

| Field | Value |
|---|---|
| Product | Khet-OS v1, retrofit-first irrigation planning OS for Indian smallholders (RBVP science exhibition build) |
| Document | Copilot Agent execution playbook: 7 sequential passes |
| Version / Date | 1.0.0 / 2026-12-04 |
| Inputs | `docs/01_PRD_AND_DOMAIN_SPEC.md`, `docs/02_SYSTEM_ARCHITECTURE.md`, `docs/03_BACKEND_CONTRACT.md`, `docs/04_AUDIT_AND_PATCHES.md` (the red-team audit file, renamed), `docs/UI.md` |
| Precedence | This playbook > `04` (P0/P1/P2 patches) > `03` > `02` > `01`. For anything visual, `docs/UI.md` wins. |

## How to run this playbook

1. Commit the five source documents to `docs/` under the names above. Commit this file as `docs/COPILOT_PROMPTS.md`.
2. Open one Copilot Agent session per pass. Paste only the ```text block of that pass.
3. Run the pass's **Verify** command from the repo root. Do not start the next pass until it is green.
4. If Verify fails, paste the full failing output into the same session and ask for a fix. Never loosen a test, a tolerance or a golden value.
5. Commit after each green pass: `pass-N: <title>`.

**Intentional deviations from the brief (read once):**

- `engine/zones.py` (equal-area splitter) is built in **Pass 2**, not Pass 3, because the Stage 2 sampling guide (`engine/kvk.py`) uses the same splitter. Pass 3 adds its goldens.
- Static data files total 5 (`crops`, `kvk_directory`, `catalog_and_rules`, `i18n.en`, `i18n.hi`), per P0-9.
- The initial-JS gate is 120 KB gzip as a **target (warning)** and 170 KB as the **hard fail**, per audit P0-12 and B14. A bare Next 15 App Router shell is already about 100 to 105 KB.
- Two small `vitest` files (T-A2 turf-vs-Python, T-SIM1 reducer-vs-oracle) are kept in Pass 7. Everything else on the frontend is verified by build, `check-ui.mjs` and `check-budget.mjs`.

---

## Section 0: `.github/copilot-instructions.md` (copy-paste)

```markdown
# Khet-OS v1: repository rules for Copilot
1. Precedence: docs/COPILOT_PROMPTS.md > docs/04_AUDIT_AND_PATCHES.md > docs/03 > docs/02 > docs/01. For visuals, docs/UI.md ("Daylight Field-Manual & Hardware Ledger") wins. Never edit docs/.
2. Field names, enum values, endpoint paths, error codes and i18n keys are binding. Never rename one.
3. Zero-LLM-Math: every number a farmer can act on comes from deterministic Python in backend/app/engine/*. Browser math is limited to Indian digit formatting and labelled `preview` turf area. The Co-Pilot only explains a verified JSON summary.
4. Zero cloud billing: no Google Maps/Places, no Mapbox, no paid API. Use geo: and tel: URIs. ESRI attribution always visible.
5. Low-end Android: no WebGL, no Framer Motion, system fonts only, targets >= 48 px, every API JSON < 15 KB gzip, static data < 25 KB gzip.
6. v1 cuts: MemoryStore on the backend, localStorage on the frontend. No Supabase, asyncpg, SQL, RLS, sync queue, stale-write headers, gen_types codegen or data sharding.
7. Explicit FastAPI route functions only (no dynamic route registration, no registry dataclasses). No lazy imports to dodge cycles. CORSMiddleware is added LAST (outermost); GateLockMiddleware handles POST only.
8. The server is the only writer of session state. Gate state changes only via gates/cascade.py and gates/submit.py. The client never computes input_hash; it echoes the server value.
9. Static data lives only in public/data (5 files) and public/presets (3 files). DataBundle is never mutated at runtime. Never invent phone numbers or institutions.
10. Frontend: Next 15 App Router, Tailwind 3.4, raw Leaflet in a "use client" component loaded with next/dynamic({ ssr: false }), map.remove() cleanup, L.divIcon pins. Obey the UI.md ban list and recipes exactly.
11. Errors: raise KhetError with message_en and message_hi. Domain blocks return HTTP 200 with the gate set to rejected; malformed input is a Pydantic 422.
12. Hindi text comes only from the i18n files. Never machine-write Hindi in code.
13. Output complete files: no TODO, no ellipsis, no placeholder values, no commented-out code.
14. Never loosen a golden tolerance or edit a golden fixture to make a test pass.
15. Before finishing a task run the Verify command given in the prompt and report its output.
```

---

## Pass 1: Repo scaffold, static data, loader, data check

**Files to create:** `.gitignore`, `README.md`, `.github/copilot-instructions.md`, `render.yaml`, `backend/{pyproject.toml,requirements.txt,Dockerfile,.env.example}`, `backend/app/{__init__,config,clock}.py`, `backend/app/data/{__init__,loader}.py`, `backend/tests/{conftest,test_data_files}.py`, `scripts/check_data.py`, `public/data/{crops.json,kvk_directory.json,catalog_and_rules.json,i18n.en.json,i18n.hi.json}`, `public/presets/{nashik_onion_1_5ha,karnal_wheat_3_2ha,jalna_tomato_0_8ha}.json`.

```text
You are building Khet-OS v1 (7-day buildathon, Spec-Driven Development). Read docs/01_PRD_AND_DOMAIN_SPEC.md, docs/02_SYSTEM_ARCHITECTURE.md, docs/03_BACKEND_CONTRACT.md, docs/04_AUDIT_AND_PATCHES.md, docs/UI.md and docs/COPILOT_PROMPTS.md completely. Do not edit anything under docs/. Precedence: this prompt > 04 > 03 > 02 > 01.

TASK: scaffold the repo, the five static data files, the three presets, the data loader and the data checker. No routes, no engines yet. Create exactly the files listed below.

1. ROOT FILES
- .gitignore: node_modules, .next, __pycache__, .pytest_cache, .venv, .env, .env.local, frontend/public/data, frontend/public/presets, frontend/public/sw.js, frontend/public/sw.js.map, frontend/public/swe-worker-*.js, frontend/public/workbox-*.js.
- README.md (max 40 lines): what Khet-OS is, how to run backend (cd backend; pip install -r requirements.txt; uvicorn app.main:app --reload), how to run frontend (cd frontend; npm install; npm run dev), how to run tests, and the doc precedence order.
- .github/copilot-instructions.md: copy the content of the fenced markdown block in "Section 0" of docs/COPILOT_PROMPTS.md exactly.
- render.yaml: one docker web service "khet-os-api", dockerfilePath ./backend/Dockerfile, dockerContext ., healthCheckPath /v1/health, plan free, envVars ALLOWED_ORIGIN, LLM_BASE_URL, LLM_API_KEY, LLM_MODEL (all sync: false).
- backend/Dockerfile: FROM python:3.11-slim; WORKDIR /srv; COPY backend/requirements.txt .; pip install --no-cache-dir -r requirements.txt; COPY backend/app ./app; COPY public ./public; ENV KHET_DATA_DIR=/srv/public/data KHET_PRESET_DIR=/srv/public/presets; CMD ["sh","-c","uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"].
- backend/.env.example: ALLOWED_ORIGIN=http://localhost:3000, LLM_BASE_URL=, LLM_API_KEY=, LLM_MODEL=, KHET_TODAY= (comment lines explain each).

2. backend/pyproject.toml and requirements.txt
- requirements.txt pins exactly: fastapi==0.115.6, uvicorn[standard]==0.34.0, pydantic==2.10.4, pyproj==3.7.0, shapely==2.0.6, httpx==0.28.1, pytest==8.3.4, pytest-asyncio==0.25.0, respx==0.22.0.
- pyproject.toml: [project] name khet-os-backend, requires-python ">=3.11"; [tool.pytest.ini_options] with pythonpath = ["."], asyncio_mode = "auto", testpaths = ["tests"], filterwarnings = ["ignore::DeprecationWarning"].

3. backend/app/config.py
- frozen dataclass Settings(khet_data_dir: Path, khet_preset_dir: Path, allowed_origins: list[str], llm_base_url: str, llm_api_key: str, llm_model: str, khet_today: str | None) and load_settings() reading env KHET_DATA_DIR, KHET_PRESET_DIR, ALLOWED_ORIGIN (comma separated, default "http://localhost:3000,http://127.0.0.1:3000"), LLM_BASE_URL, LLM_API_KEY, LLM_MODEL, KHET_TODAY. Default data dirs are derived from Path(__file__).resolve().parents[2] / "public" / "data" and "presets" (so pytest works from any cwd).

4. backend/app/clock.py
- class Clock(today_override: str | None = None). now() returns an aware UTC datetime (if today_override is set it returns that date at 09:30:00 UTC). now_iso() returns "YYYY-MM-DDTHH:MM:SSZ" (no fractional seconds). today_ist() returns a datetime.date in Asia/Kolkata (the override date when set, else the current IST date). Use zoneinfo.

5. backend/app/data/loader.py
- @dataclass(frozen=True) DataBundle with PLAIN dict/list members (do NOT use MappingProxyType). Fields: crops (dict crop_id -> row), et0_climatology, district_soil_baseline, soil_rating_thresholds, kvk (dict state -> list), neighbours, state_centroids (list), bigha_conversion, hc (hydraulic_constants as loaded), pipe_inner_mm (dict[int, float], keys converted from the string keys of hc["pipe_inner_mm"] to int), reuse_rules, required_bom_rules, catalog (dict sku_id -> row built from catalog_prices[]), pmksy_rates, pmksy_normative_costs (dict method -> row), kusum_rules, i18n (dict {"en": {...}, "hi": {...}} where each value is the whole loaded locale file), data_version (str).
- data_version = "sha256:" + hex digest over the raw bytes of the five files in the fixed order crops, kvk_directory, catalog_and_rules, i18n.en, i18n.hi.
- load_bundle(data_dir: Path | None = None) -> DataBundle and get_bundle() cached with functools.lru_cache(maxsize=1).
- Also export snapshot_hash(bundle) -> str: sha256 of json.dumps of every dict member with sort_keys=True. It exists so tests can prove the bundle is never mutated at runtime.
- Engines must never mutate the bundle. Any engine that needs to add an entry copies first (copy.deepcopy or {**d}).

6. STATIC DATA FILES in public/data/ (5 files, valid UTF-8 JSON, every file has meta.as_of "2026-12-02" and meta.source_note)
- crops.json, kvk_directory.json, catalog_and_rules.json: copy verbatim from docs/03_BACKEND_CONTRACT.md sections 2.1, 2.2 and 2.3 respectively. No value changes.
- i18n.en.json and i18n.hi.json (split of 03 section 2.4, per audit P0-9). Structure of each file:
  { "meta": {"version":"1.0.0","as_of":"2026-12-02","source_note":"UI strings, bilingual plan text and Co-Pilot FAQ. Hindi is human-written."},
    "strings": { flat dotted keys -> string },
    "plan_text": { flat dotted keys -> string },
    "copilot_faq": [ the list for that locale ] }
  * "strings" of the en file = the whole "en" object of 03 section 2.4 PLUS every row of the table EXTRA_STRINGS below. "strings" of the hi file = the whole "hi" object PLUS the Hindi column of the same table.
  * "copilot_faq" = the en list / hi list from 03 section 2.4 (unchanged).
  * "plan_text" = every row of the table PLAN_TEXT below (en column in the en file, hi column in the hi file).
  * Both files must have identical key sets in strings and plan_text.

EXTRA_STRINGS (key | en | hi). Insert every row; one JSON entry per row:
preset.pill.a | Nashik 1.5ha | नाशिक 1.5 हे.
preset.pill.b | Karnal 3.2ha | करनाल 3.2 हे.
preset.pill.c | Jalna 0.8ha | जालना 0.8 हे.
common.calculate | Calculate | गणना करें
common.working | Working… | हो रहा है…
common.close | Close | बंद करें
common.yes | Yes | हाँ
common.no | No | नहीं
common.read_aloud | Read aloud | पढ़कर सुनाएँ
common.computed | Computed | गणना का नतीजा
common.enter_details | Enter the details above and press Calculate. | ऊपर जानकारी भरें और गणना करें दबाएँ।
common.next_stage | Next stage | अगला चरण
common.stale | stale | पुराना
common.new_plan | Start a new plan | नई योजना शुरू करें
common.start | Start planning | योजना शुरू करें
common.continue_plan | Continue my plan | मेरी योजना जारी रखें
common.open_stage6 | Open at Stage 6 | चरण 6 पर खोलें
common.server_waking | Waking the server. This can take up to a minute. | सर्वर चालू हो रहा है। इसमें एक मिनट तक लग सकता है।
common.optional | Optional | वैकल्पिक
common.min | min | मिनट
common.electrician | Electrician | इलेक्ट्रीशियन
common.total | Total | कुल
common.item | Item | सामान
common.qty | Qty | मात्रा
common.unit | Unit | इकाई
common.pmksy | PMKSY | PMKSY
common.bis | BIS | BIS
common.confidence_reduced | Reduced confidence: confirmed remotely | कम भरोसा: दूर से पुष्टि
common.state_checked | Check the state below. | नीचे राज्य जाँचें।
crop.onion | Onion | प्याज
crop.wheat | Wheat | गेहूँ
crop.tomato | Tomato | टमाटर
crop.chilli | Chilli | मिर्च
crop.maize | Maize | मक्का
water.borewell | Borewell | बोरवेल
water.open_well | Open well | खुला कुआँ
water.canal | Canal | नहर
water.farm_pond | Farm pond | तालाब
water.river_stream | River or stream | नदी या धारा
power.three_phase | 3-phase grid | 3-फेज़ बिजली
power.single_phase | 1-phase grid | 1-फेज़ बिजली
power.diesel | Diesel | डीज़ल
power.solar_standalone | Solar | सोलर
pump.electric_3phase | Electric 3-phase | बिजली 3-फेज़
pump.electric_1phase | Electric 1-phase | बिजली 1-फेज़
pump.diesel | Diesel | डीज़ल
pump.solar | Solar | सोलर
starter.dol | DOL | DOL
starter.star_delta | Star-delta | स्टार-डेल्टा
starter.vfd | VFD | VFD
starter.none | None | कोई नहीं
starter.unknown | Not sure | पता नहीं
material.pvc | PVC | PVC
material.hdpe | HDPE | HDPE
material.gi | GI | GI
material.unknown | Not sure | पता नहीं
method.drip | Drip | ड्रिप
method.sprinkler | Sprinkler | स्प्रिंकलर
comfort.low | Low | कम
comfort.medium | Medium | मध्यम
comfort.high | High | ज़्यादा
network.none | None | नहीं
network.2g | 2G | 2G
network.3g | 3G | 3G
network.4g | 4G | 4G
deficit.reduce_area | Irrigate a smaller area | छोटे क्षेत्र में सिंचाई करें
deficit.add_storage | Add a storage tank | भंडारण टैंक जोड़ें
deficit.add_second_source | Add a second water source | दूसरा जल स्रोत जोड़ें
deficit.accept_deficit_irrigation | Accept deficit irrigation | कम सिंचाई स्वीकार करें
reuse.reuse_as_is | Keep as is | जैसा है रखें
reuse.reuse_with_adapter | Keep with adapter | अडैप्टर के साथ रखें
reuse.replace | Replace | बदलें
reuse.absent | Buy | खरीदें
band.constrained | Tight budget | कम बजट
band.standard | Standard budget | सामान्य बजट
band.comfortable | Comfortable budget | अच्छा बजट
class.low | Low | कम
class.medium | Medium | मध्यम
class.high | High | ज़्यादा
class.acidic | Acidic | अम्लीय
class.acceptable | Acceptable | ठीक
class.alkaline | Alkaline | क्षारीय
class.normal | Normal | सामान्य
class.marginal | Marginal | सीमा पर
class.ok | OK | ठीक
class.excessive | Excessive | बहुत ज़्यादा
suff.sufficient | Enough water | पानी पर्याप्त
suff.deficit | Water deficit | पानी की कमी
field.state | State | राज्य
field.pump_hp | Pump power (HP) | पंप की शक्ति (HP)
field.pump_type | Pump type | पंप का प्रकार
field.starter | Starter type | स्टार्टर का प्रकार
field.pump_age | Pump age (years) | पंप की उम्र (साल)
field.pipe_dia | Pipe size (mm) | पाइप का आकार (मिमी)
field.pipe_len | Pipe length (m) | पाइप की लंबाई (मी)
field.pipe_material | Pipe material | पाइप की सामग्री
field.sump | Sump tank (litres) | सम्प टैंक (लीटर)
field.existing_drip | Existing drip area (ha) | मौजूदा ड्रिप क्षेत्र (हे.)
field.existing_sprinkler | Existing sprinkler area (ha) | मौजूदा स्प्रिंकलर क्षेत्र (हे.)
field.android_version | Android version | एंड्रॉइड संस्करण
field.ram | Phone RAM (GB) | फ़ोन RAM (GB)
field.network | Mobile network | मोबाइल नेटवर्क
field.water_source | Water source | जल स्रोत
field.planned_pump_hp | Planned pump power (HP) | प्रस्तावित पंप शक्ति (HP)
field.planned_pump_type | Planned pump type | प्रस्तावित पंप प्रकार
field.distance | Distance from source to field (m) | स्रोत से खेत की दूरी (मी)
field.power_source | Power source | बिजली का स्रोत
field.power_hours | Power hours per day | रोज़ बिजली के घंटे
field.power_start | First supply hour | बिजली आने का पहला समय
field.container | Container size (litres) | बर्तन का आकार (लीटर)
field.litres | Litres collected in 15 seconds | 15 सेकंड में भरे लीटर
field.method | Irrigation method | सिंचाई की विधि
field.deficit | How to handle the water deficit | पानी की कमी से कैसे निपटें
field.landholding | Total landholding (ha) | कुल ज़मीन (हे.)
field.dealer_quote | Dealer quote (INR) | डीलर कोटेशन (रुपये)
field.pursue | I want to apply for subsidy | मैं सब्सिडी के लिए आवेदन करना चाहता हूँ
field.doc.land_record | Land record (7/12 or Jamabandi) | ज़मीन का रिकॉर्ड (7/12 या जमाबंदी)
field.doc.id_proof | ID proof | पहचान पत्र
field.doc.bank_passbook | Bank passbook | बैंक पासबुक
field.doc.dealer_quote | Dealer quote | डीलर कोटेशन
field.bis_verified | I saw the BIS mark on dealer samples | मैंने डीलर के नमूनों पर BIS मार्क देखा
field.n | Nitrogen N (kg/ha) | नाइट्रोजन N (किग्रा/हे.)
field.p | Phosphorus P (kg/ha) | फॉस्फोरस P (किग्रा/हे.)
field.k | Potassium K (kg/ha) | पोटाश K (किग्रा/हे.)
field.ph | pH | pH
field.ec | EC (dS/m) | EC (dS/m)
field.oc | Organic carbon (%) | जैविक कार्बन (%)
field.shc_date | Soil Health Card date | मृदा स्वास्थ्य कार्ड की तारीख
field.sample_status | Soil sample status | मिट्टी नमूने की स्थिति
field.verification | How are you confirming? | आप कैसे पुष्टि कर रहे हैं?
field.bigha_override | Hectares per bigha (optional) | हेक्टेयर प्रति बीघा (वैकल्पिक)
sample.not_collected | Not collected yet | अभी नहीं लिया
sample.collected | Collected | ले लिया
sample.submitted_to_kvk | Given to KVK | KVK को दे दिया
soil.sampling | Soil sampling plan | मिट्टी नमूना योजना
soil.composites | Composite samples | मिश्रित नमूने
soil.points_each | Points per composite | हर नमूने में बिंदु
kvk.select | Choose this KVK | यह KVK चुनें
kvk.selected | Selected KVK | चुना गया KVK
hyd.run | Run | रन
hyd.litres | Litres in 15 s | 15 सेकंड में लीटर
hyd.stop_flow | Stop the flow now | बहाव अभी बंद करें
hyd.runs_saved | Saved runs | सहेजे गए रन
hyd.container_hint | Choose the container size first. | पहले बर्तन का आकार चुनें।
hyd.use_planned_pump | You have no pump. Enter the planned pump. | आपके पास पंप नहीं है। प्रस्तावित पंप भरें।
sub.rate | Subsidy rate {rate} % | सब्सिडी दर {rate} %
sub.not_subsidised | Not subsidised: ₹{amount} | सब्सिडी के बिना: ₹{amount}
sub.phase | Install only these zones now | अभी केवल ये ज़ोन लगाएँ
sub.upsize | Use a larger main pipe | बड़ा मुख्य पाइप लगाएँ
sub.component | Component | घटक
sub.eligible_hp | Eligible pump power (HP) | पात्र पंप शक्ति (HP)
sub.cfa | Indicative central assistance | अनुमानित केंद्रीय सहायता
sub.keep_pump | You keep your pump; only the solar array and controller are new. | आपका पंप रहेगा; केवल सोलर पैनल और कंट्रोलर नए होंगे।
plan.cards | Handover cards | हैंडओवर कार्ड
plan.compile | Compile plan | योजना तैयार करें
plan.delta_lines | Lines to buy | खरीदने की लाइनें
plan.not_counted | Not counted in the total | कुल में शामिल नहीं
plan.start | Start | शुरू
plan.owner.farmer | Farmer | किसान
plan.owner.mandi_and_farmer | Mandi and farmer | मंडी और किसान
plan.owner.electrician | Electrician | इलेक्ट्रीशियन
plan.owner.farmer_and_electrician | Farmer and electrician | किसान और इलेक्ट्रीशियन
plan.verify_mode | How is this being signed off? | यह कैसे प्रमाणित हो रहा है?
plan.back_to_stage5 | Back to Stage 5 to change the plan | योजना बदलने के लिए चरण 5 पर जाएँ
card.date | Date | तारीख
card.crop | Crop | फसल
card.area | Area | क्षेत्र
card.zones | Zones | ज़ोन
card.buy | Buy (delta) | खरीदें (डेल्टा)
card.keep | Already owned (do not sell) | पहले से मौजूद (न बेचें)
card.docs | Documents for subsidy | सब्सिडी के दस्तावेज़
card.wiring | Wiring steps | वायरिंग के चरण
card.starter | Starter | स्टार्टर
card.rated | Rated current | रेटेड करंट
card.threshold | Dry-run cut-off | ड्राई-रन कट-ऑफ
card.overcurrent | Over-current | ओवर-करंट
card.starter_unknown | Starter unknown. Electrician must check. | स्टार्टर अज्ञात है। इलेक्ट्रीशियन जाँचे।
sim.test_done | Dry-run test: done | ड्राई-रन टेस्ट: पूरा
sim.logic_note | The simulator shows the logic. A licensed electrician must test the live cut-off (G6). | सिमुलेटर केवल तर्क दिखाता है। असली कट-ऑफ की जाँच लाइसेंसधारी इलेक्ट्रीशियन करे (G6)।
sim.unavailable | The simulator needs one online visit to load its profile. | सिमुलेटर की प्रोफ़ाइल लोड करने के लिए एक बार ऑनलाइन आना होगा।
copilot.source | source | स्रोत
copilot.empty | Ask a question about your plan. | अपनी योजना के बारे में सवाल पूछें।
check.electrician_tag | Electrician | इलेक्ट्रीशियन

PLAN_TEXT (key | en | hi). Insert every row into "plan_text":
schedule.1.title | Review the plan and visit the mandi | योजना देखें और मंडी जाएँ
schedule.1.task.1 | Read the plan and the zone map. | योजना और ज़ोन का नक्शा पढ़ें।
schedule.1.task.2 | Show the Mandi card to the dealer and ask for a quote. | डीलर को मंडी कार्ड दिखाएँ और कोटेशन माँगें।
schedule.1.task.3 | Confirm the quote lists only the items on the card. | पक्का करें कि कोटेशन में केवल कार्ड की चीज़ें हैं।
schedule.2.title | Receive the goods and check them | सामान लें और जाँचें
schedule.2.task.1 | Count every item against the Mandi card. | हर चीज़ को मंडी कार्ड से मिलाकर गिनें।
schedule.2.task.2 | Check the ISI/BIS mark on pipes and emitters. | पाइप और एमिटर पर ISI/BIS मार्क देखें।
schedule.2.task.3 | Do not accept items you already own. | जो चीज़ें आपके पास हैं वे न लें।
schedule.3.title | Flush the mainline and lay the pipes | मेनलाइन धोएँ और पाइप बिछाएँ
schedule.3.task.1 | Flush the mainline with the pump running before fitting the filter. | फ़िल्टर लगाने से पहले पंप चलाकर मेनलाइन धोएँ।
schedule.3.task.2 | Fit the filter and lay the submains. | फ़िल्टर लगाएँ और सबमेन बिछाएँ।
schedule.3.task.3 | Lay the lateral lines zone by zone. | ज़ोन-दर-ज़ोन लेटरल लाइनें बिछाएँ।
schedule.4.title | Electrician installs the controller | इलेक्ट्रीशियन कंट्रोलर लगाए
schedule.4.task.1 | Isolate and lock out the supply. | बिजली बंद करके लॉक करें।
schedule.4.task.2 | Install the controller node, current sensor, relay and valves. | कंट्रोलर नोड, करंट सेंसर, रिले और वाल्व लगाएँ।
schedule.4.task.3 | Verify earthing. | अर्थिंग जाँचें।
schedule.5.title | Leak test and cut-off test | लीक टेस्ट और कट-ऑफ टेस्ट
schedule.5.task.1 | Run the pump and check every joint for leaks. | पंप चलाकर हर जोड़ में रिसाव देखें।
schedule.5.task.2 | Run the simulator and try the dry-run cut-off. | सिमुलेटर चलाएँ और ड्राई-रन कट-ऑफ आज़माएँ।
schedule.5.task.3 | The electrician tests the real cut-off in a safe, supervised test. | इलेक्ट्रीशियन सुरक्षित निगरानी में असली कट-ऑफ का परीक्षण करे।
schedule.6.title | First irrigation | पहली सिंचाई
schedule.6.task.1 | Irrigate zone by zone for the minutes shown in the plan. | योजना में दिए मिनट के अनुसार ज़ोन-दर-ज़ोन सिंचाई करें।
schedule.6.task.2 | Note any zone that stays dry. | जो ज़ोन सूखा रहे उसे नोट करें।
schedule.7.title | Review and sign off | समीक्षा करें और हस्ताक्षर करें
schedule.7.task.1 | Fix leaks and blocked emitters. | रिसाव और बंद एमिटर ठीक करें।
schedule.7.task.2 | Check the controller log or your notes. | कंट्रोलर का लॉग या अपने नोट देखें।
schedule.7.task.3 | Sign off the last gate. | आखिरी गेट पर हस्ताक्षर करें।
wiring.1 | Isolate the supply and lock out the panel. | बिजली बंद करें और पैनल को लॉक करें।
wiring.2 | Clamp the current sensor on one phase after the starter. | स्टार्टर के बाद एक फेज़ पर करंट सेंसर लगाएँ।
wiring.3 | Wire the relay in series with the contactor coil control circuit. | रिले को कॉन्टैक्टर कॉइल के कंट्रोल सर्किट में श्रेणी में जोड़ें।
wiring.4 | Mount the controller enclosure above flood level. | कंट्रोलर का बॉक्स बाढ़ के स्तर से ऊपर लगाएँ।
wiring.5 | Verify earthing of the panel, pump and enclosure. | पैनल, पंप और बॉक्स की अर्थिंग जाँचें।
wiring.6 | Test the dry-run cut-off under supervision. | निगरानी में ड्राई-रन कट-ऑफ का परीक्षण करें।
mandi.doc.1 | Land record (7/12 extract or Jamabandi) | ज़मीन का रिकॉर्ड (7/12 उतारा या जमाबंदी)
mandi.doc.2 | ID proof | पहचान पत्र
mandi.doc.3 | Bank passbook | बैंक पासबुक
mandi.doc.4 | Dealer quote | डीलर कोटेशन
mandi.bis_note | ISI/BIS mark is compulsory on all pipes and emitters. | सभी पाइप और एमिटर पर ISI/BIS मार्क अनिवार्य है।
mandi.disclaimer | Quantities are computed from your verified inputs on the date shown. Prices are indicative; confirm with your dealer. | मात्राएँ दी गई तारीख को आपकी सत्यापित जानकारी से निकाली गई हैं। कीमतें अनुमानित हैं; डीलर से पुष्टि करें।
card.safety_line | Only a licensed electrician should work on the pump panel. | केवल लाइसेंसधारी इलेक्ट्रीशियन ही पैनल पर काम करे।
reused.pump | Your existing pump | आपका मौजूदा पंप
reused.starter | Your existing starter | आपका मौजूदा स्टार्टर
reused.gateway | Your spare Android phone (gateway) | आपका अतिरिक्त एंड्रॉइड फ़ोन (गेटवे)
card.starter_unknown | Starter unknown. Electrician must check. | स्टार्टर अज्ञात है। इलेक्ट्रीशियन जाँचे।

ALSO ADD to "strings" of both files these C12 code keys from audit section 1 (English/Hindi, human-written; short and plain): code.AUDIT_NO_PUMP | You have no pump. The plan adds one. | आपके पास पंप नहीं है। योजना में पंप जोड़ा गया है। ; code.AUDIT_EXISTING_SYSTEM_CONFLICT | Existing drip area is larger than the plot. It was capped. | मौजूदा ड्रिप क्षेत्र खेत से बड़ा है। उसे सीमित किया गया। ; code.KVK_NONE_IN_STATE_SHARD | Fewer than 3 KVKs found nearby. | पास में 3 से कम KVK मिले। ; code.KVK_PHONE_MISSING | Phone not listed. | फ़ोन सूचीबद्ध नहीं। ; code.KVK_COORD_APPROXIMATE | Location is approximate. | स्थान अनुमानित है। ; code.SOIL_EC_HIGH | Soil salinity is high. | मिट्टी की लवणता अधिक है। ; code.SOIL_MODE_SWITCH_AFTER_PASS | Soil mode changed. Please confirm again. | मिट्टी का तरीका बदला। कृपया दोबारा पुष्टि करें। ; code.SUB_LANDHOLDING_MISSING | Landholding was blank. Plot area is used. | कुल ज़मीन खाली थी। खेत का क्षेत्रफल लिया गया। ; code.SUB_QUOTE_BELOW_CAP | The quote is below the subsidy cap. Subsidy uses the actual quote. | कोटेशन सब्सिडी सीमा से कम है। सब्सिडी असली कोटेशन पर है। ; code.SUB_NEGATIVE_NET | Net amount was adjusted to zero. | शुद्ध राशि शून्य की गई। ; code.GATE_EVIDENCE_INVALID | The evidence is malformed. | प्रमाण की जानकारी गलत है। ; code.GATE_CHECKS_UNKNOWN | Unknown check for this step. | इस चरण के लिए अज्ञात जाँच। ; code.SESSION_FORBIDDEN | This plan belongs to another device. | यह योजना किसी और डिवाइस की है। ; code.PRESET_NOT_FOUND | Demo preset not found. | डेमो प्रीसेट नहीं मिला। ; code.PLOT_POLYGON_NOT_CLOSED | The outline is not closed. | घेरा बंद नहीं है। ; code.PLOT_STATE_UNSUPPORTED | This version supports MH, HR, PB, RJ, GJ, UP, MP and KA only. | यह संस्करण केवल MH, HR, PB, RJ, GJ, UP, MP और KA के लिए है। ; code.COPILOT_OFFLINE_FAQ | Showing offline answers. | ऑफ़लाइन जवाब दिखाए जा रहे हैं। ; code.DEFICIT_IRRIGATION | The schedule is shortened to fit your power hours (deficit irrigation). | आपके बिजली घंटों में फिट करने के लिए समय घटाया गया (कम सिंचाई)। ; code.SCHEDULE_SCALED | Run times were scaled to fit your power hours. | चलने का समय बिजली के घंटों के अनुसार घटाया गया। ; code.KUSUM_COMPONENT_B_CANDIDATE | Your diesel pump may qualify for a solar pump under PM-KUSUM. | आपका डीज़ल पंप PM-KUSUM में सोलर पंप के लिए पात्र हो सकता है। ; code.HYD_OFFLINE_NO_RECOMPUTE | Offline: showing the last verified result. | ऑफ़लाइन: आखिरी सत्यापित नतीजा दिखाया जा रहा है। (already exists in 03; keep a single copy).

7. PRESETS in public/presets/
- nashik_onion_1_5ha.json and karnal_wheat_3_2ha.json: copy verbatim from docs/01 sections 7.1 and 7.2, then ADD "power_start_local": "06:00" inside "hydraulics". Do not change any other value.
- jalna_tomato_0_8ha.json: write EXACTLY this content (audit P0-6):
{
  "preset_id": "jalna_tomato_0_8ha",
  "label_en": "Jalna · 0.8 ha Tomato · Diesel Pump",
  "label_hi": "जालना · 0.8 हेक्टेयर टमाटर · डीज़ल पंप",
  "locale": "en",
  "plot": {
    "pin": {"lat": 19.840362, "lng": 75.880478, "accuracy_m": 15},
    "polygon": {"type": "Polygon", "coordinates": [[[75.880000, 19.840000], [75.880955, 19.840000], [75.880955, 19.840723], [75.880000, 19.840723], [75.880000, 19.840000]]]},
    "state_code": "MH", "district_code": "MH_JALNA", "bigha_state_code": "MH", "ha_per_bigha_override": null
  },
  "crop": {"crop_id": "tomato", "sowing_date_offset_days": -10},
  "soil": {"mode": "shc_card", "sample_status": "collected", "n_kg_ha": 230, "p_kg_ha": 12, "k_kg_ha": 150, "ph": 8.7, "ec_ds_m": 1.4, "oc_pct": 0.42},
  "resources": {
    "budget_inr": 70000, "smartphone_comfort": "high", "network_type": "4g",
    "has_spare_android": true, "spare_android": {"android_version": 12, "ram_gb": 4},
    "inventory": {
      "pump": {"present": true, "pump_type": "diesel", "hp": 5, "starter_type": "none", "age_years": 6},
      "mainline": {"present": true, "diameter_mm": 50, "length_m": 60, "material": "hdpe"},
      "filter": {"present": false}, "sump_tank_l": 0, "existing_drip_ha": 0, "existing_sprinkler_ha": 0
    }
  },
  "hydraulics": {
    "water_source": "open_well", "pump_hp": 5, "pipe_diameter_mm": 50, "pipe_material": "hdpe", "distance_m": 60,
    "power_source": "diesel", "power_hours_per_day": 8, "power_start_local": "06:00",
    "container_capacity_l": 40, "bucket_runs_l": [22, 22, 23], "irrigation_method": "drip",
    "deficit_resolution": "accept_deficit_irrigation", "design_et0_mm_day_seed": 5.2
  },
  "subsidy": {
    "total_landholding_ha": 0.8, "dealer_quote_inr": null, "subsidy_pursued": true,
    "docs_ready": {"land_record": true, "id_proof": true, "bank_passbook": true, "dealer_quote": true},
    "bis_marks_verified": true
  }
}

8. scripts/check_data.py (stdlib only, runnable from any cwd, exit code 1 on any failure, prints one line per failure)
- All 5 data files and 3 presets exist and parse. Every data file has meta.as_of and meta.source_note.
- Every sku_id referenced by required_bom_rules exists in catalog_prices: shared, optional, adapter_sku_gi, storage_sku, starter_sku_by_pump_type values, valve_by_flow, filter_by_flow, every methods.*.lateral/head/fittings sku, and "{submain_family}-{size}" and "{mainline_family}-{size}" for sizes 32, 40, 50, 63, 75, 90, 110.
- i18n.en.json and i18n.hi.json have identical key sets in "strings" and "plan_text", no empty value, 7 schedule days each with title and 3 or 2 tasks as listed, wiring.1..6, copilot_faq lists with the same ids.
- Required keys exist in "strings": every code.* key named in docs/01 section 6.x.5 failure tables and in the C12 list above, every check.<key> for G1..G6 (use the key list in docs/03 section 1.11 ALL_CHECK_KEYS), stage.1..6.title, gate.status.* (6), gate.mode.* (4), sim.dry_run_banner, preset.pill.a/b/c.
- Gzip size limits: each static data file <= 25600 bytes gzip; each preset <= 15360 bytes gzip.
- All presets have the keys plot, crop, soil, resources, hydraulics, subsidy, label_en, label_hi, locale, preset_id; every hydraulics block has power_start_local; the Jalna preset has deficit_resolution "accept_deficit_irrigation" and docs_ready all true.

9. TESTS
- backend/tests/conftest.py: fixtures `data` (get_bundle), `clock` (Clock("2026-12-02")), env var KHET_TODAY set to "2026-12-02" for the whole session, and a `preset` factory fixture loading a preset JSON by id from public/presets.
- backend/tests/test_data_files.py: asserts load_bundle() works; pipe_inner_mm keys are ints (e.g. data.pipe_inner_mm[63] == 58.0); catalog contains FLT-DISC-2 with pack_size 1; data_version is identical on two loads; snapshot_hash(bundle) is stable across two calls; en and hi key parity; the three presets parse and Preset C values equal the JSON above; every static file passes the gzip limits; scripts/check_data.py returns exit code 0 when run through subprocess.

Output complete files only. No TODO, no ellipsis, no placeholder values.
```

**Verify**

```bash
cd backend && python -m pip install -r requirements.txt && python ../scripts/check_data.py && python -m pytest -q
```

---

## Pass 2: Models, errors, MemoryStore, engines for Stages 1 to 3

**Files to create:** `backend/app/errors.py`, `backend/app/db.py`, `backend/app/models/{__init__,common,session,envelope,stage1,stage2,stage3,stage4,stage5,stage6,gates,copilot}.py`, `backend/app/engine/{__init__,result,geo,crop,weather,kvk,soil,audit,zones}.py`, `backend/tests/{test_models_contract,test_geo,test_crop,test_weather,test_kvk,test_soil,test_audit,test_zones,test_store}.py`.

```text
Continue Khet-OS v1. Read docs/01, 02, 03, 04 and this playbook. Precedence: this prompt > 04 > 03 > 02 > 01. The five data files, presets, config, clock and loader from Pass 1 exist; use them.

TASK: Pydantic models, errors, MemoryStore, and the deterministic engines for Stages 1 to 3 plus the equal-area splitter, with unit tests. No routes, no gates yet.

A. errors.py and models (copy docs/03 section 1.1 to 1.13, applying EVERY patch below; no field renames)
1. errors.py: as 03 section 1.1 with: FIELD_CODES gains "coordinates": "PLOT_POLYGON_TOO_FEW_POINTS" and "power_start_local": "REQUEST_VALIDATION_FAILED". Restrict the code-extraction regex so that only tokens starting with one of the prefixes PLOT_, CROP_, SOIL_, AUDIT_, HYD_, SUB_, GATE_, PLAN_, COPILOT_, REQUEST_, KVK_ are taken as codes (audit B9).
2. models/common.py: as 03. PlotPolygon must raise ValueError("PLOT_POLYGON_TOO_FEW_POINTS") in a validator when the ring has fewer than 4 positions (3 distinct vertices + closing) instead of using min_length=4 on the ring; keep PLOT_POLYGON_TOO_MANY_POINTS (more than 51 positions) and PLOT_POLYGON_NOT_CLOSED. These are 422 errors (audit P1-12). Add LocalClock alias (already in 03). Remove nothing else.
3. models/session.py: as 03 section 1.3 but SessionTx has NO assert_not_stale and no client_updated_at anywhere. SessionTx.merge(patch, keep_existing_on_none: bool) copies each key of each section; when keep_existing_on_none is True a None value never overwrites an existing non-None value (audit P1-8); request patches use False, engine results use True. Also SessionTx.touch(stage, now_iso) and assert_unlocked(stage) exactly as in 03. new_session() must also set session["_requests"] = {} (private store of each gated stage's last request dump).
4. models/stage1.py: as 03. PlotAnalyzeRequest unchanged.
5. models/stage2.py: as 03. KvkSection.kvk_selected_id stays optional.
6. models/stage3.py: as 03 plus PumpAsset.starter_reuse_status: ReuseStatus = ABSENT (audit P1-1). All existing fields kept.
7. models/stage4.py: as 03 plus power_start_local: LocalClock = "06:00" on BOTH HydraulicsRequest and HydraulicsSection (audit P0-8). HydraulicsSection.zone_run_minutes and total_run_minutes stay float.
8. models/stage5.py: SubsidyMatchRequest gains phase_zone_ids: list[ZoneId] = [] (max 6) and upsize_mainline: bool = False (audit P1-3). SubsidySection echoes both. KusumSection.eligible = (component is not None); reason only when no pump data exists (audit P1-6).
9. models/stage6.py: PlanCompileRequest has NO fields (empty body) and session_patch() returns {}. PlanCompiled keeps phase_zone_ids and upsize_mainline (echoed from the subsidy section). Everything else as 03. Add PresetApplyData (optional dict fields plot, crop, weather, soil, kvk, resources, hydraulics, subsidy, plan) and PresetApplyResponse(ResponseEnvelope[PresetApplyData]) with extra fields preset_id: str, stage_reached: int in models/common.py or stage6.py.
10. models/gates.py and models/copilot.py: as 03.
11. models/__init__.py: re-export modules only (no EXPORTED_MODELS, no codegen).

B. db.py: MemoryStore ONLY (no asyncpg, no Supabase). Copy the MemoryStore semantics of 02 section 2.5.2, with: an asyncio.Lock per store (one global lock is fine), locked(device_id, session_id, *, create, reset=False, locale="en", preset_id=None) as an async context manager yielding SessionTx on a deep copy; the row is written back only if the with-block exits without an exception (so any raised KhetError rolls back); reset=True replaces any existing session of that device with a fresh new_session; a session owned by another device raises KhetError(403, "SESSION_FORBIDDEN"); create=False on a missing session raises KhetError(409, "GATE_UPSTREAM_LOCKED", field="gates.G1"); read_gate_statuses; read_session (deep copy); copilot_hit(device_id, session_id, limit=10) using time.time() with a 3600 s window. Remove every stale-write concept.

C. engine/result.py: dataclass EngineResult(sections: dict, validation_ok: bool = True, reject_code: str | None = None, centroid_moved_km: float = 0.0, response_sections: dict | None = None).
Engine signature everywhere: (req, session, data, clock) -> EngineResult. Engines are pure (no module globals except the weather cache), build sections with the Pydantic models and .dump(), and NEVER mutate `data`.

D. ENGINES
1. engine/geo.py: `async def analyze_plot(req, session, data, clock)`. Order: (a) polygon via shapely; invalid or self-intersecting -> block PLOT_POLYGON_SELF_INTERSECT; (b) geodesic area with pyproj.Geod(ellps="WGS84").geometry_area_perimeter, abs, area_m2/area_ha/area_acres (x 2.471054); (c) area_ha < 0.05 -> PLOT_AREA_TOO_SMALL, > 10.0 -> PLOT_AREA_TOO_LARGE; (d) pin must be inside the polygon (shapely contains) else PLOT_PIN_OUTSIDE_POLYGON; (e) state_code: request value else nearest state_centroid by Haversine (R = 6371.0088 km); if no centroid is within 600 km, or the state is not in data.kvk keys -> block PLOT_STATE_UNSUPPORTED; add validation flag BORDER_STATE_AMBIGUOUS when the state was inferred and the nearest and second-nearest centroid distances differ by less than 20 km; (f) district_code: request value else the district_code of the nearest KVK entry in that state, else "STATE_<code>"; (g) bigha: factor = override else data.bigha_conversion[bigha_state_code or state_code] else DEFAULT; bigha_basis farmer_override | state_standard | fallback_standard; area_bigha = area_ha / factor; ha_per_bigha_used stored; (h) centroid via shapely; (i) crop via engine.crop; CROP_CYCLE_COMPLETED (today > sowing + total_cycle_days) and CROP_SOWING_TOO_FAR_FUTURE (> today + 90 d) are blocks; the sowing window start is today - total_cycle_days + 1; (j) weather via engine.weather. Blocks return EngineResult(sections={}, validation_ok=False, reject_code=<CODE>). centroid_moved_km = Haversine between the previous session plot.centroid (if any) and the new centroid, else 0. area_source = "pyproj_geod". WEATHER fallback adds flag WEATHER_FETCH_FAILED to plot.validation_flags (not a block).
2. engine/crop.py: pure functions. days_after_sowing = today - sowing_date (may be negative for future sowing: stage "initial", kc = kc_ini). Stage boundaries (audit P1-7): DAS 0..ini-1 initial, then development, mid, late; a day belongs to the earlier stage until its length is exhausted; DAS clipped to total_cycle_days-1. kc: constant kc_ini in initial; linear kc_ini->kc_mid with progress (DAS-ini)/dev across development; constant kc_mid in mid; linear kc_mid->kc_end with progress (DAS-ini-dev-mid)/late across late. Preset checks: Nashik onion DAS 20 -> development, kc 0.61; Karnal wheat DAS 17 -> initial, kc 0.30. Weather aggregation per 01 section 6.1.2 (effective rain = 0.8 x precip when precip >= 5 mm). Also implement design_et0_mm_day(daily, climatology_monthly, sowing_date, crop_row): the mid-season months are the calendar months touched by dates [sowing + ini + dev, sowing + ini + dev + mid - 1]; result = max(max(daily et0), max(climatology[m] for those months)). Hydraulics (Pass 3) will call it; it is NOT used when a preset seed applies (R13).
3. engine/weather.py: module-level `_cache` dict and `reset_cache()`. `async def get_daily_weather(lat, lng, today, district_code, state_code, crops, clock, now_s=None) -> tuple[str, list[dict], str | None]` returning (source, rows, fetched_at). Tier 0: cache hit < 3 h for key (round(lat,1), round(lng,1)) -> "cache". Tier 1: create an httpx.AsyncClient PER CALL (timeout 3 s, asyncio.wait_for 3 s), the URL in 01 section 6.1.2, require 7 non-null days of both variables -> "open_meteo". Tier 2 (any httpx error, timeout, KeyError, ValueError): climatology from crops["et0_climatology"] (district entry else STATE_<state_code>), 0 mm rain, 7 days from today. The tier-2 call MUST be inside the same try/except flow and a missing state raises KhetError(422, "PLOT_STATE_UNSUPPORTED") (audit P1-9).
4. engine/kvk.py: haversine_km(lat1, lng1, lat2, lng2) with R = 6371.0088; `nearest(req, session, data, clock)`: candidate pool = KVKs of the plot state plus the states in data.neighbours[state]; sort by (distance_km, kvk_id); top 3, distance rounded to 1 decimal; tel_uri "tel:" + digits when phone present else None; geo_uri "geo:{lat},{lng}"; flags: KVK_ALL_FAR (nearest > 100 km), KVK_NONE_IN_STATE_SHARD (fewer than 3 candidates), KVK_PHONE_MISSING, KVK_COORD_APPROXIMATE. kvk_selected_id = request value else the value already in session.kvk (never overwrite a stored selection with None). Zig-zag sampling plan (definition, deterministic): composite_samples = ceil(area_ha / 2.5); points_per_composite = 8 if area_ha <= 1.0 else 10; strips = zones.split_equal_area(polygon, composite_samples, area_m2, pin); in each strip, work in the rotated metric frame of that function: sampling axis = the longer side of the strip bbox, centreline = the middle of the other side; the k-th point (k = 0..m-1) sits at t = (k + 0.5) / m along the axis, offset perpendicular to the centreline by +/- 0.35 x strip width alternating (k even = left); if a point is outside the strip polygon move it toward the strip representative point by bisection (20 iterations) until inside. Output a GeoJSON FeatureCollection with composite_id "C1".. and sequence 1..m, depth_cm 15. The engine returns sections {"kvk": KvkSection, "soil": {"sampling_plan": SamplingPlan}} (only that soil key, shallow merge keeps the rest).
5. engine/soil.py: classify() with soil_rating_thresholds: N low < 280, medium 280-560 inclusive, high > 560; P low < 10, medium 10-25, high > 25; K low < 108, medium 108-280, high > 280; OC low < 0.50, medium 0.50-0.75, high > 0.75; pH acidic < 6.0, acceptable 6.0-8.5 inclusive, alkaline > 8.5; EC normal <= 1.0, marginal <= 2.0, high > 2.0. SHC mode needs all six values else block SOIL_SHC_INCOMPLETE; shc_issue_date in the future -> block SOIL_SHC_FUTURE_DATE. Baseline mode: values from data.district_soil_baseline districts[district_code] else states["STATE_<state>"], confidence "provisional"; none -> block SOIL_BASELINE_NOT_FOUND. district_code = request value else session plot.district_code. Advisory flags: HIGH_EC_FOR_CROP (ec > crop ec_threshold_ds_m), ALKALINE_FLUSHING_ADVISED (pH > 8.5), STALE_SHC (older than 3 years), LOW_OC_MULCH_ADVISED (OC < 0.50). Return SoilClassification dump (never sampling_plan). Preset C expected: ph_class alkaline, ec_class marginal, flags = [LOW_OC_MULCH_ADVISED, ALKALINE_FLUSHING_ADVISED] (no HIGH_EC_FOR_CROP because tomato threshold is 2.0).
6. engine/audit.py: `retrofit(...)`. gateway_qualified = has_spare_android and android_version >= 8 and ram_gb >= 1 (read thresholds from reuse_rules.gateway). budget_inr_per_ha = int(round(budget_inr / half_up(plot.area_ha, 2))) with half_up implemented through Decimal ROUND_HALF_UP (audit P0-5); bands from reuse_rules.budget_bands_inr_per_ha; ui_mode guided iff smartphone_comfort == low. Reuse status per reuse_rules: pump present -> reuse_as_is; starter_reuse_status from starter_reuse; mainline per material map; filter present -> reuse_as_is else absent. Flags: PUMP_AGE_HIGH (age > 15), AUDIT_STARTER_UNKNOWN (starter unknown, also when none/unknown for electric pumps), AUDIT_BUDGET_VERY_LOW (band constrained), AUDIT_SPARE_PHONE_TOO_OLD, KUSUM_COMPONENT_B_CANDIDATE (diesel), AUDIT_NO_PUMP, AUDIT_EXISTING_SYSTEM_CONFLICT (existing_drip_ha > plot area; cap the value at the plot area). The pump reuse_status is reuse_as_is even for a diesel pump.
7. engine/zones.py: copy the splitter of docs/02 section 4.1 and make it run: `split_equal_area(polygon_geojson, n, geodesic_area_m2, pin_lnglat=None, clip_fraction=1.0) -> list[Strip]`, `to_geojson(strip, dp=6)`, `build_strips(session)` (reads plot.polygon, plot.area_m2, plot.pin, hydraulics.zone_count and hydraulics.planned_area_ha; clip_fraction = 1.0 when planned_area_ha >= half_up(plot.area_ha, 2), else planned_area_ha / plot.area_ha; raises SplitterError on failure). clip_fraction < 1 first keeps the slab nearest the pin whose area equals clip_fraction of the total, then splits that slab into n equal strips (audit P1-4); the area scale uses geodesic_area_m2 x clip_fraction. Z1 is the strip nearest the pin. Keep tolerance 0.5% with 48 then 96 bisection iterations.

E. TESTS (all offline; weather uses respx; no network)
- test_models_contract.py: every model imports; `python -c "import app.models"` works with no cycle; new_session shape (G1 active, G2..G6 locked, verification_mode None, _requests {}); PlotPolygon raises the exact codes; request validators raise the 03 R16 codes; merge keep_existing_on_none behaviour.
- test_geo.py (T-A1): Preset A area_ha within 1.45-1.55, acres = ha x 2.471054 (+/-0.01), bigha 5.93 (fallback 0.2529), state MH, district MH_NASHIK; Preset B area 3.10-3.30, bigha ~31.6 with HR 0.1012; bow-tie polygon blocks; too small / too large blocks; pin outside blocks; state outside the 8 supported blocks with PLOT_STATE_UNSUPPORTED; crop window blocks.
- test_crop.py: the kc and stage checks above including exact boundary days (DAS 14 initial, 15 development for onion), net_irrigation_need_7d_mm arithmetic, design_et0 months logic.
- test_weather.py: live stub, cache hit within 3 h (second call makes no request), HTTP error and timeout fall back to climatology, unsupported state raises PLOT_STATE_UNSUPPORTED.
- test_kvk.py (T-K1, T-K2): the reference distance in the test is computed by the test itself with an independent implementation of the Haversine formula using R = 6371.0088 (audit P2-6), within 0.1 km; Preset A/B centroids give strictly ascending distances; a crafted duplicate-distance fixture checks the kvk_id tie-break; sampling plan: composite_samples 1 for Nashik and 2 for Karnal, points_per_composite 10, every point inside the plot polygon, sequences contiguous.
- test_soil.py (T-S1): parametrised over every boundary value (280, 560, 10, 25, 108, 280, 0.50, 0.75, pH 6.0 and 8.5, EC 1.0 and 2.0); Preset A classes (low, medium, high, acceptable, normal, medium) and no STALE_SHC; Preset B baseline Karnal; Preset C flags; the error blocks.
- test_audit.py: Preset A (reuse_as_is for pump/starter/mainline, filter absent, gateway_qualified true, band standard, budget_inr_per_ha 66667 exactly, flags empty), Preset B (guided ui_mode, gateway false), Preset C (diesel flags, starter none).
- test_zones.py: Preset A split in 3 gives areas equal within 0.5% and axis extents about 50 m; n = 1 returns the whole polygon; clip_fraction 0.5 returns about half the area; a concave L-shaped polygon yields equal areas (a MultiPolygon is allowed); sum of strip areas equals the geodesic area.
- test_store.py: an exception inside locked() leaves the stored session unchanged; reset replaces; a foreign device gets SESSION_FORBIDDEN.
Every engine test validates its sections with the matching Stage<N>Data model.

Output complete files only. No TODO, no ellipsis, no placeholder values.
```

**Verify**

```bash
cd backend && python -c "import app.models, app.errors, app.db, app.engine.geo, app.engine.zones" && python ../scripts/check_data.py && python -m pytest -q
```

---

## Pass 3: Engines for Stages 4 to 6 and the golden tests

**Files to create:** `backend/app/engine/{electrics,hydraulics,bom,subsidy,schedule,cards,simulator,plan}.py`, `backend/app/presets.py`, `backend/tests/{helpers,test_hydraulics,test_bom,test_subsidy,test_electrics,test_plan,test_simulator,test_golden_fixtures}.py`, `backend/tests/golden/{area_nashik.json,sim_dry_run.json}` (written by the tests).

```text
Continue Khet-OS v1. Read docs/01, 02, 03, 04 and this playbook. Precedence: this prompt > 04 > 03 > 02 > 01. Passes 1 and 2 are green; reuse their models, loader and engines. Never mutate DataBundle; never use a golden value to bend code (if a golden fails, the code is wrong).

TASK: the Stage 4 to 6 deterministic engines, the preset-to-request mapper, and the golden tests. Still no routes.

A. engine/electrics.py (audit P0-7)
- profile_constants(hp: float, phase: Literal["single", "three"]) -> dict returning EXACTLY these unrounded keys: rated_current_a, dry_run_threshold_a (0.65 x rated), overcurrent_threshold_a (1.25 x rated), dry_run_confirm_s (5), dry_run_sim_current_a (0.35 x rated).
- three-phase rated = hp x 746 / (1.732 x 415 x 0.80 x 0.85) (about hp x 1.526); single-phase rated = hp x 746 / (230 x 0.75 x 0.75) (about hp x 5.766). The text "1.728" in docs/01 is wrong and must not be used. Rounding to 2 decimals happens only in simulator.build_profile and the cards.

B. engine/hydraulics.py: `check(req, session, data, clock)` implementing docs/01 section 6.4.2 with the constants in data.hc and these binding rules:
1. planned_area_ha = half_up(req.planned_area_ha or plot.area_ha, 2) using Decimal ROUND_HALF_UP (audit P0-5). This single rounded value is used for demand, zones and (later) subsidy caps. Nashik therefore gives total_demand_l_day exactly 94500 and Karnal 235520.
2. pump_hp = req.pump_hp, else resources.inventory.pump.hp when a pump is present, else req.planned_pump_hp; none -> block HYD_PUMP_ABSENT_NO_PLAN.
3. irrigation_method = req.irrigation_method or crop.recommended_method. power_hours_per_day: None for diesel or solar_standalone -> 8 with power_hours_defaulted = True and flag HYD_DIESEL_HOURS_MISSING; None for a grid source -> block HYD_POWER_HOURS_INVALID.
4. Bucket rules (blocks, sections = {}): fewer than 2 runs HYD_BUCKET_TOO_FEW_RUNS; any run >= container capacity HYD_BUCKET_OVERFLOW_SUSPECTED; run_spread_pct > 15 HYD_BUCKET_INCONSISTENT; q_lph < 500 HYD_FLOW_TOO_LOW. q_lph = statistics.median(runs) x 240 exactly.
5. Velocity, Hazen-Williams (L_eq = distance x 1.10; C by material; Q in m3/s; D = inner diameter in m), classes and recommended_pipe_diameter_mm (equals the current size when friction is ok and velocity is not excessive; otherwise the smallest standard size at or above the current size with hf_per_100m <= 3.0 and velocity not excessive; 110 if none)).
6. design_et0_mm_day: if session.preset_id is set and req.design_et0_mm_day_seed is not None, use the seed (R13); otherwise crop.design_et0_mm_day(...) using session weather.daily and the climatology of the plot district (STATE_ fallback). etc, gross demand, supply, zones per 01 section 6.4.2 with the system_flow_lph_per_ha constants. zone_run_minutes and total_run_minutes are floats (not rounded).
7. Deficit: if water_sufficiency is deficit or schedule_fits is false: with no deficit_resolution return the FULL sections but validation_ok = False and reject_code = "HYD_WATER_DEFICIT" (the UI needs the numbers). With a resolution: reduce_area -> planned_area_ha = max(0.05, floor(irrigable_area_ha_per_day / 0.05) x 0.05) rounded to 2 decimals and everything recomputed; add_storage -> required_storage_l = ceil(total_demand_l_day - daily_deliverable_l); add_second_source and accept_deficit_irrigation -> no change in numbers; the gate then proceeds (validation_ok True).
8. Flags (list on the section): HYD_VELOCITY_EXCESSIVE, HYD_FRICTION_HIGH (hf_per_100m > 6.0), HYD_FRICTION_MARGINAL (3.0 to 6.0), HYD_WATER_DEFICIT, HYD_ZONES_EXCESSIVE (zone_count > 6).
Expected goldens: Preset A q 11520, velocity 1.21 (+/-0.02), friction 3.3 m (+/-0.1), hf 2.51, ETc 5.67, demand 63000 / 94500, deliverable 97920, sufficient, 3 zones x 0.50 ha, 164 (+/-1) min each, 492 total, schedule fits. Preset B q 36000, velocity 1.85 (+/-0.03), friction 7.9 m (+/-0.2) with hf 3.61 marginal, recommended 110, ETc 5.52, demand 73600 / 235520, deliverable 244800, 2 zones x 1.60 ha, 196 (+/-1) min, total ~393 fits. Preset C q 5280, demand 66444 (+/-1) / 53156 (+/-1), deliverable 35904, deficit_pct 32 (+/-1), 4 zones x 0.20 ha, schedule does not fit.

C. engine/bom.py: implement docs/02 section 2.4.3 with these fixes. Signature `compile_delta_bom(session, strips, data, *, phase_zone_ids, upsize_mainline) -> dict`.
1. inner_mm = data.pipe_inner_mm (int keys, audit P0-3). catalog = {**data.catalog} (a shallow local copy; synthetic pump SKUs are added only to this local copy; never touch data).
2. Guard every `lines[sku]` access with `if sku in lines`. If no zone remains after phasing raise KhetError(409, "PLAN_ZONE_COUNT_MISMATCH", ...).
3. Quantities use design_area_ha = planned_area_ha (already half-up). Submain length and diameter, lateral, heads, valves, filter, fittings, shared items, mainline, pump line, starter line, storage line exactly as in 02 section 2.4.1 to 2.4.3. A GI mainline adds ADP-GI-ADAPTER x 2. A present electric pump whose starter is none or unknown adds the starter SKU (STR-DOL-3PH or STR-1PH) as a replace line. A diesel pump with starter none adds NO starter line. CTL-ESP32-KIT and ENC-CABLE-LOT are added for every plan.
4. reused_items (audit P1-1): besides lines with reused_qty > 0, append synthetic entries with qty 1: sku_id EXIST-PUMP (when a pump is present; reuse_status from resources.inventory.pump.reuse_status), EXIST-STARTER (when starter_reuse_status is reuse_as_is), EXIST-GATEWAY (when gateway_qualified is true). Their name_en/name_hi come from data.i18n["en"]["plan_text"]["reused.pump|reused.starter|reused.gateway"] and the hi file (never from the catalog).
5. optional_lines contains GW-ANDROID-KIT only when gateway_qualified is false (audit/R1); never counted in gross_inr.
6. gross_inr = sum of delta line_total_inr using CATALOG prices always (audit P2-4).
7. The Nashik delta has exactly these 7 lines and total 126800: DRP-LAT-16-1P6 18750 m, FLT-DISC-2 1, PVC-SUB-50 150 m, FIT-DRIP-LOT 1, CTL-ESP32-KIT 1, VLV-SOL-2 3, ENC-CABLE-LOT 1. The Karnal gross is exactly 100400 (heads 224, SPR-LAT-HDPE-40 2670 m, PVC-SUB-75 204 m, FIT-SPR-LOT 1, VLV-SOL-3 x 2, kit, enclosure; mainline PVC-MAIN-90 200 m fully reused so it is absent from the delta).
8. bom reads phase_zone_ids and upsize_mainline ONLY from its arguments (callers pass session["subsidy"] values).

D. engine/subsidy.py: `match(...)` per docs/01 section 6.5.2 with: planned_area_ha from session hydraulics (already half-up); total_landholding_ha = request value else plot.area_ha (flag SUB_LANDHOLDING_MISSING); strips = zones.build_strips(session); bom = compile_delta_bom(session, strips, data, phase_zone_ids=req.phase_zone_ids, upsize_mainline=req.upsize_mainline); gross_inr always from catalog lines; rate 55 if total_landholding_ha <= 2.0 else 45; subsidy_area_ha = min(effective_area_ha, 5.0) where effective_area_ha = planned_area_ha, or planned_area_ha x k / zone_count when k of the zones are phased; flag SUB_AREA_OVER_CAP when planned > 5; normative_cap_inr = int(round(normative_cost_per_ha[method] x subsidy_area_ha)); eligible_actual_inr = round(dealer_quote_inr x f) when a quote is given, else round(sum of pmksy_eligible line totals x f), where f = subsidy_area_ha / effective_area_ha x (k / zone_count if phased else 1); eligible_cost_inr = min(eligible_actual_inr, cap); not_subsidised_inr = eligible_actual_inr - eligible_cost_inr; pmksy_subsidy_inr = round(eligible_cost_inr x rate / 100); net_payable_inr = max(0, gross_inr - subsidy) (flag SUB_NEGATIVE_NET if clamped); affordable = net <= budget_inr; flags SUB_QUOTE_ABOVE_CAP / SUB_QUOTE_BELOW_CAP / SUB_NOT_AFFORDABLE. price_basis = dealer_quote when a quote is given else catalog_estimate. scheme_mode = pmksy if subsidy_pursued else informational. KUSUM: pump_type and hp from the Stage 3 pump (or hydraulics.planned_pump_type / planned_pump_hp); Component C when an electric pump is present, Component B when the pump is diesel or absent or power_source is diesel or solar_standalone (B wins); eligible_hp_for_cfa = min(hp, 7.5); indicative_cfa_inr = int(round(90000 x eligible_hp x 0.30)); a pump above 7.5 HP still matches with the cap (no SUB_KUSUM_NOT_ELIGIBLE); reason SUB_KUSUM_NOT_ELIGIBLE only when no hp is known; notes from kusum_rules. Gate blocks: when subsidy_pursued and bis_marks_verified is false -> SUB_BIS_NOT_VERIFIED; when subsidy_pursued and any docs_ready flag is false -> SUB_DOCS_INCOMPLETE. In these two cases return the FULL sections with validation_ok = False (numbers stay visible). Goldens: Preset A rate 55, cap 120000, eligible 112500, subsidy 61875, gross 126800, net 64925, affordable, KUSUM C with 5 HP and cfa 135000; Preset B rate 45, cap 89600, eligible 84800, subsidy 38160, gross 100400, net 62240, KUSUM C with eligible_hp 7.5 and cfa 202500; Preset C rate 55, KUSUM B, price_basis catalog_estimate. A 6 ha plot subsidises 5 ha.

E. engine/schedule.py, engine/cards.py, engine/simulator.py, engine/plan.py
1. schedule.py: irrigation_schedule: zones run sequentially starting at hydraulics.power_start_local (audit P0-8) with start_time_local = cumulative start in HH:MM (floor to minute, wrap past midnight). If total_run_minutes > effective_run_hours x 60, scale every zone's run_minutes by effective_run_hours x 60 / total_run_minutes and add plan flag DEFICIT_IRRIGATION when hydraulics.deficit_resolution is accept_deficit_irrigation, else SCHEDULE_SCALED (audit P1-5); the total never exceeds the effective hours. schedule_7d: 7 days from compile date + 1 with owners [farmer, mandi_and_farmer, farmer, electrician, farmer_and_electrician, farmer, farmer], title_en/title_hi and tasks (BilingualText) read from plan_text keys schedule.N.title and schedule.N.task.M of the en and hi files (never generated text).
2. cards.py: build MandiCard and ElectricianCard from the models in 03 section 1.10. All prose comes from plan_text (mandi.doc.1..4 only when subsidy_pursued, mandi.bis_note, mandi.disclaimer, card.safety_line, wiring.1..6, card.starter_unknown). reused_do_not_sell uses the reused_items names (en and hi). crop names from crops catalog. delta_line_count = len(delta_bom).
3. simulator.py: build_profile(session) per docs/02 section 4.2, but hp = hydraulics.pump_hp or hydraulics.planned_pump_hp (audit P1-10); phase "single" iff power_source == single_phase else "three"; profile_basis equivalent_electric_demo for diesel and solar_standalone (R8); fixed seed 0x4B484554; series values rounded as in 02; plus dry_run_oracle(profile) returning {"trip_tick": 5, "relay": "open", "pump_state": "off", "fault": "DRY_RUN"} for the injected dry series.
4. plan.py: `compile_plan(session, data, clock, coord_dp=6) -> dict` orchestrating zones.build_strips (catch SplitterError -> the caller returns reject PLAN_SPLITTER_UNEVEN), bom (phase and upsize read from session["subsidy"]), schedule, cards, simulator profile. Assert len(strips) == hydraulics.zone_count else raise KhetError(500, "PLAN_ZONE_COUNT_MISMATCH"). Output is a PlanSection dump (stored) with: status "compiled", confidence "reduced" iff gates.G1.verification_mode == "remote_attested" else "normal", flags PLAN_BUDGET_EXCEEDED (net > budget and not phased), PLAN_PHASE_ONE_ONLY (phased), PLAN_BOM_EMPTY (no delta lines; still valid), schedule flags, phased/phase_zone_ids/upsize_mainline echoed from subsidy, compiled_at = clock.now_iso(). Also export `response_view(plan_section) -> dict` that removes simulator_profile (R14) and `round_plan_coords(plan, dp)`.
5. An `engine.plan` pure function exists; docs/03 section 1.14's mention of "engine.plan" is satisfied by this module.

F. app/presets.py: `load_preset(preset_dir, preset_id) -> dict` (KhetError 404 PRESET_NOT_FOUND when missing; preset_id must match ^[a-z0-9_]{1,64}$) and `build_requests(preset, today)` returning a dataclass PresetRequests(plot, soil, audit, hydraulics, subsidy) of validated request models: plot = PlotAnalyzeRequest(locale, preset_id, pin, polygon, state_code, bigha_state_code, district_code, ha_per_bigha_override, crop_id, sowing_date = today + sowing_date_offset_days); soil = SoilClassifyRequest(preset soil fields, shc_issue_date = today + offset when present, district_code = plot.district_code); audit = AuditRetrofitRequest(preset resources); hydraulics = HydraulicsRequest(preset hydraulics, including power_start_local, deficit_resolution, design_et0_mm_day_seed); subsidy = SubsidyMatchRequest(preset subsidy).

G. TESTS (offline; respx weather stub returns 7 days with precip 0 and et0 3.1 starting at KHET_TODAY)
- tests/helpers.py: `run_engines(preset_id, through_stage, data, clock, respx_mock) -> dict` builds a session with new_session, applies each request patch (merge with keep_existing_on_none False), runs the engines in order (geo, kvk, soil, audit, hydraulics, subsidy, plan) merging engine sections (keep True) and marking all gates passed with G1 verification_mode preset_attested so plan.confidence is normal.
- test_electrics.py: Nashik 7.63 A / 4.96 A, Karnal 15.26 A / 9.92 A, single-phase 3 HP = 17.30 A (+/-0.01).
- test_hydraulics.py: T-H1 (q = median x 240 exactly for all presets), T-H2, T-H3, T-H4 as listed, plus every block code, the deficit-with-numbers behaviour, reduce_area and add_storage, power hours default, preset seed vs weather design ET0, planned_area_ha half-up (Nashik 94500, Karnal 235520).
- test_bom.py: T-B1 (Nashik exactly 126800 and the 7 lines; no reused item in the delta; no duplicate sku_id; Stage 5 preview gross equals plan gross; Karnal 100400), reused_items contain EXIST-PUMP, EXIST-STARTER, EXIST-GATEWAY for Nashik and the mainline for Karnal; GI mainline adds the adapter; friction_class high forces the upsized mainline line; no pump adds a priced pump line and a local catalog entry while data is unchanged (compare snapshot_hash before and after); add_storage adds the tank line; starter unknown adds STR-DOL-3PH; phased plan keeps only the chosen zones' per-zone lines; empty zone list raises PLAN_ZONE_COUNT_MISMATCH.
- test_subsidy.py: T-P1, T-P2 (6 ha -> subsidy_area_ha 5), T-P3, quote above and below the cap, informational mode, SUB_BIS_NOT_VERIFIED and SUB_DOCS_INCOMPLETE return numbers with validation_ok False, phased subsidy.
- test_plan.py: compile on all three presets: 3/2/4 zones, Nashik 7 delta lines and rated 7.63 A and threshold 4.96 A, Karnal 15.26 A and 9.92 A, Preset C zone minutes scaled so the total <= 408 with flag DEFICIT_IRRIGATION, schedule start 06:00, 7 days with owners, mandi and electrician cards non-empty in both languages, the gzip size of the response view of every compiled plan < 15360 bytes, optional_lines contains GW-ANDROID-KIT only for Karnal.
- test_simulator.py (T-SIM1 Python half): oracle trips at tick 5; profile series lengths 60; payload size; non-electric basis; absent pump uses planned_pump_hp.
- test_golden_fixtures.py: regenerates and writes backend/tests/golden/area_nashik.json ({"polygon": <Preset A polygon>, "area_m2": <pyproj value>}) and backend/tests/golden/sim_dry_run.json ({"profile": <Preset A simulator profile>, "oracle": <dry_run_oracle result>}), asserts the files were written and valid. These are read by the frontend vitest tests in Pass 7.
- A test proving DataBundle immutability: snapshot_hash before and after running all three presets through every engine is identical.

Output complete files only. No TODO, no ellipsis, no placeholder values.
```

**Verify**

```bash
cd backend && python ../scripts/check_data.py && python -m pytest -q -k "electrics or hydraulics or bom or subsidy or plan or simulator or golden or geo or kvk or soil or audit or zones or crop or weather or store or models"
```

---

## Pass 4: Gate state machine, explicit routes, `main.py`, end-to-end flows

**Files to create:** `backend/app/deps.py`, `backend/app/gates/{__init__,hashing,cascade,guard,submit}.py`, `backend/app/routers/{__init__,runner,health,stages,plan,simulator,gates,presets}.py`, `backend/app/main.py`, `backend/tests/{test_gate_cascade,test_gate_submit,test_api_contract,test_e2e_presets}.py`.

```text
Continue Khet-OS v1. Read docs/01, 02, 03, 04 and this playbook. Precedence: this prompt > 04 > 03 > 02 > 01. Passes 1 to 3 are green.

TASK: the gate engine, the explicit FastAPI routes, main.py, and full end-to-end tests. No Supabase, no stage_factory, no metaprogramming.

A. app/deps.py
- @dataclass Ctx(device_id: str, session_id: str, store, data, clock, settings). get_ctx(request) reads headers X-Device-Id and X-Session-Id, validates both with uuid.UUID(...) and normalises with str(); failure -> KhetError(400, "SESSION_HEADERS_MISSING", bilingual, field="headers") (audit P0-14). store, data (get_bundle()), settings and Clock(settings.khet_today) come from request.app.state. ctx.settings carries llm_base_url, llm_api_key, llm_model.

B. app/gates/
1. hashing.py (audit P0-4 / O10): FLOAT_DP = 4, COORD_DP = 6, canonical_json and sha256_of exactly as docs/02 section 2.3.1 (whole floats hash as ints). request_hash(req) = sha256_of(req.model_dump(mode="json", exclude={"locale", "preset_id"})). gate_hash(session, stage): for stages 1 to 5 the hash of session["_requests"][str(stage)] (the same dump that request_hash used); for stage 6 sha256_of([G1..G5 input_hash]). Stage 2's request is the SoilClassifyRequest (kvk/nearest is not gated and stores no request).
2. cascade.py: CASCADE table, downstream(stage, centroid_moved_km), normalize_locks, apply_stage_result exactly as docs/02 section 2.3.2.
3. guard.py: GateLockMiddleware as 02 section 2.3.3 with (audit P0-2) `if request.method != "POST": return await call_next(request)` as the first line, the same uuid validation as get_ctx, and PATH_STAGE for /v1/kvk/nearest 2, /v1/soil/classify 2, /v1/audit/retrofit 3, /v1/hydraulics/check 4, /v1/subsidy/match 5, /v1/plan/compile 6, /v1/simulator/profile 6, and /v1/gates/G<n>/submit n. Stage 1 and presets apply and copilot are not guarded.
4. submit.py: `required_checks(n, session)` exactly as 02 section 2.3.5, and `async def submit_gate(tx, gate_id, body, data, clock)`: (1) status must be awaiting_hitl or invalidated else 409 GATE_NOT_AWAITING; (2) if body.reconfirm and the status is invalidated: re-run the stage from session["_requests"][n] (async helper rerun_stage in routers/runner.py) and call apply_stage_result with the unchanged hash so the gate becomes awaiting_hitl with its checks kept, and use the stored checks instead of body.checks; (3) body.input_hash must equal gate_hash(session, n) else 409 GATE_STALE_INPUT; (4) validate_gate_payload(gate_id, body) from models/gates.py; (5) every key in required_checks(n, session) must be true else 422 GATE_CHECKS_INCOMPLETE with details {"missing": [...]}; (6) per-gate extra rules: G6 requires session plan.status == "compiled", evidence.dry_run_fault_test_passed == true (else GATE_CHECKS_INCOMPLETE with missing ["dry_run_fault_test_passed"]) and verification_mode electrician_signed, or preset_attested only when session.preset_id is set; G1: verification_mode on_site only if evidence.device_fix is within 150 m of plot.centroid (Haversine from engine.kvk) with accuracy_m <= 50, otherwise remote_attested; a requested remote_attested is always allowed; G2 to G5 default on_site; preset_attested allowed for every gate only when session.preset_id is set and the preset file exists; (7) set status passed, checks (the required keys true), evidence, verification_mode, verified_at = clock.now_iso(), rejected_reason None, normalize_locks; G6 sets plan.status = "commissioned"; (8) tx.touch(n). The deterministic stage criteria are already enforced by the engines (a rejected gate cannot be submitted), so submit does not re-run them.

C. app/routers/runner.py (the ONLY shared stage helper)
    async def execute_stage(tx, *, stage, req, engine, data, clock, gated=True, new_hash=None):
        tx.assert_unlocked(stage)
        tx.merge(req.session_patch(), keep_existing_on_none=False)
        if gated:
            tx.session["_requests"][str(stage)] = req.model_dump(mode="json")
        result = engine(req, tx.session, data, clock)
        if inspect.isawaitable(result):
            result = await result
        tx.merge(result.sections, keep_existing_on_none=True)
        if gated:
            h = new_hash if new_hash is not None else (request_hash(req) if stage < 6 else gate_hash(tx.session, 6))
            apply_stage_result(tx.session["gates"], stage, h, result.validation_ok, result.reject_code, result.centroid_moved_km)
        tx.touch(stage, clock.now_iso())
        return result
    async def run_stage(ctx, *, stage, req, engine, gated=True, creates_session=False) -> dict:
        async with ctx.store.locked(ctx.device_id, ctx.session_id, create=creates_session, locale=getattr(req, "locale", "en"), preset_id=getattr(req, "preset_id", None)) as tx:
            result = await execute_stage(tx, stage=stage, req=req, engine=engine, data=ctx.data, clock=ctx.clock, gated=gated)
        return build_envelope(tx, result.response_sections if result.response_sections is not None else result.sections)
    async def rerun_stage(tx, stage, data, clock): rebuild the request with the right model (PlotAnalyzeRequest, SoilClassifyRequest, AuditRetrofitRequest, HydraulicsRequest, SubsidyMatchRequest; stage 6 uses PlanCompileRequest()) from session["_requests"], run the engine, merge sections, apply_stage_result with the unchanged hash, touch.
In the session patch for stage 1, session locale and preset_id come from the request (set on creation only).

D. ROUTES: SIX explicit stage route functions in routers/stages.py (plot_analyze, kvk_nearest, soil_classify, audit_retrofit, hydraulics_check, subsidy_match), each a normal `async def ...(req: <Model>, ctx: Ctx = Depends(get_ctx))` decorated with @router.post("/plot/analyze") etc. on APIRouter(prefix="/v1") and each ending in `return await run_stage(...)`. kvk_nearest uses gated=False. routers/plan.py: POST /v1/plan/compile (stage 6): engine wrapper calls plan.compile_plan, returns sections {"plan": full PlanSection dump} and response_sections {"plan": response_view(...)}; SplitterError -> EngineResult(sections={}, validation_ok=False, reject_code="PLAN_SPLITTER_UNEVEN"); after building the envelope, if its gzip size exceeds 15360 bytes call round_plan_coords(plan, 5) on both the stored and response plan and append "PAYLOAD_TOO_LARGE" to plan.flags (audit/01 section 6.6.8). routers/simulator.py: POST /v1/simulator/profile returns {"plan": {"simulator_profile": ...}} from session plan.simulator_profile (rebuild with simulator.build_profile when missing); 409 PLAN_NOT_COMPILED when plan.zones is missing (R18). routers/gates.py: POST /v1/gates/{gate_id}/submit with gate_id constrained by pattern ^G[1-6]$ calling submit_gate inside store.locked(create=False); returns envelope with data GateSubmitData(gate, plan_status). routers/health.py: GET /v1/health -> HealthResponse(data_version, server_time). routers/presets.py: GET /v1/presets/{preset_id} (raw preset JSON, 404 PRESET_NOT_FOUND) and POST /v1/presets/{preset_id}/apply?stage={1..6} (audit O2):
    - Inside ONE store.locked(create=True, reset=True, locale=preset.locale, preset_id=preset_id) block, loop n = 1..stage: n=1 execute plot analyze; n=2 execute kvk nearest (gated=False), then set kvk_selected_id to nearest[0].kvk_id and execute soil classify (with that id); n=3 audit; n=4 hydraulics; n=5 subsidy; n=6 plan compile. After each stage n < stage submit gate G<n> via submit_gate with checks = {all required keys: true}, the gate's current input_hash, evidence (G2 {"kvk_selected_id": id}, G4 {"bucket_runs_l": runs}, G5 {"scheme_mode": "pmksy" or "informational"}, others {}), verification_mode "preset_attested". If a stage ends with validation_ok False stop and return what exists with stage_reached = n.
    - Response: the standard envelope whose data is a PresetApplyData holding every non-empty session section, with plan.simulator_profile removed, plus preset_id and stage_reached. The gzip size of the Stage 6 response must be < 15360 bytes for all three presets.

E. app/main.py (audit P0-2)
    def create_app(store=None, settings=None) -> FastAPI:
        settings = settings or load_settings()
        app = FastAPI(title="Khet-OS API", version="1.0.0")
        app.state.store = store or MemoryStore(); app.state.settings = settings
        app.add_exception_handler(KhetError, khet_error_handler)
        app.add_exception_handler(RequestValidationError, validation_error_handler)
        app.add_middleware(GateLockMiddleware)                      # inner
        app.add_middleware(CORSMiddleware, allow_origins=settings.allowed_origins,
            allow_methods=["GET", "POST", "OPTIONS"],
            allow_headers=["Content-Type", "X-Device-Id", "X-Session-Id"])   # added LAST = outermost
        include routers health, presets, stages, plan, simulator, gates (copilot is added in Pass 5)
        return app
    app = create_app()
The OPTIONS preflight must succeed without X-Device-Id and 409 responses from the guard must carry CORS headers.

F. TESTS (httpx.AsyncClient with ASGITransport(app=create_app(MemoryStore(), settings)) and respx for Open-Meteo; KHET_TODAY=2026-12-02)
- test_api_contract.py: CORS preflight OPTIONS returns 200 with allow headers; a 409 from the guard has access-control-allow-origin; bad uuid header gives 400 SESSION_HEADERS_MISSING; a 422 maps to the right code (budget_inr 500 -> AUDIT_BUDGET_ZERO, pump hp 2.3 -> AUDIT_PUMP_HP_INVALID, polygon with 3 positions -> PLOT_POLYGON_TOO_FEW_POINTS); health returns data_version; GET preset works and unknown gives 404.
- test_gate_cascade.py (T-G1): pass G1..G5 through the real endpoints, edit the polygon through /v1/plot/analyze and assert G4, G5, G6 are invalidated while G2 and G3 stay passed; /v1/hydraulics/check returns 409 GATE_UPSTREAM_LOCKED while G1 is not passed; a hash test proving request_hash changes for every non-locale field of every stage request model (iterate model_fields) and ignores locale and preset_id; centroid move > 5 km also invalidates G2; unchanged resubmission keeps a passed gate passed.
- test_gate_submit.py: stale hash 409 GATE_STALE_INPUT; incomplete checks 422 GATE_CHECKS_INCOMPLETE with the missing keys; unknown check key 422 GATE_CHECKS_UNKNOWN; evidence with a photo key, a data: URL or more than 1 KB 422 GATE_EVIDENCE_INVALID; preset_attested rejected for a non-preset session; G1 on_site with a device_fix 40 m away and accuracy 20, remote_attested otherwise; G6 needs dry_run_fault_test_passed and electrician_signed; reconfirm after an upstream change takes one call and keeps the checks; submitting a rejected gate gives GATE_NOT_AWAITING.
- test_e2e_presets.py: for each preset apply?stage=6: stage_reached 6; G1..G5 passed with verification_mode preset_attested; G6 awaiting_hitl; the golden numbers (Nashik gross 126800, subsidy 61875, net 64925, 3 zones, 7 BOM lines; Karnal gross 100400, subsidy 38160, 2 zones; Jalna 4 zones, deficit_pct about 32, KUSUM B); the response gzip < 15360 bytes; then POST /v1/simulator/profile, then submit G6 with all four checks, evidence {"dry_run_fault_test_passed": true}, verification_mode preset_attested -> passed, plan_status commissioned. apply?stage=1..5 for Preset A leaves gates before the target passed and the target awaiting_hitl. A manual non-preset walk of Preset A through all 12 endpoints in order (G1 remote_attested, G2..G5 on_site, G6 electrician_signed) ends commissioned with plan.confidence reduced.
- Also assert that data_version snapshot_hash(get_bundle()) is unchanged after the e2e tests.

Output complete files only. No TODO, no ellipsis, no placeholder values.
```

**Verify**

```bash
cd backend && python ../scripts/check_data.py && python -m pytest -q
```

---

## Pass 5: Isolated Field Co-Pilot

**Files to create:** `backend/app/copilot/{__init__,summary,firewall,llm,fallback}.py`, `backend/app/routers/copilot.py`, edit `backend/app/main.py`, `backend/tests/{test_copilot_firewall,test_copilot_route}.py`.

```text
Continue Khet-OS v1. Read docs/01 section 6.6.6, docs/02 section 4.3, docs/03 sections 1.12 and 2.4, docs/04 (B7, B12, O8, P1-11, P2-2) and this playbook. Precedence: this prompt > 04 > 03 > 02 > 01. Passes 1 to 4 are green.

TASK: the isolated bilingual Field Co-Pilot. Zero LLM math: the model only sees a verified JSON summary and its reply passes a digit-only numeric firewall.

1. copilot/summary.py: build_verified_summary(session, locale) as docs/02 section 4.3.1 (area, crop, hydraulics, bom names and quantities in the requested locale, reused names, subsidy figures, gate statuses, simulator thresholds, schedule_days 7, summary_hash). <= 4096 bytes serialized; shrink order: drop sku_ids, drop reused, shorten names to 40 chars, else KhetError(500, "COPILOT_SUMMARY_TOO_LARGE"). summary_hash = "sha256:" + hex digest of canonical JSON without the hash key. It reads plan.simulator_profile from the stored plan and works for phased plans.
2. copilot/firewall.py (digits only; audit O8, B12, P2-2): NO English or Hindi number-word lists. Number tokens are matched with the regex \d+(?:,\d{2,3})*(?:\.\d+)? so "1,26,800" is one token and "1,2,3" is three. Normalise with Decimal (strip commas, normalize) so 1.50 equals 1.5 and 126800 equals 1,26,800; a trailing % is ignored. allowed_numbers(summary) = every number found in any value or key of the summary (including digits inside names and sku_ids) except the summary_hash value. Any non-Latin Unicode decimal digit in a reply is an immediate leak ("non_latin_digit"). find_leaks(reply, allowed) returns the list of offending tokens. Document in the module docstring that the firewall bounds the set of numbers, not their meaning.
3. copilot/llm.py: SYSTEM_PROMPT from docs/02 section 4.3.3 (use only the JSON; never calculate, estimate, round, convert or invent a number; if absent reply exactly "I don't have that in your plan." or its Hindi equivalent when locale is hi; Latin digits only; at most 120 words; reply in the requested locale; no legal, financial or electrical-safety advice beyond the JSON). scrub(question) replaces any run of 10 or more digits (spaces, dashes and dots allowed between them) with "[removed]" and truncates to 400 chars. `async def ask_llm(base_url, api_key, model, summary_json, question, locale) -> str` posts to {base_url}/chat/completions with temperature 0.2, max_tokens 260, no tools, no memory, 8 s timeout (httpx.AsyncClient created per call), and raises ValueError("bad provider payload") for any malformed response instead of letting KeyError/IndexError/JSONDecodeError escape.
4. copilot/fallback.py: inr(n) Indian digit grouping, fallback_reply(summary, locale) exactly as docs/02 section 4.3.3 (English and Hindi templates built only from summary values, zone_count, zone_run_minutes, gross_inr, pmksy_subsidy_inr, net_payable_inr).
5. routers/copilot.py: POST /v1/copilot/ask with CopilotAsk. Order: read the session via ctx.store.read_session (device-bound); missing or plan.status not in (compiled, commissioned) -> KhetError(409, "COPILOT_NO_VERIFIED_SUMMARY"); rate limit via ctx.store.copilot_hit(limit=10) -> KhetError(429, "COPILOT_RATE_LIMITED", retryable=True); build the summary; if settings.llm_api_key is empty return the fallback with error "COPILOT_OFFLINE_FAQ"; else call ask_llm inside try/except Exception: httpx.HTTPError and asyncio.TimeoutError -> fallback with error "COPILOT_TIMEOUT"; any other exception (ValueError etc., audit P1-11) -> fallback with error "COPILOT_NUMERIC_LEAK_BLOCKED"; if find_leaks(reply, allowed_numbers(summary)) is non-empty -> fallback with COPILOT_NUMERIC_LEAK_BLOCKED; otherwise {"answer": reply, "source": "llm", "error": None, "summary_hash": ...}. Return CopilotAnswer (no envelope). This route is NOT gated.
6. Wire the router into app/main.py create_app (the middleware order from Pass 4 must stay: CORS added last).
7. Isolation rules to enforce with a test (import-graph test using ast): no module under app/engine imports app.copilot; app/copilot imports nothing from app.engine; ask_llm has no tools parameter; only summary_json and the scrubbed question are sent in the request body.

TESTS
- test_copilot_firewall.py (T-C1): a reply with "7 zones" or "₹1,30,000" against the Preset A summary is a leak and the route returns the templated fallback; a reply using only allowed numbers passes ("3 zones", "₹1,26,800", "164 minutes"); 1.50 equals 1.5; "1,2,3" is split; Devanagari digits leak; summary_hash digits are not allowed numbers; summary size <= 4096 bytes for Presets A, B, C in en and hi; every placeholder in copilot_faq is one of the 13 allowed names.
- test_copilot_route.py (respx mocks https://llm.test/v1/chat/completions): valid reply -> source llm; leaked number -> fallback COPILOT_NUMERIC_LEAK_BLOCKED; httpx timeout -> fallback COPILOT_TIMEOUT; malformed JSON provider payload -> fallback (no 500); no api key -> fallback COPILOT_OFFLINE_FAQ; the 11th call in an hour -> 429 COPILOT_RATE_LIMITED; before compile -> 409 COPILOT_NO_VERIFIED_SUMMARY; a question containing a 10-digit phone number reaches the mock with "[removed]"; Hindi locale uses the Hindi fallback.

Output complete files only. No TODO, no ellipsis, no placeholder values.
```

**Verify**

```bash
cd backend && python ../scripts/check_data.py && python -m pytest -q
```

---

## Pass 6: Frontend shell, landing, session plumbing, Stages 1 to 3

**Files to create** (all under `frontend/` unless noted): `package.json`, `tsconfig.json`, `next.config.ts`, `postcss.config.js`, `tailwind.config.ts`, `.env.example`, `scripts/sync-public.mjs`, `../scripts/make_icons.py`, `public/manifest.webmanifest` + `public/icons/*.png` (generated), `src/app/{layout.tsx,page.tsx,globals.css,sw.ts,offline/page.tsx,demo/page.tsx,stage/[n]/page.tsx}`, `src/lib/{ui,format,api,session,i18n,gates}.ts(x)`, `src/types/khet.ts`, `src/components/{icons,TopBar,PresetBar,LangToggle,PresetBanner,ProgressRail,StageShell,InputCard,ComputedCard,GateCard,GateCheckRow,Notice,StatusBadge,Stepper,PillGroup,KpiBlock,LeafletMap,MapPlot,KvkList,FieldWizard,Stage1,Stage2,Stage3}.tsx`.

```text
Continue Khet-OS v1. Read docs/UI.md completely and obey it as law ("Daylight Field-Manual & Hardware Ledger"), plus docs/01 sections 5, 6.1 to 6.3 and 9, docs/02 sections 3.1 and 3.2 (only the Serwist caching policy; the IndexedDB sync queue is CUT), docs/03 sections 1.5 to 1.7, and docs/04 (B10, B14, P0-12, P0-13, P2-5, P2-7). Precedence: this prompt > 04 > docs/UI.md for anything visual > 03 > 02 > 01. The backend (Passes 1 to 5) is complete and green; its response shapes are the models in docs/03 plus the preset apply endpoint.

TASK: the Next.js frontend shell and Stages 1 to 3. Persistence is localStorage only. There is no sync queue, no IndexedDB queue, no X-Client-Updated-At, no stale-write handling, no codegen. Offline behaviour for v1: the last verified session snapshot (and Stage 6 plan, cards, schedule, simulator profile) is read from localStorage; actions that need the server show code.OFFLINE_NO_RECOMPUTE.

HARD UI RULES (docs/UI.md section 1, restated): one daylight theme (no dark: classes, no prefers-color-scheme theming); canvas #F6F5F0, paper #FFFFFF, field green #155E3A, ink #1C1917, hard slate-900 borders, 1 px #D6D3CD card borders; corners rounded (4 px) or rounded-none, rounded-full ONLY for the 12 px amber dot; no gradients, no blur, no shadows, no animate-*, no libraries for icons (exactly five inline SVGs in icons.tsx), no web fonts, no text-xs (min text-sm), no sliders, no emoji, no toasts or modals for forms; every figure tabular-nums with Indian digit grouping and Latin digits; every interactive element min-h-[48px] min-w-[48px] with gap-3 spacing (ProgressRail uses gap-2); buttons use the btn recipes in lib/ui.ts; SaaS copy is banned; every string is an i18n key (fixed instrument labels in UI.md 11.3 excepted).

1. PACKAGE AND TOOLING (audit P0-12). package.json (name khet-os-frontend, private) with exact pins: next 15.1.6, react 19.0.0, react-dom 19.0.0, leaflet 1.9.4, @turf/area 7.2.0, @serwist/next 9.0.11, serwist 9.0.11; devDependencies: typescript 5.7.2, tailwindcss 3.4.17, postcss 8.4.49, autoprefixer 10.4.20, @types/react 19.0.2, @types/react-dom 19.0.2, @types/node 22.10.2, @types/leaflet 1.9.14. Scripts: "predev": "node scripts/sync-public.mjs", "prebuild": "node scripts/sync-public.mjs", "dev": "next dev", "build": "next build", "start": "next start", "typecheck": "tsc --noEmit". Run `npm install` once and commit package-lock.json (it must exist so later `npm ci` works). If an exact version does not resolve, use the nearest published version of the same major and keep it pinned.
- tsconfig.json: strict, "lib": ["dom","dom.iterable","esnext","webworker"], "types": ["@serwist/next/typings"], skipLibCheck true, paths "@/*" -> "./src/*", exclude ["node_modules","public/sw.js"].
- next.config.ts: @serwist/next withSerwistInit({swSrc: "src/app/sw.ts", swDest: "public/sw.js", disable: process.env.NODE_ENV === "development", additionalPrecacheEntries: [ /offline with revision crypto.randomUUID(), /data/crops.json, /data/kvk_directory.json, /data/catalog_and_rules.json, /data/i18n.en.json, /data/i18n.hi.json, the three /presets/*.json each with an md5 revision of the file in public/ ]}) wrapping { reactStrictMode: true, poweredByHeader: false, eslint: { ignoreDuringBuilds: true } }.
- tailwind.config.ts: copy docs/UI.md section 2 exactly. postcss.config.js with tailwindcss and autoprefixer. content ["./src/**/*.{ts,tsx}"].
- scripts/sync-public.mjs: copies ../public/data and ../public/presets into frontend/public/data and frontend/public/presets (mkdir -p, overwrite) and exits non-zero if the source is missing.
- ../scripts/make_icons.py (stdlib zlib and struct only, audit P2-5): writes frontend/public/icons/icon-192.png and icon-512.png (solid #155E3A squares with a white centred square) and frontend/public/manifest.webmanifest (name "Khet-OS", short_name "Khet-OS", start_url "/", display "standalone", background_color "#F6F5F0", theme_color "#155E3A", both icons). Run it and commit the outputs.
- .env.example: NEXT_PUBLIC_API_BASE=http://localhost:8000

2. SERVICE WORKER src/app/sw.ts (audit P0-13): import defaultCache from "@serwist/next/worker"; Serwist({precacheEntries: self.__SW_MANIFEST, skipWaiting: true, clientsClaim: true, navigationPreload: false, runtimeCaching: [ESRI tile rule (hostname server.arcgisonline.com and pathname containing /World_Imagery/): CacheFirst cacheName "esri-tiles-v1" with CacheableResponsePlugin({statuses:[200]}) and ExpirationPlugin({maxEntries: 60, maxAgeSeconds: 30*24*3600, purgeOnQuotaError: true}); GET /v1/health and /v1/presets/ NetworkFirst cacheName "api-get-v1" networkTimeoutSeconds 3; then ...defaultCache], fallbacks: {entries: [{url: "/offline", matcher: ({request}) => request.destination === "document"}]}}); serwist.addEventListeners(). There is NO POST handler in the service worker; api.ts handles offline itself. Register the SW from a tiny client component in layout.tsx with navigator.serviceWorker.register("/sw.js") inside useEffect when "serviceWorker" in navigator (no @serwist/window).

3. src/types/khet.ts (handwritten, audit O4): types for Locale, GateStatus, VerificationMode, GateState, ErrorBody, Envelope<T> {data, gates, stage_updated_at, server_time}, and every section the UI reads with the exact snake_case field names of docs/03 sections 1.5 to 1.10 (PlotSection, CropSection, WeatherSection, KvkSection with KvkItem, SoilSection with SamplingPlan, ResourcesSection with InventorySection, HydraulicsSection, SubsidySection with KusumSection, PlanCompiled with Zone, BomLine, ReusedItem, OptionalLine, MandiCard, ElectricianCard, ScheduleDay, IrrigationSlot, SimulatorProfile), plus request body types for the six stage endpoints, GateSubmitBody, PresetApplyResponse and CopilotAnswer. No `any`, no Record<string, unknown> for a section the UI reads.

4. src/lib
- format.ts: exactly docs/UI.md section 3.1.
- ui.ts: every class recipe from docs/UI.md sections 6, 7, 8 and 11 as exported constants (focus, btn, card, cardLabel, resultCard, kpi*, input, fieldLabel, fieldHint, fieldError, badge, badgeTone, tile/railTone, amberDot, notice/noticeTone, printCard, tearLine, cardHeadRow, cardTitle, skuCell, cardKV, sim* recipes). Copy them verbatim.
- i18n.ts: client-side loader fetching /data/i18n.{locale}.json (cached in memory; on failure fall back to the other cached locale or an empty map), exposing t(key, vars?) which reads from "strings" and substitutes {placeholders} by plain string replacement; an unknown key returns the key; plan_text and copilot_faq are exposed as getters. Locale persisted in localStorage "khet_locale" (default "en"); setLocale also sets document.documentElement.lang.
- api.ts: base = process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000". class ApiError {status, code, field, details}. post<T>(path, body) and get<T>(path) send X-Device-Id and X-Session-Id headers (uuid v4 from crypto.randomUUID when available, otherwise a getRandomValues-based generator; device id persisted in localStorage "khet_device_id", session id in "khet_session_id"). Non-2xx: parse the 03 error envelope and throw ApiError; a fetch TypeError throws ApiError(503, "OFFLINE_NO_RECOMPUTE"). Endpoint wrappers: analyzePlot, kvkNearest, soilClassify, auditRetrofit, hydraulicsCheck, subsidyMatch, compilePlan, simulatorProfile, submitGate(gateId, body), applyPreset(presetId, stage), copilotAsk (Pass 7 uses the last three), health.
- session.tsx: a SessionProvider (client) holding {locale, snapshot, activePresetId, online} and a useKhet() hook. snapshot = {session_id, preset_id, plot, crop, weather, soil, kvk, resources, hydraulics, subsidy, plan, gates, stage_updated_at, simProfile}. It persists the snapshot to localStorage "khet_snapshot_v1" after every change and restores it on mount. applyEnvelope(env) merges env.data sections (shallow merge per section; a null value never overwrites an existing non-null value, mirroring the server), replaces gates and stage_updated_at. callStage(fn) wraps an api call, sets loading, converts ApiError into state {error: code} and returns the envelope or null. resetSession() clears the snapshot, creates a new session id and clears activePresetId. online state from navigator.onLine and the online/offline events.
- gates.ts: requiredChecks(n, snapshot) mirroring docs/02 section 2.3.5 (display only), gateKeysForGate, and helpers to compute whether a stage is reachable (previous gate passed or a preset is active).

5. LAYOUT AND ROUTES (Next 15)
- app/layout.tsx: server component; <html lang="en"> (client effect updates it), body classes from UI.md 5.1, SessionProvider, TopBar, PresetBanner (when preset active), main with max-w-2xl mx-auto px-4 pb-24 pt-4 flex flex-col gap-4; metadata.manifest "/manifest.webmanifest"; the SW registration component.
- app/globals.css: tailwind layers, html text-size-adjust, reduced-motion rule, and the full A5 print CSS from docs/UI.md 11.2.
- app/page.tsx: client page. Plain ledger list (no hero): title, tagline, a primary Start planning button to /stage/1 (or Continue my plan when a snapshot exists), a New plan secondary button, and three cards for the presets each with an "Open at Stage 6" link to /demo?preset=<id>&stage=6. Pings GET /v1/health on mount and shows common.server_waking while it is pending longer than 2 s.
- app/offline/page.tsx: a plain page with common.offline_banner and a link to Stage 6 if a plan snapshot exists.
- app/demo/page.tsx: a client component using useSearchParams inside <Suspense>. It reads preset and stage, calls applyPreset, stores the result as the snapshot (activePresetId set) and router.replace(`/stage/${stage_reached}`). Shows common.server_waking text and any error via t("code."+code).
- app/stage/[n]/page.tsx: async server component (params is a Promise in Next 15: `const { n } = await params`) rendering a "use client" StageClient that maps 1 -> Stage1, 2 -> Stage2, 3 -> Stage3 (Pass 7 registers 4, 5 and 6) and calls notFound() for any other n.

6. COMPONENTS (follow docs/UI.md recipes literally)
- icons.tsx: exactly the five icons of UI.md section 4. Nothing else exported.
- TopBar, LangToggle, PresetBar (pills for the 3 presets with preset.pill.a/b/c, a divider, six StageJump pills; selected pill uses bg-slate-900 text-white; behaviour: a preset pill navigates to /demo?preset=<id>&stage=<current stage or 1>; a stage jump with an active preset navigates to /demo?preset=<active>&stage=<n>, without a preset it navigates to /stage/<n> only when reachable, otherwise it is disabled), PresetBanner (DEMO PRESET + Reset which calls resetSession and routes to /).
- ProgressRail (UI.md 7.1 with railTone, IconLock/IconCheck, amber dot, aria-labels), StageShell (title, ProgressRail, children blocks InputCard, ComputedCard, GateCard in that order, Back button), InputCard, ComputedCard (empty state line, Working... state, rejected state showing t("code."+rejected_reason), offline banner and the stale badge), GateCard + GateCheckRow (UI.md 7.4 behaviour for all six statuses; the primary submits via submitGate with the echoed input_hash; reconfirm one-tap on invalidated), Notice, StatusBadge, Stepper (step buttons "−" and "+", inputMode decimal), PillGroup (radio pills), KpiBlock (UI.md 6.3).
- FieldWizard.tsx: renders one field per screen with Back, Next and a Read aloud secondary button using window.speechSynthesis with lang hi-IN or en-IN (text-only button). Used by Stage 3 when resources.ui_mode is guided.
- LeafletMap.tsx ("use client"): RAW Leaflet inside useEffect with cleanup `return () => map.remove()`; props {mode: "draw" | "view", polygon?, pin?, zones?, points?, onChange?}. Tile layer https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x} with crossOrigin: true, maxZoom 19, keepBuffer 1 and the attribution string of docs/02 section 3.1 (attribution control always visible); zoomControl false (two 48 px +/- buttons outside the map); markers only via L.divIcon (never default PNG icons); map frame classes from UI.md 9.1; polygon stroke #155E3A 3 px fill opacity 0.15; zone polygons use the six UI.md zone colours with a bold Z1..Z6 divIcon label; sampling points as small numbered divIcons. mode "draw": tap to drop the pin first, then tap vertices (3 to 50), with Undo, Clear, Use my location (IconPin, Geolocation API, stores accuracy_m) and Move pin to centre (button shown when PLOT_PIN_OUTSIDE_POLYGON; the centre is computed on the server side via the polygon centroid returned by the last analysis or, before that, the mean of vertices as a labelled preview). MapPlot.tsx is the "use client" wrapper that loads LeafletMap with next/dynamic({ ssr: false }) so Leaflet never enters the initial chunk; import "leaflet/dist/leaflet.css" only inside LeafletMap.
- KvkList.tsx per UI.md 9.2 (ledger rows, kvk.distance, kvk.approximate badge, Call and Directions btn.tile using tel_uri and geo_uri, Call hidden when phone is null with kvk.phone_missing, radio pill to select).

7. STAGE SCREENS
- Stage1.tsx: InputCard with MapPlot, a turf preview area (lazy import of @turf/area only after the polygon has 3+ vertices; shown as KPI with the `preview` badge and code.OFFLINE_AREA_PREVIEW when offline), state select (field.state, shown prominently with common.state_checked when validation_flags contains BORDER_STATE_AMBIGUOUS), crop PillGroup (crop.*), sowing date input (field "sowing_date"), optional bigha override stepper. Calculate -> analyzePlot with body {locale, preset_id (when preset), pin, polygon (closed ring [lng,lat]), state_code, bigha_state_code, district_code, ha_per_bigha_override, crop_id, sowing_date}. ComputedCard per UI.md 7.3 stage 1 (hero area_ha with fmtHa, acres, bigha with plot.factor_used, days_after_sowing, kc_today, net_irrigation_need_7d_mm, Notice for estimated weather when weather.source is climatology_fallback). GateCard G1: on confirm try navigator.geolocation.getCurrentPosition (5 s timeout) and send evidence.device_fix {lat, lng, accuracy_m} when available; show gate.mode.* from the returned gate; a reduced-confidence warn notice when remote_attested. Forms prefill from the snapshot sections when present (so a preset session shows its values).
- Stage2.tsx: on mount (G1 passed) call kvkNearest; KvkList + select; map in "view" mode with the sampling points; protocol list soil.protocol.1..6; soil mode PillGroup (soil.mode.*); SHC inputs (six steppers/inputs with ranges from docs/01 section 6.2.1 and the date) or the provisional banner for baseline mode; sample_status pills (sample.*); Calculate -> soilClassify with kvk_selected_id. Computed: hero nearest distance_km, class badges (class.*), composites and points per composite, advisory flags as warn Notices (code.<FLAG>), soil.provisional_banner. Gate G2 keys depend on mode.
- Stage3.tsx: smartphone comfort PillGroup first; when low call setLocale("hi") once and use FieldWizard (one field per screen), otherwise show all fields. Fields: budget stepper, network pills, spare phone yes/no and its two fields, pump yes/no + type, hp (steps of 0.5), starter, age, mainline yes/no + diameter pills (32,40,50,63,75,90,110), length, material, filter yes/no, sump, existing drip, existing sprinkler, optional nameplate photo kept ONLY in localStorage as a downscaled data URL under key khet_photo_<kind> (never sent to the server). Calculate -> auditRetrofit. Computed: hero budget_inr_per_ha (₹/ha), band badge, gateway badge, per-asset reuse badges (reuse.*), retrofit_flags as Notices. Gate G3 keys from requiredChecks.
- Each screen uses t() only; any missing string must be added to BOTH i18n files (Hindi short, plain, human-style) and noted in the PR text.

8. NEVER do arithmetic on server values in the browser (no dividing minutes, no summing money). Only Intl formatting and the labelled turf preview.

Output complete files only. No TODO, no ellipsis, no placeholder values.
```

**Verify**

```bash
cd frontend && npm install && npm run typecheck && npm run build
```

---

## Pass 7: Stages 4 to 6, simulator, cards, Co-Pilot, anti-slop and budget audits

**Files to create/edit** (under `frontend/`): `src/components/{BucketTest,BomTable,HandoverCards,SimulatorPanel,CopilotDrawer,ZoneMap,Stage4,Stage5,Stage6}.tsx`, `src/lib/sim/{engine.ts,useSimulator.ts,engine.test.ts}`, `src/lib/preview/turf.test.ts`, edit `src/app/stage/[n]/StageClient` mapping, `src/components/TopBar.tsx` (Help button), `package.json` (scripts and vitest), `scripts/check-ui.mjs`, `scripts/check-budget.mjs`, `vitest.config.ts`.

```text
Continue Khet-OS v1. Read docs/UI.md completely and obey it as law, plus docs/01 sections 6.4 to 6.6, docs/02 section 4.2 (simulator reducer), docs/03 sections 1.8 to 1.12, and docs/04 (B14, P0-12, P2-3). Precedence: this prompt > 04 > docs/UI.md for visuals > 03 > 02 > 01. Passes 1 to 6 are green. The same HARD UI RULES as Pass 6 apply to every file (no dark:, gradients, blur, shadows, rounded-lg+, animate-*, text-xs on screen, sliders, icon libraries, web fonts, Framer Motion, WebGL, chart libraries; 48 px targets; tabular-nums; Indian grouping; Latin digits; i18n keys only).

TASK: finish Stages 4, 5 and 6 and the two audit scripts. No browser arithmetic on server values.

1. Stage4.tsx (UI.md 7.3 and 9.4)
- Inputs: water_source PillGroup (water.*), pump block: when resources.inventory.pump.present is true show the pump HP as read-only text from Stage 3, else show planned_pump_hp stepper and planned_pump_type pills with hyd.use_planned_pump; pipe_diameter pills, pipe_material pills, distance stepper, power_source pills, power_hours stepper (0.5 steps) and a native time input for power_start_local (default "06:00"), irrigation_method pills (default crop.recommended_method), container PillGroup (10, 15, 20, 30, 40, 60, 100, 200).
- BucketTest.tsx (UI.md 9.4): a 15 to 0 integer countdown in text-8xl tabular-nums with NO animation; Start button; at 0 beep (WebAudio oscillator, 0.3 s) and navigator.vibrate(300), the digits turn text-trip and hyd.stop_flow is shown as text; litres stepper with step 0.5; Save run; saved runs in a ruled table (font-mono tabular-nums), 2 to 3 runs allowed, a Remove last run secondary button. No median or LPH is shown until the server returns it.
- Calculate -> hydraulicsCheck with HydraulicsRequest fields (bucket_runs_l from saved runs; deficit_resolution, planned_area_ha not sent unless chosen). Computed card: hero q_lph (LPH), KPIs velocity m/s + class badge, hf_per_100m + class badge, zone_count, zone_area_ha, zone_run_minutes, total_run_minutes, water_sufficiency badge (suff.*), deficit_pct; flags as Notices (HYD_FRICTION_MARGINAL, HYD_VELOCITY_EXCESSIVE, HYD_FRICTION_HIGH, HYD_ZONES_EXCESSIVE, HYD_DIESEL_HOURS_MISSING). When the gate comes back rejected with HYD_WATER_DEFICIT the numbers are still shown (the server returns them) and a deficit_resolution PillGroup (deficit.*) appears; choosing one and pressing Calculate again resubmits. When reduce_area is chosen show the new planned_area_ha from the response. Rejected bucket codes show only the error line.
- GateCard G4 keys: bucket_test_physically_done, pipe_measurements_confirmed, power_hours_confirmed; evidence {"bucket_runs_l": [...]}.

2. Stage5.tsx (UI.md 10)
- Inputs: total_landholding_ha stepper (default blank = plot area), dealer_quote_inr input (optional), subsidy_pursued yes/no, four docs_ready checkboxes (field.doc.*), bis_marks_verified yes/no, upsize_mainline yes/no (only when hydraulics.flags includes HYD_FRICTION_MARGINAL; forced and read-only note when HYD_FRICTION_HIGH), phase_zone_ids checkbox rows Z1..Zk (sub.phase), shown always but highlighted with a warn Notice when the last result has affordable = false (SUB_NOT_AFFORDABLE). Calculate -> subsidyMatch.
- Computed: the three-up ledger exactly as UI.md section 10 (Gross ink, Subsidy text-warn, Net text-field hero), sub.rate line, not_subsidised amount when > 0, price_basis badge, affordability badge, seed notice common.indicative once. Separate PM-KUSUM card (sub.kusum): component, eligible_hp_for_cfa HP, indicative_cfa_inr, note in the active locale, and sub.keep_pump for Component C. SUB_BIS_NOT_VERIFIED and SUB_DOCS_INCOMPLETE show the numbers plus an error Notice with the missing document list derived from docs_ready.
- GateCard G5: keys per requiredChecks (empty list in informational mode, with the gate.confirm button enabled); evidence {"scheme_mode": ...}.

3. Stage6.tsx (UI.md 11)
- Auto-call compilePlan on first mount when G5 is passed and no plan exists; a Compile plan secondary button recompiles. When G5 is not passed show the locked hint. After compile and on every later visit fetch the simulator profile once with simulatorProfile and cache it in the snapshot (localStorage) so the simulator works offline; if none is cached and offline show sim.unavailable.
- Blocks in this order inside the 4-block stack: ComputedCard (hero delta_line_count + gross_inr, KPIs zone_count, rated_current_a A, dry_run_threshold_a A, flags as Notices: PLAN_BUDGET_EXCEEDED with a link plan.back_to_stage5, PLAN_PHASE_ONE_ONLY, PLAN_BOM_EMPTY success text, DEFICIT_IRRIGATION, SCHEDULE_SCALED, confidence reduced notice), then inside it: ZoneMap (LeafletMap view mode with zones, lazy-loaded) and the zone rows (min-h-[56px] ledger rows "Z1 · V1 · 0.50 ha · 164 min · 06:00" with values straight from plan.zones / irrigation_schedule), BomTable (three tables per UI.md 11.1: delta with PMKSY badge text, reused "do not buy" with bg-field-soft header, optional extras with warn header and plan.not_counted), the 7-day schedule as a ledger list (day, date, owner label plan.owner.*, title and tasks in the active locale), HandoverCards, SimulatorPanel, then GateCard G6 (rows 3 to 6 tagged with the Electrician badge; a verification mode PillGroup: electrician_signed, plus preset_attested only when a preset is active; the primary is enabled only when the simulator reported dry_run_fault_test_passed; evidence {"dry_run_fault_test_passed": true}). On pass show the plan.commissioned badge.
- HandoverCards.tsx: Mandi and Electrician cards exactly per UI.md 11.2 (printCard, tearLine, KV ledger, BOM table with BIS and bis_standard_ref, hand-drawn checkbox boxes with inline-block h-4 w-4 border-2, safety line in a border-4 box). Both languages always present; order follows the locale. Wrap in <div className="print-area">; cards carry classes card-mandi and card-electrician. Buttons: Print (sets document.body.dataset.print to mandi, electrician or both, calls window.print(), clears it in onafterprint; if window.print is missing show code.CARD_PRINT_UNSUPPORTED) and Share on WhatsApp (navigator.share with a plain-text rendering of the Mandi card, fallback to a wa.me link with the same text).
- SimulatorPanel.tsx and lib/sim: implement docs/02 section 4.2 exactly (engine.ts pure reducer, useSimulator.ts with the 1 Hz timer and a 1x/5x speed toggle; reducer advances one simulated second per tick) and render with the UI.md 11.3 structure: bg-slate-950 font-mono panel, KHET-ESP32-SIM-01 header, role="alert" bilingual banner (t("sim.dry_run_banner")), Current (A) and Flow (LPH) readouts at 1 Hz with fmtAmp and fmtLph, relay badge text RELAY CLOSED / RELAY TRIPPED, zone/valve, PUMP ON/OFF, TRIP < threshold A, Start, Stop, Next zone, speed, the single red 64 px Inject Dry-Run Fault button (enabled only while running), Reset (disabled with the sim.cooldown text while cooldown_left_s > 0), the log pre, the sim.test_done line with IconCheck when dry_run_fault_test_passed, and the sim.logic_note warn Notice. The panel does no engineering arithmetic.
- CopilotDrawer.tsx (UI.md 11.4): opened from a Help button added to TopBar (help.open); full-screen opaque sheet, Close button; before the plan is compiled only copilot.read_only; messages as ledger rows with a font-mono "source: llm|fallback" line and summary_hash truncated to 16 chars; input + Ask calls copilotAsk with the active locale; when the call fails with OFFLINE_NO_RECOMPUTE or the browser is offline answer from the active locale's copilot_faq: pick the item whose keywords appear in the question (lowercased substring match, first match wins, else the first item) and fill {placeholders} by plain string replacement from the cached plan, subsidy, hydraulics and simulator profile (values formatted with the lib/format helpers; no arithmetic), show copilot.faq_offline; map COPILOT_RATE_LIMITED, COPILOT_NO_VERIFIED_SUMMARY etc. through t("code.<CODE>").

4. Register Stage4, Stage5 and Stage6 in the stage/[n] StageClient mapping.

5. TESTS (vitest 2.1.8 devDependency; vitest.config.ts with environment "node"; scripts "test": "vitest run")
- src/lib/sim/engine.test.ts (T-SIM1 TypeScript half): reads ../../../../backend/tests/golden/sim_dry_run.json; builds initialState, start, inject_dry_run, then ticks until tripped; asserts the trip happens at the oracle trip_tick (5) with relay "open", pump_state "off", fault "DRY_RUN", banner true; Reset is ignored while cooldown_left_s > 0 and works after 10 ticks; dry_run_fault_test_passed becomes true on reset.
- src/lib/preview/turf.test.ts (T-A2): reads backend/tests/golden/area_nashik.json and asserts the @turf/area result differs from the pyproj area_m2 by at most 0.8% (audit P0-10).

6. scripts/check-ui.mjs (docs/UI.md section 14, Node ESM, no dependencies): walk frontend/src (.ts, .tsx, .css) and fail with a list of file:line when any line matches
   bg-gradient|from-\[|to-\[|from-(purple|indigo|violet|fuchsia|pink)|dark:|prefers-color-scheme|backdrop-blur|bg-opacity|shadow-(md|lg|xl|2xl)|rounded-(lg|xl|2xl|3xl)|text-xs|animate-|framer-motion|lucide|react-icons|fontawesome|next/font|<input[^>]*type="range"
   (exceptions: text-xs inside the @media print block of globals.css; prefers-reduced-motion is allowed because it is not prefers-color-scheme). Also fail if src/components/icons.tsx exports more than five names, if rounded-full appears anywhere except in the amberDot recipe in lib/ui.ts, or if a <button>, <a> or <label> element's className contains min-h-[ with a number below 48 (badges excepted). Print "check-ui: OK" on success.
7. scripts/check-budget.mjs (audit P0-12 / B14, Node ESM, gzip via node:zlib): after `next build`, sum the gzip size of the JS files listed in .next/build-manifest.json under rootMainFiles and polyfillFiles plus the entry files of "/page" (and the layout chunks) in .next/app-build-manifest.json. Print the KB. Warn when above 120 KB (target) and FAIL above 170 KB (hard limit). Also fail if any frontend/public/data/*.json is above 25 KB gzip or any frontend/public/presets/*.json above 15 KB gzip. Fail if leaflet or @turf/area is imported anywhere outside LeafletMap.tsx, MapPlot.tsx and the turf preview helper.
8. package.json scripts: "lint": "node scripts/check-ui.mjs && tsc --noEmit", "test": "vitest run", "check:budget": "node scripts/check-budget.mjs".

9. Final sweep: grep the whole frontend for TODO and placeholder text and remove them; confirm the app works with the backend running (uvicorn app.main:app) by opening /demo?preset=nashik_onion_1_5ha&stage=6, /demo?preset=karnal_wheat_3_2ha&stage=6 and /demo?preset=jalna_tomato_0_8ha&stage=6 and describe in your reply what each shows (do not change golden values). Document in README.md the offline test: npm run build, npm start, open Stage 6 once online, set the browser offline, reload, confirm cards, schedule and simulator render.

Output complete files only. No TODO, no ellipsis, no placeholder values.
```

**Verify**

```bash
cd frontend && npm install && npm run build && node scripts/check-ui.mjs && npm run lint && npm test && node scripts/check-budget.mjs
```

---

## Final acceptance (run once after Pass 7)

```bash
python scripts/check_data.py
cd backend && python -m pytest -q && cd ..
cd frontend && npm run build && npm run lint && npm test && node scripts/check-budget.mjs
```

Manual exhibition checklist (5 minutes):

1. Start the API (`cd backend && uvicorn app.main:app`), then the PWA (`cd frontend && npm run dev`).
2. Open `/demo?preset=nashik_onion_1_5ha&stage=6`: 3 zones, 7 BOM lines, gross ₹1,26,800, subsidy ₹61,875, net ₹64,925, rated 7.63 A, cut-off 4.96 A.
3. Press Start, then Inject Dry-Run Fault: after 5 simulated seconds the relay trips, the red bilingual banner shows, and Reset unlocks after 10 s.
4. Print the Mandi card (A5, both languages) and the Electrician card.
5. Open `/demo?preset=karnal_wheat_3_2ha&stage=6` (Hindi-first, 2 zones, gross ₹1,00,400) and `/demo?preset=jalna_tomato_0_8ha&stage=4` (deficit path: pick a resolution, Calculate, then continue).
6. Switch the browser offline and reload Stage 6: cards, schedule and simulator still render; the Co-Pilot answers from the offline FAQ.

End of docs/COPILOT_PROMPTS.md
