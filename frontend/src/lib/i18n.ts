"use client";

import type { Locale } from "@/types/khet";

type I18nFile = { strings: Record<string,string>; plan_text: Record<string,string>; copilot_faq: Array<{id:string;keywords:string[];answer:string;placeholders:string[]}> };
const cache = new Map<Locale, I18nFile>();
let active: Locale = "en";
if (typeof window !== "undefined") active = (localStorage.getItem("khet_locale") === "hi" ? "hi" : "en");

export async function loadLocale(locale: Locale): Promise<I18nFile> {
  if (cache.has(locale)) return cache.get(locale)!;
  try {
    const response = await fetch(`/data/i18n.${locale}.json`);
    if (!response.ok) throw new Error("I18N_LOAD_FAILED");
    const file = await response.json() as I18nFile;
    cache.set(locale, file);
    return file;
  } catch {
    const other = locale === "en" ? "hi" : "en";
    if (cache.has(other)) return cache.get(other)!;
    return { strings: {}, plan_text: {}, copilot_faq: [] };
  }
}
export function setLocale(locale: Locale) {
  active = locale;
  if (typeof window !== "undefined") {
    localStorage.setItem("khet_locale", locale);
    document.documentElement.lang = locale;
  }
}
export function getLocale(): Locale { return active; }
export function t(key: string, vars?: Record<string,string|number>): string {
  const file = cache.get(active) ?? cache.get("en");
  let value = file?.strings[key] ?? key;
  if (vars) for (const [name, replacement] of Object.entries(vars)) value = value.replaceAll(`{${name}}`, String(replacement));
  return value;
}
export function planText(key: string): string {
  return cache.get(active)?.plan_text[key] ?? key;
}
export function copilotFaq() { return cache.get(active)?.copilot_faq ?? []; }
