"use client";
import { Stage1 } from "@/components/Stage1";
import { Stage2 } from "@/components/Stage2";
import { Stage3 } from "@/components/Stage3";
export function StageClient({n}:{n:number}) {
 if(n===1)return <Stage1/>; if(n===2)return <Stage2/>; return <Stage3/>;
}
