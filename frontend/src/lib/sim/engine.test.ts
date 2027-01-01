import { readFileSync } from "node:fs";
import path from "node:path";
import { describe,it,expect } from "vitest";
import { initialState,reducer } from "./engine";
import type { SimulatorProfile } from "@/types/khet";

describe("T-SIM1",()=>{
 it("trips dry run at the oracle tick and resets after cooldown",()=>{
  const golden=JSON.parse(readFileSync(path.resolve(process.cwd(),"../backend/tests/golden/sim_dry_run.json"),"utf8"));
  const profile=golden.profile;
  const simulatorProfile:SimulatorProfile={
   basis:profile.profile_basis,rated_current_a:profile.rated_current_a,dry_run_sim_current_a:profile.dry_run_sim_current_a,dry_run_threshold_a:profile.dry_run_threshold_a,
   overcurrent_threshold_a:profile.overcurrent_threshold_a,dry_run_confirm_s:profile.dry_run_confirm_s,
   series:profile.zones.map((zone:{zone_id:string;valve_id:string},index:number)=>({tick:index,zone_id:zone.zone_id,valve_id:zone.valve_id,current_a:profile.current_a_series[index]??profile.rated_current_a,flow_lph:profile.flow_lph_series[index]??profile.expected_flow_lph}))
  };
  let state=initialState(simulatorProfile);
  state=reducer(state,{type:"START"},simulatorProfile);
  state=reducer(state,{type:"INJECT_DRY_RUN"},simulatorProfile);
  let ticks=0;
  while(state.relay==="closed"&&ticks<20){state=reducer(state,{type:"TICK"},simulatorProfile);ticks++;}
  expect(ticks).toBe(golden.oracle.trip_tick);
  expect(state.relay).toBe(golden.oracle.relay);
  expect(state.pump_state).toBe(golden.oracle.pump_state);
  expect(state.fault).toBe(golden.oracle.fault);
  expect(state.banner).toBe(true);
  state=reducer(state,{type:"RESET"},simulatorProfile);
  expect(state.cooldown_left_s).toBe(10);
  for(let i=0;i<10;i++)state=reducer(state,{type:"TICK"},simulatorProfile);
  state=reducer(state,{type:"RESET"},simulatorProfile);
  expect(state.dry_run_fault_test_passed).toBe(true);
 });

 it("does not mark dry_run_fault_test_passed on RESET when relay is still closed",()=>{
  const profile:SimulatorProfile={
   basis:"derived",rated_current_a:7.2,dry_run_sim_current_a:3.1,dry_run_threshold_a:3.5,
   overcurrent_threshold_a:10.5,dry_run_confirm_s:5,
   series:[{tick:0,zone_id:"Z1",valve_id:"V1",current_a:7.2,flow_lph:1200}]
  };
  let state=initialState(profile);
  state=reducer(state,{type:"START"},profile);
  state=reducer(state,{type:"RESET"},profile);
  expect(state.relay).toBe("closed");
  expect(state.dry_run_fault_test_passed).toBe(false);
 });

 it("uses profile.dry_run_sim_current_a during DRY_RUN ticks",()=>{
  const profile:SimulatorProfile={
   basis:"derived",rated_current_a:7.2,dry_run_sim_current_a:3.1,dry_run_threshold_a:3.5,
   overcurrent_threshold_a:10.5,dry_run_confirm_s:5,
   series:[{tick:0,zone_id:"Z1",valve_id:"V1",current_a:7.2,flow_lph:1200}]
  };
  let state=initialState(profile);
  state=reducer(state,{type:"START"},profile);
  state=reducer(state,{type:"INJECT_DRY_RUN"},profile);
  state=reducer(state,{type:"TICK"},profile);
  expect(state.current_a).toBe(3.1);
 });
});
