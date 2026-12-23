export type Locale = "en" | "hi";
export type Rating3 = "low" | "medium" | "high";
export type VelocityClass = "ok" | "high" | "excessive";
export type FrictionClass = "ok" | "marginal" | "high";
export type PriceBasis = "dealer_quote" | "catalog_estimate";
export type GateStatus = "locked" | "active" | "awaiting_hitl" | "passed" | "rejected" | "invalidated";
export type VerificationMode = "on_site" | "remote_attested" | "preset_attested" | "electrician_signed";

export interface GateState {
  gate_id: "G1" | "G2" | "G3" | "G4" | "G5" | "G6";
  stage: number;
  status: GateStatus;
  verification_mode: VerificationMode | null;
  checks: Record<string, boolean>;
  evidence: Record<string, unknown>;
  input_hash: string | null;
  verified_at: string | null;
  rejected_reason: string | null;
}
export interface ErrorBody {
  error: { code: string; message_en: string; message_hi: string; field: string | null; retryable: boolean; details?: Record<string, unknown> };
}
export interface Envelope<T> {
  data: T;
  gates: Record<string, GateState>;
  stage_updated_at: Record<string, string>;
  server_time: string;
}

export interface PlotSection {
  pin: { lat: number; lng: number; accuracy_m: number | null };
  polygon: { type: "Polygon"; coordinates: number[][][] };
  area_m2: number; area_ha: number; area_acres: number; area_bigha: number;
  ha_per_bigha_used: number; bigha_basis: string; area_source: string;
  centroid: { lat: number; lng: number }; state_code: string; bigha_state_code: string;
  district_code: string; ha_per_bigha_override: number | null; validation_flags: string[];
}
export interface CropSection {
  crop_id: string; sowing_date: string; days_after_sowing: number; growth_stage: string;
  kc_today: number; total_cycle_days: number; recommended_method: string;
}
export interface WeatherSection {
  source: string; fetched_at: string | null;
  daily: Array<{ date: string; precip_mm: number; et0_mm: number }>;
  rain_7d_mm: number; effective_rain_7d_mm: number; et0_7d_mm: number;
  net_irrigation_need_7d_mm: number;
}
export interface KvkItem {
  kvk_id: string; name: string; host_institution: string | null; district: string;
  distance_km: number; phone: string | null; soil_testing_lab: boolean;
  coord_precision: string; tel_uri: string | null; geo_uri: string;
}
export interface SamplingPlan {
  composite_samples: number; points_per_composite: number; depth_cm: number;
  points: { type: "FeatureCollection"; features: Array<{ type: "Feature"; geometry: { type: "Point"; coordinates: number[] }; properties: { composite_id: string; sequence: number } }> };
}
export interface KvkSection { nearest: KvkItem[]; kvk_selected_id: string | null; flags: string[] }
export interface SoilSection {
  mode: string; confidence: string; sample_status: string; district_code: string | null;
  baseline_source: string | null; shc_issue_date: string | null; n_kg_ha: number;
  p_kg_ha: number; k_kg_ha: number; ph: number; ec_ds_m: number; oc_pct: number;
  n_class: Rating3; p_class: Rating3; k_class: Rating3; ph_class: Rating3; ec_class: Rating3;
  oc_class: Rating3; advisory_flags: string[]; sampling_plan: SamplingPlan | null;
}
export interface InventorySection {
  pump: { present: boolean; pump_type: string | null; hp: number | null; starter_type: string | null; age_years: number; reuse_status: string; starter_reuse_status: string };
  mainline: { present: boolean; diameter_mm: number | null; length_m: number | null; material: string | null; reuse_status: string };
  filter: { present: boolean; reuse_status: string };
  sump_tank_l: number; existing_drip_ha: number; existing_sprinkler_ha: number;
}
export interface InventoryInput {
  pump: { present: boolean; pump_type: string | null; hp: number | null; starter_type: string | null; age_years: number };
  mainline: { present: boolean; diameter_mm: number | null; length_m: number | null; material: string | null };
  filter: { present: boolean };
  sump_tank_l: number; existing_drip_ha: number; existing_sprinkler_ha: number;
}
export interface ResourcesSection {
  budget_inr: number; budget_inr_per_ha: number; budget_band: string; smartphone_comfort: string;
  ui_mode: string; network_type: string; has_spare_android: boolean;
  spare_android: { android_version: number; ram_gb: number } | null; gateway_qualified: boolean;
  inventory: InventorySection; retrofit_flags: string[];
}
export interface HydraulicsSection {
  q_lph: number; velocity_m_s: number; velocity_class: VelocityClass; hf_per_100m: number;
  friction_class: FrictionClass; zone_count: number; zone_area_ha: number;
  zone_run_minutes: number; total_run_minutes: number; water_sufficiency: string;
  deficit_pct: number; planned_area_ha: number; deficit_resolution: string | null;
  flags: string[]; [key: string]: unknown;
}
export interface KusumSection {
  component: string | null; eligible: boolean; eligible_hp_for_cfa: number | null;
  indicative_cfa_inr: number | null; reason: string | null; note: string; note_hi: string;
}
export interface SubsidySection {
  gross_inr: number; pmksy_subsidy_inr: number; net_payable_inr: number; affordable: boolean;
  subsidy_rate_pct: number; subsidy_area_ha: number; not_subsidised_inr: number;
  price_basis: PriceBasis; scheme_mode: string; kusum: KusumSection; flags: string[];
  [key: string]: unknown;
}
export interface BomLine { sku_id: string; name_en: string; name_hi: string; unit: string; required_qty: number; reused_qty: number; delta_qty: number; reuse_status: string; unit_price_inr: number; line_total_inr: number; pmksy_eligible: boolean; bis_required: boolean; bis_standard_ref: string | null; zone_ids: string[] }
export interface ReusedItem { sku_id: string; name_en: string; name_hi: string; reused_qty: number; reuse_status: string }
export interface OptionalLine { sku_id: string; name_en: string; name_hi: string; unit_price_inr: number; counted_in_gross: false }
export interface Zone { zone_id: string; valve_id: string; area_ha: number; zone_area_ha: number; run_minutes: number; start_time_local: string; polygon: { type: "Polygon"; coordinates: number[][][] } }
export interface ScheduleDay { day: number; date: string; owner: string; title_en: string; title_hi: string; tasks: Array<{en:string;hi:string}> }
export interface IrrigationSlot { zone_id: string; start_time_local: string; run_minutes: number }
export interface BilingualText { en: string; hi: string }
export interface MandiCard { issued_on: string; crop_id: string; crop_name_en: string; crop_name_hi: string; area_ha: number; area_acres: number; zone_count: number; zone_area_ha: number; delta_line_count: number; gross_inr: number; price_basis: PriceBasis; reused_do_not_sell: BilingualText[]; docs_required: BilingualText[]; bis_note: BilingualText; disclaimer: BilingualText }
export interface ElectricianCard { pump_type: string|null; starter_type: string; electrician_check_flag: boolean; rated_current_a: number; dry_run_threshold_a: number; overcurrent_threshold_a: number; wiring_steps: Array<{step:number;text:BilingualText}>; safety_line: BilingualText }
export interface SimulatorProfile {
  basis: string; rated_current_a: number; dry_run_threshold_a: number; overcurrent_threshold_a: number;
  dry_run_confirm_s: number; dry_run_sim_current_a: number; series: Array<{ tick: number; zone_id: string; valve_id: string; current_a: number; flow_lph: number }>;
}
export interface SimulatorProfileResponse {
  profile_basis: "electric"|"equivalent_electric_demo"; rated_current_a: number;
  dry_run_threshold_a: number; overcurrent_threshold_a: number; dry_run_confirm_s: number;
  dry_run_sim_current_a: number; expected_flow_lph: number; dry_flow_threshold_lph: number;
  cooldown_s: number; series_len: number; current_a_series: number[]; flow_lph_series: number[];
  voltage_v_series: number[]; soil_moisture_pct_series: number[]; dry_current_a_series: number[];
  dry_flow_lph_series: number[]; zones: Array<{zone_id:string;valve_id:string;run_minutes:number}>;
}
export interface TelemetryLatestResponse {
  current_a: number;
  flow_lph: number;
  voltage_v: number;
  soil_moisture_pct: number;
  valve_id: string | null;
  source: string;
  fault: "dry_run" | "overcurrent" | null;
  received_at: string;
}
export interface PlanCompiled {
  status: string; confidence: string; zone_count: number; zones: Zone[]; delta_bom: BomLine[];
  reused_items: ReusedItem[]; optional_lines: OptionalLine[]; gross_inr: number;
  flags: string[]; mandi_card: MandiCard; electrician_card: ElectricianCard;
  schedule_7d: ScheduleDay[]; irrigation_schedule: IrrigationSlot[];
  simulator_profile: SimulatorProfileResponse | null; [key: string]: unknown;
}

