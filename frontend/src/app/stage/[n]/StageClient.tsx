"use client";
import { Stage1 } from "@/components/Stage1";
import { Stage2 } from "@/components/Stage2";
import { Stage3 } from "@/components/Stage3";
import { Stage4 } from "@/components/Stage4";
import { Stage5 } from "@/components/Stage5";
import { Stage6 } from "@/components/Stage6";
export function StageClient({n}:{n:number}) {
 if(n===1)return <Stage1/>; if(n===2)return <Stage2/>; if(n===3)return <Stage3/>; if(n===4)return <Stage4/>; if(n===5)return <Stage5/>; return <Stage6/>;
}
