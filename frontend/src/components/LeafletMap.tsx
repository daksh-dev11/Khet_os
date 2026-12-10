"use client";
import "leaflet/dist/leaflet.css";
import { useEffect, useRef, useState } from "react";
import L from "leaflet";
import { btn } from "@/lib/ui";
import { t } from "@/lib/i18n";
import { IconPin } from "./icons";

export interface LeafletMapProps { mode:"draw"|"view"; polygon?:{type:"Polygon";coordinates:number[][][]}; pin?:{lat:number;lng:number}; zones?:Array<{zone_id:string;polygon:{coordinates:number[][][]}}>; points?:Array<{geometry:{coordinates:number[]};properties:{sequence:number}}> ; onChange?: (polygon:number[][],pin:{lat:number;lng:number,accuracy_m:number|null})=>void }
export function LeafletMap({mode,polygon,pin,zones,points,onChange}:LeafletMapProps) {
  const ref=useRef<HTMLDivElement|null>(null); const mapRef=useRef<L.Map|null>(null);
  const [ring,setRing]=useState<number[][]>(polygon?.coordinates[0]?.slice(0,-1).map(p=>[p[1],p[0]])??[]);
  const [currentPin,setCurrentPin]=useState<{lat:number;lng:number}|null>(pin??null);
  useEffect(()=>{
    if(!ref.current) return;
    const map=L.map(ref.current,{zoomControl:false,attributionControl:true,preferCanvas:true}).setView(pin?[pin.lat,pin.lng]:[20,78],13);
    mapRef.current=map;
    L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",{crossOrigin:true,maxZoom:19,keepBuffer:1,attribution:"Tiles © Esri — Source: Esri, i-cubed, USDA, USGS, AEX, GeoEye, Getmapping, Aerogrid, IGN, IGP, UPR-EGP, and the GIS User Community"}).addTo(map);
    map.on("click",(event:L.LeafletMouseEvent)=>{
      if(mode!=="draw") return;
      if(!currentPin){setCurrentPin(event.latlng);onChange?.(ring,{lat:event.latlng.lat,lng:event.latlng.lng,accuracy_m:null});}
      else { const next=[...ring,[event.latlng.lat,event.latlng.lng]]; setRing(next);onChange?.(next,{lat:currentPin.lat,lng:currentPin.lng,accuracy_m:null}); }
    });
    if(polygon) L.polygon(polygon.coordinates[0].map(p=>[p[1],p[0]] as [number,number]),{stroke:true,color:"#155E3A",weight:3,fillColor:"#155E3A",fillOpacity:0.15}).addTo(map);
    if(zones) zones.forEach((zone,index)=>{const color=["#155E3A","#B45309","#0F172A","#0E7490","#7C2D12","#4D7C0F"][index%6];const coords=zone.polygon.coordinates[0].map(p=>[p[1],p[0]] as [number,number]);const poly=L.polygon(coords,{stroke:true,color,weight:3,fillColor:color,fillOpacity:0.25}).addTo(map);const center=poly.getBounds().getCenter();L.marker(center,{icon:L.divIcon({className:"",html:`<span class="bg-paper border border-slate-900 px-1 font-bold">Z${index+1}</span>`})}).addTo(map);});
    if(points) points.forEach(point=>L.marker([point.geometry.coordinates[1],point.geometry.coordinates[0]],{icon:L.divIcon({className:"",html:`<span class="flex h-8 w-8 items-center justify-center border-2 border-slate-900 bg-paper text-sm font-bold">${point.properties.sequence}</span>`})}).addTo(map));
    if(currentPin) L.marker([currentPin.lat,currentPin.lng],{icon:L.divIcon({className:"",html:'<span class="block h-4 w-4 rounded-full bg-warn"></span>'})}).addTo(map);
    return ()=>{map.remove();mapRef.current=null;};
  },[polygon,mode,pin,zones,points]);
  function undo(){const next=ring.slice(0,-1);setRing(next);if(currentPin)onChange?.(next,{...currentPin,accuracy_m:null});}
  function clear(){setRing([]);setCurrentPin(null);onChange?.([],{lat:pin?.lat??0,lng:pin?.lng??0,accuracy_m:null});}
  function locate(){navigator.geolocation?.getCurrentPosition((position)=>{const value={lat:position.coords.latitude,lng:position.coords.longitude};setCurrentPin(value);onChange?.(ring,{...value,accuracy_m:position.coords.accuracy});},()=>{}, {timeout:5000});}
  return <div className="flex flex-col gap-3"><div ref={ref} className="border-2 border-slate-900 rounded h-[360px] w-full"/><div className="grid grid-cols-2 gap-3">
    {mode==="draw"&&<><button className={btn.secondary} onClick={locate}><IconPin/> {t("plot.use_location")}</button><button className={btn.secondary} onClick={undo}>{t("plot.undo")}</button><button className={btn.secondary} onClick={clear}>{t("plot.clear")}</button><button className={btn.secondary} onClick={()=>mapRef.current?.zoomIn()}>+</button><button className={btn.secondary} onClick={()=>mapRef.current?.zoomOut()}>-</button></>}
  </div></div>;
}
