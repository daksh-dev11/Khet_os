import { cp, mkdir, access } from "node:fs/promises";
import path from "node:path";

const root = process.cwd();
for (const name of ["data", "presets"]) {
  const source = path.resolve(root, "..", "public", name);
  try { await access(source); } catch { console.error(`Missing source: ${source}`); process.exit(1); }
  const destination = path.resolve(root, "public", name);
  await mkdir(destination, { recursive: true });
  await cp(source, destination, { recursive: true, force: true });
}