export interface PlotAnalyzeRequest { locale: Locale; preset_id?: string; pin: {lat:number;lng:number;accuracy_m:number|null}; polygon:{type:"Polygon";coordinates:number[][][]}; state_code:string|null; bigha_state_code:string|null; district_code:string|null; ha_per_bigha_override:number|null; crop_id:string; sowing_date:string }
export interface KvkNearestRequest { kvk_selected_id?: string }
export interface SoilClassifyRequest { mode:string; sample_status:string; n_kg_ha?:number|null; p_kg_ha?:number|null; k_kg_ha?:number|null; ph?:number|null; ec_ds_m?:number|null; oc_pct?:number|null; shc_issue_date?:string|null; district_code?:string|null; kvk_selected_id?:string|null }
export interface AuditRetrofitRequest { budget_inr:number; smartphone_comfort:string; network_type:string; has_spare_android:boolean; spare_android:{android_version:number;ram_gb:number}|null; inventory: InventoryInput }
export interface HydraulicsRequest { water_source:string; pump_hp?:number|null; planned_pump_hp?:number|null; planned_pump_type?:string|null; pipe_diameter_mm:number; pipe_material:string; distance_m:number; power_source:string; power_start_local:string; power_hours_per_day?:number|null; container_capacity_l:number; bucket_runs_l:number[]; irrigation_method:string|null; planned_area_ha?:number|null; deficit_resolution?:string|null; design_et0_mm_day_seed?:number|null }
export interface SubsidyMatchRequest { total_landholding_ha:number|null; dealer_quote_inr:number|null; subsidy_pursued:boolean; docs_ready:{land_record:boolean;id_proof:boolean;bank_passbook:boolean;dealer_quote:boolean}; bis_marks_verified:boolean; phase_zone_ids:string[]; upsize_mainline:boolean }
export interface PlanCompileRequest { [key:string]: never }
export interface GateSubmitBody { input_hash:string; checks:Record<string,boolean>; evidence:Record<string,unknown>; verification_mode:VerificationMode|null; reconfirm:boolean }
export interface PresetApplyResponse extends Envelope<{plot:Record<string,unknown>|null;crop:Record<string,unknown>|null;weather:Record<string,unknown>|null;soil:Record<string,unknown>|null;kvk:Record<string,unknown>|null;resources:Record<string,unknown>|null;hydraulics:Record<string,unknown>|null;subsidy:Record<string,unknown>|null;plan:Record<string,unknown>|null}> { preset_id:string; stage_reached:number }
export interface CopilotAnswer { answer:string; source:"llm"| "fallback"; error:string|null; summary_hash:string }
