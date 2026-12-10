import { readFileSync } from "node:fs";
import path from "node:path";
import { describe,it,expect } from "vitest";
import turfArea from "@turf/area";

describe("T-A2",()=>{
 it("keeps the browser preview within 0.8 percent of the geodesic area",()=>{
  const golden=JSON.parse(readFileSync(path.resolve(process.cwd(),"../backend/tests/golden/area_nashik.json"),"utf8"));
  const turf=turfArea(golden.polygon);
  expect(Math.abs(turf-golden.area_m2)/golden.area_m2).toBeLessThanOrEqual(0.008);
 });
});
