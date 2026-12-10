const inr = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 0, numberingSystem: "latn" });
const int = inr;
const d1 = new Intl.NumberFormat("en-IN", { minimumFractionDigits: 1, maximumFractionDigits: 1, numberingSystem: "latn" });
const d2 = new Intl.NumberFormat("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2, numberingSystem: "latn" });

export const fmtInr = (n: number) => `₹${inr.format(n)}`;
export const fmtLph = (n: number) => int.format(n);
export const fmtHa = (n: number) => d2.format(n);
export const fmtM = (n: number) => d1.format(n);
export const fmtAmp = (n: number) => d2.format(n);
export const fmtMin = (n: number) => int.format(Math.round(n));
