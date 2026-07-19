// Recreated from the official BidOps AI brand reference (a flattened brand
// board image, not exported vector files) -- matches the mark's shape,
// gradient direction, and sparkle motif. If real exported SVG/PNG/ICO
// assets become available, swap the <path> data below for the original.

export function LogoMark({ size = 28 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <linearGradient id="bidops-mark-gradient" x1="4" y1="2" x2="28" y2="30" gradientUnits="userSpaceOnUse">
          <stop stopColor="#818CF8" />
          <stop offset="1" stopColor="#7C3AED" />
        </linearGradient>
      </defs>
      <rect width="32" height="32" rx="8" fill="url(#bidops-mark-gradient)" />
      <path
        d="M11 7h6.5a4 4 0 0 1 2.2 7.35A4.5 4.5 0 0 1 17.5 23H11V7Zm3 3v4.5h3a2.25 2.25 0 0 0 0-4.5h-3Zm0 7.5V20h3.5a2.25 2.25 0 0 0 0-4.5H14Z"
        fill="white"
        fillOpacity="0.95"
      />
      <path
        d="M24 6.5c.25 1.3.95 2 2.25 2.25-1.3.25-2 .95-2.25 2.25-.25-1.3-.95-2-2.25-2.25 1.3-.25 2-.95 2.25-2.25Z"
        fill="white"
      />
    </svg>
  );
}

export function Logo({ size = 22, wordmarkClassName = "" }: { size?: number; wordmarkClassName?: string }) {
  return (
    <div className="flex items-center gap-2">
      <LogoMark size={size} />
      <span className={`font-semibold tracking-tight ${wordmarkClassName}`}>
        BidOps <span className="text-brand-accent">AI</span>
      </span>
    </div>
  );
}
