import { APP_NAME } from "@/lib/navigation";

export default function BrandMark({ size = "sm" }: { size?: "sm" | "lg" }) {
  return (
    <span className={`brand-mark brand-mark--${size}`}>
      <svg viewBox="0 0 32 32" aria-hidden="true">
        <rect width="32" height="32" rx="8" fill="var(--accent)" />
        <path d="M9 24V13a7 7 0 0 1 14 0v11" fill="none" stroke="#fff" strokeWidth="3" strokeLinecap="round" />
        <path d="M16 15v9" stroke="var(--accent-text)" strokeWidth="3" strokeLinecap="round" />
      </svg>
      <span>{APP_NAME}</span>
    </span>
  );
}
