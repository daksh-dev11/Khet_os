import { defaultCache } from "@serwist/next/worker";
import type { PrecacheEntry, SerwistGlobalConfig } from "serwist";
import { Serwist, CacheFirst, NetworkFirst, CacheableResponsePlugin, ExpirationPlugin } from "serwist";

declare global { interface WorkerGlobalScope extends SerwistGlobalConfig { __SW_MANIFEST: (PrecacheEntry|string)[] } }
declare const self: ServiceWorkerGlobalScope;

const serwist = new Serwist({
  precacheEntries: self.__SW_MANIFEST,
  skipWaiting: true,
  clientsClaim: true,
  navigationPreload: false,
  runtimeCaching: [
    { matcher: ({url}) => url.hostname==="server.arcgisonline.com" && url.pathname.includes("/World_Imagery/"), handler:new CacheFirst({cacheName:"esri-tiles-v1",plugins:[new CacheableResponsePlugin({statuses:[200]}),new ExpirationPlugin({maxEntries:60,maxAgeSeconds:30*24*3600,purgeOnQuotaError:true})]}), method:"GET"},
    { matcher: ({url,request}) => request.method==="GET"&&(url.pathname==="/v1/health"||url.pathname.startsWith("/v1/presets/")), handler:new NetworkFirst({cacheName:"api-get-v1",networkTimeoutSeconds:3}), method:"GET"},
    ...defaultCache,
  ],
  fallbacks:{entries:[{url:"/offline",matcher:({request})=>request.destination==="document"}]},
});
serwist.addEventListeners();
