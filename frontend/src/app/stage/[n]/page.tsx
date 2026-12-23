import { notFound } from "next/navigation";
import { StageClient } from "./StageClient";
export default async function StagePage({params}:{params:Promise<{n:string}>}) {
 const {n}=await params;
 if(!["1","2","3","4","5","6"].includes(n)) notFound();
 return <StageClient n={Number(n)}/>;
}
