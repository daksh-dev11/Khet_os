import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import withSerwist from "@serwist/next";

const presetDir = path.join(process.cwd(), "..", "public", "presets");
const dataDir = path.join(process.cwd(), "..", "public", "data");
const contentHash = (filename: string) => crypto.createHash("md5").update(fs.readFileSync(filename)).digest("hex");
const presetEntries = fs.readdirSync(presetDir).filter((name) => name.endsWith(".json")).map((name) => ({
  url: `/presets/${name}`,
  revision: contentHash(path.join(presetDir, name)),
}));
const dataEntries = fs.readdirSync(dataDir).filter((name) => name.endsWith(".json")).sort().map((name) => ({
  url: `/data/${name}`,
  revision: contentHash(path.join(dataDir, name)),
}));

export default withSerwist({
  swSrc: "src/app/sw.ts",
  swDest: "public/sw.js",
  disable: process.env.NODE_ENV === "development",
  additionalPrecacheEntries: [
    { url: "/offline", revision: crypto.randomUUID() },
    ...dataEntries,
    ...presetEntries,
  ],
})({
  reactStrictMode: true,
  poweredByHeader: false,
  eslint: { ignoreDuringBuilds: true },
});
