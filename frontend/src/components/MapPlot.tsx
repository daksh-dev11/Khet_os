"use client";
import dynamic from "next/dynamic";
import type { LeafletMapProps } from "./LeafletMap";
const LeafletMap=dynamic(()=>import("./LeafletMap").then(module=>module.LeafletMap),{ssr:false});
export function MapPlot(props:LeafletMapProps){return <LeafletMap {...props}/>}
