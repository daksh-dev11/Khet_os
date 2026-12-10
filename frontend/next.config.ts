import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import withSerwist from "@serwist/next";

const presetDir = path.join(process.cwd(), "..", "public", "presets");
const presetEntries = fs.readdirSync(presetDir).filter((name) => name.endsWith(".json")).map((name) => ({
  url: `/presets/${name}`,
  revision: crypto.createHash("md5").update(fs.readFileSync(path.join(presetDir, name))).digest("hex"),
}));

export default withSerwist({
  swSrc: "src/app/sw.ts",
  swDest: "public/sw.js",
  disable: process.env.NODE_ENV === "development",
  additionalPrecacheEntries: [
    { url: "/offline", revision: crypto.randomUUID() },
    { url: "/data/crops.json", revision: crypto.randomUUID() },
    { url: "/data/kvk_directory.json", revision: crypto.randomUUID() },
    { url: "/data/catalog_and_rules.json", revision: crypto.randomUUID() },
    { url: "/data/i18n.en.json", revision: crypto.randomUUID() },
    { url: "/data/i18n.hi.json", revision: crypto.randomUUID() },
    ...presetEntries,
  ],
})({
  reactStrictMode: true,
  poweredByHeader: false,
  eslint: { ignoreDuringBuilds: true },
});
