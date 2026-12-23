// Minimal inline stroke icons (currentColor, 24-grid). No icon-font dependency.
type P = { className?: string };
const S = (d: React.ReactNode) => (p: P) => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"
    strokeLinecap="round" strokeLinejoin="round" className={p.className}>{d}</svg>
);

export const IconConsole = S(<><rect x="3" y="3" width="7" height="7" rx="1.5" /><rect x="14" y="3" width="7" height="7" rx="1.5" /><rect x="3" y="14" width="7" height="7" rx="1.5" /><rect x="14" y="14" width="7" height="7" rx="1.5" /></>);
export const IconSearch = S(<><circle cx="11" cy="11" r="7" /><path d="M21 21l-4.3-4.3" /></>);
export const IconGraph = S(<><circle cx="5" cy="6" r="2" /><circle cx="19" cy="7" r="2" /><circle cx="12" cy="17" r="2" /><path d="M6.6 7.2l4 8M13.6 15.6l4-7" /></>);
export const IconBolt = S(<path d="M13 2L4 14h7l-1 8 9-12h-7l1-8z" />);
export const IconClock = S(<><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></>);
export const IconBars = S(<><path d="M4 20V10M10 20V4M16 20v-7M22 20H2" /></>);
export const IconPulse = S(<path d="M3 12h4l2-6 4 12 2-6h6" />);
export const IconShield = S(<path d="M12 3l7 3v5c0 4.5-3 7.6-7 9-4-1.4-7-4.5-7-9V6l7-3z" />);
