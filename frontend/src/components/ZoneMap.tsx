"use client";
import dynamic from "next/dynamic";
import type { Zone } from "@/types/khet";
const LeafletMap=dynamic(()=>import("./LeafletMap").then(module=>module.LeafletMap),{ssr:false});
export function ZoneMap({zones,polygon}:{zones:Zone[];polygon?:{type:"Polygon";coordinates:number[][][]}}) {
 return <LeafletMap mode="view" polygon={polygon} zones={zones.map(zone=>({zone_id:zone.zone_id,polygon:zone.polygon}))}/>;
}
