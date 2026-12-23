"use client";
import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { Stage1 } from "@/components/Stage1";
import { Stage2 } from "@/components/Stage2";
import { Stage3 } from "@/components/Stage3";
import { Stage4 } from "@/components/Stage4";
import { Stage5 } from "@/components/Stage5";
import { Stage6 } from "@/components/Stage6";
import { isStageReachable } from "@/lib/gates";
import { useKhet } from "@/lib/session";
export function StageClient({n}:{n:number}) {
 const {snapshot,loading,ready}=useKhet();const router=useRouter();const reachable=isStageReachable(n,snapshot);
 useEffect(()=>{if(ready&&!loading&&!reachable)router.replace(`/stage/${Math.max(1,n-1)}`);},[n,ready,loading,reachable,router]);
 if(ready&&!loading&&!reachable)return null;
 if(n===1)return <Stage1/>; if(n===2)return <Stage2/>; if(n===3)return <Stage3/>; if(n===4)return <Stage4/>; if(n===5)return <Stage5/>; return <Stage6/>;
}
