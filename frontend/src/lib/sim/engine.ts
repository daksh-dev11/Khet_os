import type { SimulatorProfile } from "@/types/khet";

export interface SimState {
  running:boolean;
  speed:1|5;
  tick:number;
  relay:"closed"|"open";
  pump_state:"on"|"off";
  fault:"NONE"|"DRY_RUN";
  banner:boolean;
  dry_run_seconds:number;
  cooldown_left_s:number;
  dry_run_fault_test_passed:boolean;
  current_a:number;
  flow_lph:number;
  zone_id:string;
  valve_id:string;
  log:string[];
}
export type SimAction={type:"START"}|{type:"STOP"}|{type:"NEXT_ZONE"}|{type:"SET_SPEED";speed:1|5}|{type:"INJECT_DRY_RUN"}|{type:"TICK"}|{type:"RESET"};

export function initialState(profile:SimulatorProfile|null):SimState {
  const first=profile?.series[0];
  return {running:false,speed:1,tick:0,relay:"closed",pump_state:"off",fault:"NONE",banner:false,dry_run_seconds:0,cooldown_left_s:0,dry_run_fault_test_passed:false,current_a:first?.current_a??0,flow_lph:first?.flow_lph??0,zone_id:first?.zone_id??"Z1",valve_id:first?.valve_id??"V1",log:[]};
}
export function reducer(state:SimState,action:SimAction,profile:SimulatorProfile|null):SimState {
  if(action.type==="START"){
    if(state.running)return state;
    return {...state,running:true,pump_state:"on",relay:"closed",fault:"NONE",banner:false,log:[...state.log,"pump: START"]};
  }
  if(action.type==="STOP")return {...state,running:false,pump_state:"off",relay:"closed",fault:"NONE",banner:false,log:[...state.log,"pump: STOP"]};
  if(action.type==="NEXT_ZONE"){
    const zones=profile?.series.length?Array.from(new Map(profile.series.map(item=>[item.zone_id,item])).values()):[];
    const index=zones.findIndex(item=>item.zone_id===state.zone_id);
    const next=zones[(index+1)%Math.max(zones.length,1)];
    if(!next)return state;
    return {...state,zone_id:next.zone_id,valve_id:next.valve_id,log:[...state.log,`${next.zone_id}/${next.valve_id}: selected`]};
  }
  if(action.type==="SET_SPEED")return {...state,speed:action.speed};
  if(action.type==="INJECT_DRY_RUN"){
    if(!state.running||state.cooldown_left_s>0)return state;
    return {...state,fault:"DRY_RUN",banner:false,dry_run_seconds:0,pump_state:"on",relay:"closed",log:[...state.log,"inject: DRY_RUN"]};
  }
  if(action.type==="RESET"){
    if(state.cooldown_left_s>0)return state;
    return {...state,running:false,pump_state:"off",relay:"closed",fault:"NONE",banner:false,dry_run_seconds:0,current_a:0,flow_lph:0,cooldown_left_s:10,dry_run_fault_test_passed:state.relay==="open"?true:state.dry_run_fault_test_passed,log:[...state.log,"reset: test done"]};
  }
  if(action.type==="TICK"){
    if(!state.running){
      if(state.cooldown_left_s>0)return {...state,cooldown_left_s:Math.max(0,state.cooldown_left_s-1)};
      return state;
    }
    let next={...state,tick:state.tick+1};
    if(next.cooldown_left_s>0)next.cooldown_left_s=Math.max(0,next.cooldown_left_s-1);
    const series=profile?.series??[];
    if(series.length){
      const item=series[next.tick%series.length];
      next.current_a=item.current_a;
      next.flow_lph=item.flow_lph;
      next.zone_id=item.zone_id; next.valve_id=item.valve_id;
    }
    if(next.fault==="DRY_RUN"){
      next.dry_run_seconds+=1;
      next.current_a=profile?.dry_run_sim_current_a??next.current_a;
      next.flow_lph=115;
      const confirmSeconds=profile?.dry_run_confirm_s??5;
      if(next.dry_run_seconds>=confirmSeconds){
        next.relay="open";next.pump_state="off";next.banner=true;
      }
    }
    return next;
  }
  return state;
}
