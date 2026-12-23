import { describe, expect, it } from "vitest";
import type { Snapshot } from "./session";
import { requiredChecks } from "./gates";

function makeSnapshot(overrides: Partial<Snapshot> = {}): Snapshot {
  return {
    session_id: "test",
    preset_id: null,
    plot: null,
    crop: null,
    weather: null,
    soil: null,
    kvk: null,
    resources: null,
    hydraulics: null,
    subsidy: null,
    plan: null,
    gates: {},
    stage_updated_at: null,
    simProfile: null,
    ...overrides,
  };
}

describe("required gate checks", () => {
  it("only requires Stage 3 checks for inventory that is present", () => {
    expect(requiredChecks(3, makeSnapshot())).toEqual(["inventory_physically_seen"]);
    expect(requiredChecks(3, makeSnapshot({
      resources: {
        budget_inr: 0,
        budget_inr_per_ha: 0,
        budget_band: "",
        smartphone_comfort: "",
        ui_mode: "",
        network_type: "",
        has_spare_android: true,
        spare_android: null,
        gateway_qualified: false,
        inventory: {
          pump: { present: true, pump_type: null, hp: null, starter_type: null, age_years: 0, reuse_status: "", starter_reuse_status: "" },
          mainline: { present: true, diameter_mm: null, length_m: null, material: null, reuse_status: "" },
          filter: { present: false, reuse_status: "" },
          sump_tank_l: 0,
          existing_drip_ha: 0,
          existing_sprinkler_ha: 0,
        },
        retrofit_flags: [],
      },
    }))).toEqual([
      "inventory_physically_seen",
      "pump_nameplate_read",
      "pipe_measured",
      "spare_phone_tested",
    ]);
  });

  it("uses subsidy_pursued, not scheme_mode, for Stage 5 checks", () => {
    const subsidy = {
      gross_inr: 0,
      pmksy_subsidy_inr: 0,
      net_payable_inr: 0,
      affordable: false,
      subsidy_rate_pct: 0,
      subsidy_area_ha: 0,
      not_subsidised_inr: 0,
      price_basis: "catalog_estimate" as const,
      scheme_mode: "informational",
      kusum: {
        component: null,
        eligible: false,
        eligible_hp_for_cfa: null,
        indicative_cfa_inr: null,
        reason: null,
        note: "",
        note_hi: "",
      },
      flags: [],
      subsidy_pursued: false,
    };

    expect(requiredChecks(5, makeSnapshot({ subsidy }))).toEqual([]);
    expect(requiredChecks(5, makeSnapshot({
      subsidy: { ...subsidy, subsidy_pursued: true },
    }))).toEqual(["dealer_quote_obtained", "bis_marks_verified", "net_payable_accepted"]);
  });
});
