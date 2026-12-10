import turfArea from "@turf/area";

export function previewAreaHa(ring:number[][]):number|null {
  if(ring.length<3)return null;
  const closed=[...ring.map(point=>[point[1],point[0]]),[ring[0][1],ring[0][0]]];
  return turfArea({type:"Polygon",coordinates:[closed]})/10000;
}
