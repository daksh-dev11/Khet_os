import fs from "node:fs";
import path from "node:path";

const root=process.cwd();
const sourceRoot=path.join(root,"src");
const offenders=[];
const regex=/bg-gradient|from-\[|to-\[|from-(purple|indigo|violet|fuchsia|pink)|dark:|prefers-color-scheme|backdrop-blur|bg-opacity|shadow-(md|lg|xl|2xl)|rounded-(lg|xl|2xl|3xl)|text-xs|animate-|framer-motion|lucide|react-icons|fontawesome|next\/font|<input[^>]*type=["']range["']/i;

function walk(dir){
 for(const entry of fs.readdirSync(dir,{withFileTypes:true})){
  const full=path.join(dir,entry.name);
  if(entry.isDirectory())walk(full);
  else if(/\.(ts|tsx|css)$/.test(entry.name)){
   const text=fs.readFileSync(full,"utf8");
   text.split(/\r?\n/).forEach((line,index)=>{
    let allowed=false;
    if(full.endsWith("globals.css")&&/@media print/.test(text.slice(0,text.split(/\r?\n/).slice(0,index+1).join("\n").length)))allowed=true;
    if(!allowed&&regex.test(line)&&!(full.endsWith("globals.css")&&line.includes("text-xs")&&/@media print/.test(text)))offenders.push(`${path.relative(root,full)}:${index+1}:${line.trim()}`);
   });
  }
 }
}
walk(sourceRoot);

function scanRoundedFull(){
 fs.readdirSync(sourceRoot,{recursive:true}).forEach(rel=>{
  if(typeof rel!=="string")return;
  const full=path.join(sourceRoot,rel);
  if(!/\.tsx?$|\.css$/.test(full)||!fs.existsSync(full)||!fs.statSync(full).isFile())return;
  const text=fs.readFileSync(full,"utf8");
  text.split(/\r?\n/).forEach((line,index)=>{
   const relative=path.relative(root,full).replaceAll("\\","/");
   if(line.includes("rounded-full")&&!(relative==="src/lib/ui.ts"&&line.includes("amberDot")))offenders.push(`${relative}:${index+1}:rounded-full outside amberDot`);
  });
 });
}
scanRoundedFull();

const icons=fs.readFileSync(path.join(sourceRoot,"components/icons.tsx"),"utf8");
const names=[...icons.matchAll(/export\s+const\s+([A-Za-z0-9_]+)/g)].map(match=>match[1]);
if(names.length>5)offenders.push(`src/components/icons.tsx:1:exports ${names.length} icons`);

for(const rel of fs.readdirSync(sourceRoot,{recursive:true})){
 if(typeof rel!=="string")continue;
 const full=path.join(sourceRoot,rel);
 if(!/\.tsx?$/.test(full)||!fs.existsSync(full)||!fs.statSync(full).isFile())continue;
 const text=fs.readFileSync(full,"utf8");
 text.split(/\r?\n/).forEach((line,index)=>{
  if(/<(button|a|label)\b/.test(line)&&/className=/.test(line)){
   const match=line.match(/min-h-\[(\d+)px\]/);
   if(match&&Number(match[1])<48)offenders.push(`${path.relative(root,full)}:${index+1}:tap target ${match[1]}px`);
  }
 });
}
if(offenders.length){console.error(offenders.join("\n"));process.exit(1);}
console.log("check-ui: OK");
