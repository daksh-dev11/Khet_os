import type { Metadata } from "next";
import "./globals.css";
import { SessionProvider } from "@/lib/session";
import { TopBar } from "@/components/TopBar";
import { PresetBanner } from "@/components/PresetBanner";
import { ServiceWorker } from "@/components/ServiceWorker";

export const metadata: Metadata = { title:"Khet-OS", manifest:"/manifest.webmanifest" };

export default function RootLayout({children}:{children:React.ReactNode}) {
  return <html lang="en"><body className="bg-canvas text-ink font-sans antialiased min-h-screen">
    <SessionProvider><ServiceWorker/><TopBar/><PresetBanner/><main className="max-w-2xl mx-auto px-4 pb-24 pt-4 flex flex-col gap-4">{children}</main></SessionProvider>
  </body></html>;
}
