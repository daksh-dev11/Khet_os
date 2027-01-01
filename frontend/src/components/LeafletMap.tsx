"use client";
import "leaflet/dist/leaflet.css";
import { useEffect, useRef, useState } from "react";
import L from "leaflet";
import { btn } from "@/lib/ui";
import { t } from "@/lib/i18n";
import { IconPin } from "./icons";

type MapPin={lat:number;lng:number;accuracy_m:number|null};
export interface LeafletMapProps { mode:"draw"|"view"; polygon?:{type:"Polygon";coordinates:number[][][]}; pin?:{lat:number;lng:number}; zones?:Array<{zone_id:string;polygon:{coordinates:number[][][]}}>; points?:Array<{geometry:{coordinates:number[]};properties:{sequence:number}}> ; onChange?: (polygon:number[][],pin:MapPin|null)=>void }
export function LeafletMap({mode,polygon,pin,zones,points,onChange}:LeafletMapProps) {
  const ref=useRef<HTMLDivElement|null>(null); const mapRef=useRef<L.Map|null>(null);
  const cornerLayerRef=useRef<L.LayerGroup|null>(null);const detailLayerRef=useRef<L.LayerGroup|null>(null);const pinLayerRef=useRef<L.LayerGroup|null>(null);
  const propsRef=useRef({mode,polygon,pin,zones,points,onChange});
  propsRef.current={mode,polygon,pin,zones,points,onChange};
  const initialRing=polygon?.coordinates[0]?.slice(0,-1).map(p=>[p[1],p[0]])??[];
  const [ring,setRing]=useState<number[][]>(initialRing);
  const ringRef=useRef(ring);ringRef.current=ring;
  const initialPin=pin?{...pin,accuracy_m:null}:null;
  const [currentPin,setCurrentPin]=useState<MapPin|null>(initialPin);
  const currentPinRef=useRef(currentPin);currentPinRef.current=currentPin;

  useEffect(()=>{
    if(!ref.current)return;
    const initial=propsRef.current;
    const map=L.map(ref.current,{zoomControl:false,attributionControl:true,preferCanvas:true}).setView(initial.pin?[initial.pin.lat,initial.pin.lng]:[20,78],13);
    mapRef.current=map;
    L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",{crossOrigin:true,maxNativeZoom:18,maxZoom:21,keepBuffer:1,attribution:"Tiles © Esri — Source: Esri, i-cubed, USDA, USGS, AEX, GeoEye, Getmapping, Aerogrid, IGN, IGP, UPR-EGP, and the GIS User Community"}).addTo(map);
    cornerLayerRef.current=L.layerGroup().addTo(map);
    detailLayerRef.current=L.layerGroup().addTo(map);
    pinLayerRef.current=L.layerGroup().addTo(map);
    map.on("click",(event:L.LeafletMouseEvent)=>{
      const current=propsRef.current;
      if(current.mode!=="draw")return;
      if(!currentPinRef.current){
        const selectedPin={lat:event.latlng.lat,lng:event.latlng.lng,accuracy_m:null};
        currentPinRef.current=selectedPin;setCurrentPin(selectedPin);
        current.onChange?.(ringRef.current,selectedPin);
        return;
      }
      const next=[...ringRef.current,[event.latlng.lat,event.latlng.lng]];
      ringRef.current=next;setRing(next);
      current.onChange?.(next,currentPinRef.current);
    });
    return ()=>{map.remove();mapRef.current=null;cornerLayerRef.current=null;detailLayerRef.current=null;pinLayerRef.current=null;};
  },[]);

  useEffect(()=>{
    if(!pin)return;
    const next={...pin,accuracy_m:null};
    currentPinRef.current=next;setCurrentPin(next);
  },[pin?.lat,pin?.lng]);

  useEffect(()=>{
    if(!polygon)return;
    const next=polygon.coordinates[0]?.slice(0,-1).map(p=>[p[1],p[0]])??[];
    ringRef.current=next;setRing(next);
    if(mode==="draw"&&mapRef.current&&next.length>=3){
      const bounds=L.latLngBounds(next.map(p=>[p[0],p[1]] as [number,number]));
      if(bounds.isValid())mapRef.current.fitBounds(bounds,{padding:[24,24],maxZoom:18});
    }
  },[polygon,mode]);

  useEffect(()=>{
    const layer=detailLayerRef.current;
    if(!layer)return;
    layer.clearLayers();
    const fitCoords:Array<[number,number]>=[];
    if(mode==="view"&&polygon){
      const polyCoords=polygon.coordinates[0].map(p=>[p[1],p[0]] as [number,number]);
      L.polygon(polyCoords,{stroke:true,color:"#155E3A",weight:3,fillColor:"#155E3A",fillOpacity:0.15}).addTo(layer);
      fitCoords.push(...polyCoords);
    }
    if(zones)zones.forEach((zone,index)=>{
      const color=["#155E3A","#B45309","#0F172A","#0E7490","#7C2D12","#4D7C0F"][index%6];
      const coords=zone.polygon.coordinates[0].map(p=>[p[1],p[0]] as [number,number]);
      const poly=L.polygon(coords,{stroke:true,color,weight:3,fillColor:color,fillOpacity:0.25}).addTo(layer);
      const center=poly.getBounds().getCenter();
      L.marker(center,{icon:L.divIcon({className:"",html:`<span class="bg-paper border border-slate-900 px-1 font-bold">Z${index+1}</span>`}),bubblingMouseEvents:false}).addTo(layer);
      fitCoords.push(...coords);
    });
    if(points)points.forEach(point=>L.marker([point.geometry.coordinates[1],point.geometry.coordinates[0]],{icon:L.divIcon({className:"",html:`<span class="flex h-8 w-8 items-center justify-center border-2 border-slate-900 bg-paper text-sm font-bold">${point.properties.sequence}</span>`}),bubblingMouseEvents:false}).addTo(layer));
    if(mode==="view"&&mapRef.current&&fitCoords.length>0){
      const bounds=L.latLngBounds(fitCoords);
      if(bounds.isValid())mapRef.current.fitBounds(bounds,{padding:[24,24],maxZoom:18});
    }
  },[mode,polygon,zones,points]);

  useEffect(()=>{
    const layer=cornerLayerRef.current;
    if(!layer)return;
    layer.clearLayers();
    if(mode!=="draw")return;
    const coordinates=ring.map(([lat,lng])=>[lat,lng] as [number,number]);
    if(ring.length>=3)L.polygon(coordinates,{stroke:true,color:"#155E3A",weight:3,fillColor:"#155E3A",fillOpacity:0.15}).addTo(layer);
    else if(ring.length===2)L.polyline(coordinates,{color:"#155E3A",weight:3}).addTo(layer);
    ring.forEach((corner,index)=>{
      const marker=L.marker(corner as [number,number],{draggable:true,bubblingMouseEvents:false,icon:L.divIcon({className:"",html:`<span class="flex h-8 w-8 items-center justify-center border-2 border-slate-900 bg-paper text-sm font-bold">${index+1}</span>`,iconSize:[32,32],iconAnchor:[16,16]})});
      marker.on("dragend",()=>{
        const point=marker.getLatLng();
        const next=ringRef.current.map((value,cornerIndex)=>cornerIndex===index?[point.lat,point.lng]:value);
        ringRef.current=next;setRing(next);
        const selectedPin=currentPinRef.current;
        if(selectedPin)propsRef.current.onChange?.(next,selectedPin);
      });
      marker.addTo(layer);
    });
  },[ring,mode]);

  useEffect(()=>{
    const layer=pinLayerRef.current;
    if(!layer)return;
    layer.clearLayers();
    if(currentPin)L.marker([currentPin.lat,currentPin.lng],{icon:L.divIcon({className:"",html:'<span class="block h-4 w-4 bg-warn"></span>'}),bubblingMouseEvents:false}).addTo(layer);
  },[currentPin]);

  function undo(){const next=ringRef.current.slice(0,-1);ringRef.current=next;setRing(next);if(currentPinRef.current)propsRef.current.onChange?.(next,currentPinRef.current);}
  function clear(){ringRef.current=[];setRing([]);currentPinRef.current=null;setCurrentPin(null);propsRef.current.onChange?.([],null);}
  function locate(){navigator.geolocation?.getCurrentPosition((position)=>{const value={lat:position.coords.latitude,lng:position.coords.longitude,accuracy_m:position.coords.accuracy};currentPinRef.current=value;setCurrentPin(value);propsRef.current.onChange?.(ringRef.current,value);},()=>{}, {timeout:5000});}
  return <div className="flex flex-col gap-3"><div ref={ref} className="border-2 border-slate-900 rounded h-[360px] w-full"/><div className="grid grid-cols-2 gap-3">
    {mode==="draw"&&<><button type="button" className={btn.secondary} onClick={locate}><IconPin/> {t("plot.use_location")}</button><button type="button" className={btn.secondary} onClick={undo}>{t("plot.undo")}</button><button type="button" className={btn.secondary} onClick={clear}>{t("plot.reset_corners")}</button><button type="button" className={btn.secondary} onClick={()=>mapRef.current?.zoomIn()}>+</button><button type="button" className={btn.secondary} onClick={()=>mapRef.current?.zoomOut()}>-</button></>}
  </div></div>;
}
