import type { Snapshot } from "./session";

export function requiredChecks(n: number, snapshot: Snapshot): string[] {
  const mode = snapshot.soil?.mode;
  const subsidy = snapshot.subsidy;
  const resources = snapshot.resources;
  const checks: Record<number,string[]> = {
    1:["boundary_matches_field","crop_and_sowing_confirmed","area_reasonable_confirmed"],
    2: mode === "district_baseline"
      ? ["kvk_reviewed","sampling_guide_understood","provisional_acknowledged"]
      : ["kvk_reviewed","sampling_guide_understood","soil_values_copied_from_card"],
    3:[
      "inventory_physically_seen",
      ...(resources?.inventory.pump.present ? ["pump_nameplate_read"] : []),
      ...(resources?.inventory.mainline.present ? ["pipe_measured"] : []),
      ...(resources?.has_spare_android ? ["spare_phone_tested"] : []),
    ],
    4:["bucket_test_physically_done","pipe_measurements_confirmed","power_hours_confirmed"],
    5: subsidy?.subsidy_pursued === false ? [] : ["dealer_quote_obtained","bis_marks_verified","net_payable_accepted"],
    6:["handover_cards_shared","earthing_verified","ct_sensor_and_relay_installed","live_cutoff_test_done"],
  };
  return checks[n] ?? [];
}
export function gateKeysForGate(n:number) { return requiredChecks(n, {} as Snapshot); }
export function isStageReachable(n:number, snapshot:Snapshot):boolean {
  if (snapshot.preset_id) return true;
  if (n === 1) return true;
  return snapshot.gates[`G${n-1}`]?.status === "passed";
}
