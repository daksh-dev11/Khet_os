const base = { width:24, height:24, viewBox:"0 0 24 24", fill:"none", stroke:"currentColor", strokeWidth:3, strokeLinecap:"square" as const, strokeLinejoin:"miter" as const, "aria-hidden":true };
export const IconCheck = () => (<svg {...base}><path d="M4 12l5 5L20 6" /></svg>);
export const IconLock = () => (<svg {...base}><rect x="5" y="11" width="14" height="9" /><path d="M8 11V7a4 4 0 018 0v4" /></svg>);
export const IconWarn = () => (<svg {...base}><path d="M12 3L2 21h20L12 3z" /><path d="M12 10v5M12 18v.5" /></svg>);
export const IconPhone = () => (<svg {...base}><path d="M5 3h4l2 5-2.5 1.5a11 11 0 006 6L16 13l5 2v4a2 2 0 01-2 2A16 16 0 013 5a2 2 0 012-2z" /></svg>);
export const IconPin = () => (<svg {...base}><path d="M12 21s7-6.5 7-12a7 7 0 10-14 0c0 5.5 7 12 7 12z" /><circle cx="12" cy="9" r="2.5" /></svg>);
