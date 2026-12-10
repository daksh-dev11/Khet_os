import fs from "node:fs";
import path from "node:path";
import zlib from "node:zlib";

const root=process.cwd();
const next=path.join(root,".next");
const gzip=(file)=>zlib.gzipSync(fs.readFileSync(file)).length;
function collect(){
 const files=new Set();
 const build=JSON.parse(fs.readFileSync(path.join(next,"build-manifest.json"),"utf8"));
 for(const rel of [...(build.rootMainFiles??[]),...(build.polyfillFiles??[])])files.add(path.join(next,rel));
 const app=JSON.parse(fs.readFileSync(path.join(next,"app-build-manifest.json"),"utf8"));
 for(const route of ["/page","/layout"]){
  for(const rel of app.pages?.[route]??[])if(rel.endsWith(".js"))files.add(path.join(next,rel));
 }
 return [...files].filter(fs.existsSync);
}
let bytes=0;
for(const file of collect())bytes+=gzip(file);
const kb=bytes/1024;
console.log(`Initial JS gzip: ${kb.toFixed(1)} KB`);
if(kb>120)console.warn(`Warning: above 120 KB target`);
if(kb>170){console.error("FAIL: above 170 KB hard limit");process.exit(1);}

for(const [rel,limit] of [["public/data",25],["public/presets",15]]){
 const dir=path.join(root,rel);
 if(!fs.existsSync(dir))continue;
 for(const file of fs.readdirSync(dir).filter(name=>name.endsWith(".json"))){
  const full=path.join(dir,file);const size=gzip(full)/1024;
  if(size>limit){console.error(`FAIL: ${rel}/${file} gzip ${size.toFixed(1)} KB exceeds ${limit} KB`);process.exit(1);}
 }
}
for(const rel of fs.readdirSync(path.join(root,"src"),{recursive:true})){
 if(typeof rel!=="string"||!/\.(ts|tsx)$/.test(rel))continue;
 const full=path.join(root,"src",rel);const text=fs.readFileSync(full,"utf8");
 const relative=path.relative(root,full).replaceAll("\\","/");
 const allowed=/LeafletMap\.tsx$|MapPlot\.tsx$|preview\/.*turf/.test(relative);
 if(!allowed&&(/from ["']leaflet["']/.test(text)||/from ["']@turf\/area["']/.test(text)||/import\(["']leaflet["']\)/.test(text)||/import\(["']@turf\/area["']\)/.test(text))){
  console.error(`FAIL: leaflet or turf imported outside allowed file: ${rel}`);process.exit(1);
 }
}
