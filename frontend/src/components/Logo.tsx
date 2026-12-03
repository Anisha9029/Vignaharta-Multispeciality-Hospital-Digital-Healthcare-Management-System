/** Brand logo mark — medical pulse inside a gradient shield/cross. Local SVG only. */
export function Logo({ size = 42, className }: { size?: number; className?: string }) {
  return (
    <span
      className={`logo-mark ${className ?? ""}`}
      style={{ width: size, height: size, borderRadius: Math.round(size * 0.31) }}
      role="img"
      aria-label="Vighnaharta Multispeciality Hospital"
    >
      <svg
        width={Math.round(size * 0.58)}
        height={Math.round(size * 0.58)}
        viewBox="0 0 24 24"
        fill="none"
        aria-hidden
      >
        <path
          d="M12 3.4c-1.1-1.4-2.7-2.2-4.5-2.2C4 1.2 1.4 4 1.4 7.5c0 5.3 6.4 9.6 9.6 12.4 1-.9 2.2-1.9 3.2-3"
          stroke="currentColor"
          strokeWidth="0"
        />
        <path
          d="M4 12h4l1.6-3.4L12.4 16l1.8-4h4"
          stroke="currentColor"
          strokeWidth="2.1"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <path
          d="M12 2.6 4.9 5.4v6.1c0 4.5 3 8.2 7.1 9.9 4.1-1.7 7.1-5.4 7.1-9.9V5.4L12 2.6Z"
          stroke="currentColor"
          strokeWidth="1.6"
          strokeLinejoin="round"
          opacity="0.55"
          fill="none"
        />
      </svg>
    </span>
  );
}
