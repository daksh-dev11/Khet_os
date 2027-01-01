"use client";
import { useEffect, useReducer } from "react";
import type { SimulatorProfile } from "@/types/khet";
import { initialState,reducer,type SimAction } from "./engine";

export function useSimulator(profile:SimulatorProfile|null){
  const [state,dispatch]=useReducer((s:any,a:SimAction)=>reducer(s,a,profile),profile,initialState);
  useEffect(()=>{
    if(!state.running&&state.cooldown_left_s<=0)return;
    const id=setInterval(()=>dispatch({type:"TICK"}),1000);
    return ()=>clearInterval(id);
  },[state.running,state.cooldown_left_s>0,state.speed]);
  return {state,dispatch};
}
