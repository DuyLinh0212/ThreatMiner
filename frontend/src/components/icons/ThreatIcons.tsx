import React from "react";

interface IconProps {
  className?: string;
}

export function BrandShieldIcon({ className = "w-7 h-7" }: IconProps) {
  return (
    <svg viewBox="0 0 32 32" fill="none" className={className} aria-hidden="true">
      <defs>
        <linearGradient id="tmShieldGrad" x1="4" y1="3" x2="28" y2="29" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#818CF8" />
          <stop offset="55%" stopColor="#6366F1" />
          <stop offset="100%" stopColor="#38BDF8" />
        </linearGradient>
      </defs>
      <path
        d="M16 2.5L27 7V15.4C27 22.1 22.3 27.6 16 29.5C9.7 27.6 5 22.1 5 15.4V7L16 2.5Z"
        fill="url(#tmShieldGrad)"
        fillOpacity="0.18"
        stroke="url(#tmShieldGrad)"
        strokeWidth="1.8"
        strokeLinejoin="round"
      />
      <circle cx="16" cy="11.5" r="2.2" fill="#38BDF8" />
      <circle cx="11" cy="18.5" r="2" fill="#818CF8" />
      <circle cx="21" cy="18.5" r="2" fill="#A78BFA" />
      <path
        d="M14.7 13.3L12.1 16.8M17.3 13.3L19.9 16.8M13 18.5H19"
        stroke="#E2E8F0"
        strokeWidth="1.5"
        strokeLinecap="round"
      />
    </svg>
  );
}

export function OverviewNavIcon({ className = "w-5 h-5" }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" fill="none" className={className} aria-hidden="true">
      <rect x="3" y="3" width="7.5" height="8.5" rx="2" stroke="currentColor" strokeWidth="1.7" />
      <rect x="13.5" y="3" width="7.5" height="5.5" rx="2" stroke="currentColor" strokeWidth="1.7" />
      <rect x="13.5" y="11.5" width="7.5" height="9.5" rx="2" stroke="currentColor" strokeWidth="1.7" />
      <rect x="3" y="14.5" width="7.5" height="6.5" rx="2" stroke="currentColor" strokeWidth="1.7" />
    </svg>
  );
}

export function DatasetNavIcon({ className = "w-5 h-5" }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" fill="none" className={className} aria-hidden="true">
      <ellipse cx="12" cy="6" rx="8" ry="3" stroke="currentColor" strokeWidth="1.7" />
      <path d="M4 6V12C4 13.66 7.58 15 12 15C16.42 15 20 13.66 20 12V6" stroke="currentColor" strokeWidth="1.7" />
      <path d="M4 12V18C4 19.66 7.58 21 12 21C16.42 21 20 19.66 20 18V12" stroke="currentColor" strokeWidth="1.7" />
    </svg>
  );
}

export function MiningNavIcon({ className = "w-5 h-5" }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" fill="none" className={className} aria-hidden="true">
      <circle cx="6" cy="6" r="2.5" stroke="currentColor" strokeWidth="1.7" />
      <circle cx="18" cy="6" r="2.5" stroke="currentColor" strokeWidth="1.7" />
      <circle cx="12" cy="18" r="2.8" stroke="currentColor" strokeWidth="1.7" />
      <path d="M7.8 7.8L10.7 15.4M16.2 7.8L13.3 15.4M8.5 6H15.5" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
    </svg>
  );
}

export function EvaluationNavIcon({ className = "w-5 h-5" }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" fill="none" className={className} aria-hidden="true">
      <path d="M4 19H20" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" />
      <path d="M6 15L10.2 10.5L13.8 13.5L19 7" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
      <circle cx="10.2" cy="10.5" r="1.5" fill="currentColor" />
      <circle cx="13.8" cy="13.5" r="1.5" fill="currentColor" />
      <circle cx="19" cy="7" r="1.6" fill="currentColor" />
    </svg>
  );
}

export function DetectionNavIcon({ className = "w-5 h-5" }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" fill="none" className={className} aria-hidden="true">
      <circle cx="11" cy="11" r="7" stroke="currentColor" strokeWidth="1.7" />
      <path d="M11 7.5V11L13.5 12.8" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" />
      <path d="M16.3 16.3L20.5 20.5" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" />
    </svg>
  );
}

export function ReportsNavIcon({ className = "w-5 h-5" }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" fill="none" className={className} aria-hidden="true">
      <path d="M7 3.5H14.5L19 8V20.5H7C5.9 20.5 5 19.6 5 18.5V5.5C5 4.4 5.9 3.5 7 3.5Z" stroke="currentColor" strokeWidth="1.7" strokeLinejoin="round" />
      <path d="M14 3.5V8.5H19" stroke="currentColor" strokeWidth="1.7" strokeLinejoin="round" />
      <path d="M8.5 12.5H15.5M8.5 16H13.5" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
    </svg>
  );
}

export function SearchFieldIcon({ className = "w-4 h-4" }: IconProps) {
  return (
    <svg viewBox="0 0 20 20" fill="none" className={className} aria-hidden="true">
      <circle cx="8.8" cy="8.8" r="5.5" stroke="currentColor" strokeWidth="1.6" />
      <path d="M13 13L17.2 17.2" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
    </svg>
  );
}

export function UploadCloudIcon({ className = "w-7 h-7" }: IconProps) {
  return (
    <svg viewBox="0 0 28 28" fill="none" className={className} aria-hidden="true">
      <path
        d="M8.5 20.5H20C22.48 20.5 24.5 18.48 24.5 16C24.5 13.73 22.8 11.85 20.6 11.55C20.02 7.85 16.82 5 13 5C8.86 5 5.5 8.36 5.5 12.5C5.5 12.76 5.52 13.02 5.55 13.28C4.04 14.08 3 15.67 3 17.5C3 19.16 4.34 20.5 6 20.5"
        stroke="currentColor"
        strokeWidth="1.7"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path d="M14 22.5V12.5M14 12.5L10.5 16M14 12.5L17.5 16" stroke="#818CF8" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function DownloadFileIcon({ className = "w-4 h-4" }: IconProps) {
  return (
    <svg viewBox="0 0 20 20" fill="none" className={className} aria-hidden="true">
      <path d="M10 3.5V12.5M10 12.5L6.5 9M10 12.5L13.5 9" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M3.5 14.5V16C3.5 16.83 4.17 17.5 5 17.5H15C15.83 17.5 16.5 16.83 16.5 16V14.5" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" />
    </svg>
  );
}

export function PlayActionIcon({ className = "w-4 h-4" }: IconProps) {
  return (
    <svg viewBox="0 0 20 20" fill="none" className={className} aria-hidden="true">
      <path d="M6 4.2L15.8 10L6 15.8V4.2Z" fill="currentColor" />
    </svg>
  );
}

export function AlertBeaconIcon({ className = "w-4 h-4" }: IconProps) {
  return (
    <svg viewBox="0 0 20 20" fill="none" className={className} aria-hidden="true">
      <path d="M10 2.8L17.8 16.5H2.2L10 2.8Z" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" />
      <path d="M10 8V11.8" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" />
      <circle cx="10" cy="14.3" r="0.9" fill="currentColor" />
    </svg>
  );
}

export function VerifiedCheckIcon({ className = "w-4 h-4" }: IconProps) {
  return (
    <svg viewBox="0 0 20 20" fill="none" className={className} aria-hidden="true">
      <circle cx="10" cy="10" r="7.5" stroke="currentColor" strokeWidth="1.6" />
      <path d="M6.8 10.2L9.1 12.5L13.6 7.8" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function CloseCrossIcon({ className = "w-4 h-4" }: IconProps) {
  return (
    <svg viewBox="0 0 20 20" fill="none" className={className} aria-hidden="true">
      <path d="M5 5L15 15M15 5L5 15" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
    </svg>
  );
}

export function ArrowRightFlowIcon({ className = "w-4 h-4" }: IconProps) {
  return (
    <svg viewBox="0 0 20 20" fill="none" className={className} aria-hidden="true">
      <path d="M3.5 10H16M16 10L11.5 5.8M16 10L11.5 14.2" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function FilterSlidersIcon({ className = "w-4 h-4" }: IconProps) {
  return (
    <svg viewBox="0 0 20 20" fill="none" className={className} aria-hidden="true">
      <path d="M3 5.5H17M3 10H17M3 14.5H17" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
      <circle cx="7" cy="5.5" r="2" fill="#0C1222" stroke="currentColor" strokeWidth="1.6" />
      <circle cx="13" cy="10" r="2" fill="#0C1222" stroke="currentColor" strokeWidth="1.6" />
      <circle cx="8.5" cy="14.5" r="2" fill="#0C1222" stroke="currentColor" strokeWidth="1.6" />
    </svg>
  );
}

export function MenuRailIcon({ className = "w-5 h-5" }: IconProps) {
  return (
    <svg viewBox="0 0 22 22" fill="none" className={className} aria-hidden="true">
      <path d="M3.5 6H18.5M3.5 11H18.5M3.5 16H14" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
    </svg>
  );
}

export function GlobeLangIcon({ className = "w-4 h-4" }: IconProps) {
  return (
    <svg viewBox="0 0 20 20" fill="none" className={className} aria-hidden="true">
      <circle cx="10" cy="10" r="7.5" stroke="currentColor" strokeWidth="1.5" />
      <ellipse cx="10" cy="10" rx="3.4" ry="7.5" stroke="currentColor" strokeWidth="1.4" />
      <path d="M2.8 10H17.2" stroke="currentColor" strokeWidth="1.4" />
    </svg>
  );
}

export function TrashBinIcon({ className = "w-4 h-4" }: IconProps) {
  return (
    <svg viewBox="0 0 20 20" fill="none" className={className} aria-hidden="true">
      <path d="M4.5 5.8H15.5M7.8 5.8V4.2C7.8 3.65 8.25 3.2 8.8 3.2H11.2C11.75 3.2 12.2 3.65 12.2 4.2V5.8" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
      <path d="M5.8 5.8L6.5 16.2C6.55 16.95 7.18 17.5 7.93 17.5H12.07C12.82 17.5 13.45 16.95 13.5 16.2L14.2 5.8" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
    </svg>
  );
}

export function InspectEyeIcon({ className = "w-4 h-4" }: IconProps) {
  return (
    <svg viewBox="0 0 20 20" fill="none" className={className} aria-hidden="true">
      <path d="M2.2 10C3.8 6.8 6.6 5 10 5C13.4 5 16.2 6.8 17.8 10C16.2 13.2 13.4 15 10 15C6.6 15 3.8 13.2 2.2 10Z" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round" />
      <circle cx="10" cy="10" r="2.4" stroke="currentColor" strokeWidth="1.5" />
    </svg>
  );
}

export function GlossaryNavIcon({ className = "w-5 h-5" }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" fill="none" className={className} aria-hidden="true">
      <path
        d="M4 5.5C4 4.67 4.67 4 5.5 4H10.5C11.88 4 13 5.12 13 6.5V19.5C13 18.67 12.33 18 11.5 18H5.5C4.67 18 4 17.33 4 16.5V5.5Z"
        stroke="currentColor"
        strokeWidth="1.7"
        strokeLinejoin="round"
      />
      <path
        d="M20 5.5C20 4.67 19.33 4 18.5 4H13.5C12.12 4 11 5.12 11 6.5V19.5C11 18.67 11.67 18 12.5 18H18.5C19.33 18 20 17.33 20 16.5V5.5Z"
        stroke="currentColor"
        strokeWidth="1.7"
        strokeLinejoin="round"
      />
      <path d="M6.8 8.5H9.5M6.8 11.5H9.5M14.5 8.5H17.2M14.5 11.5H17.2" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
    </svg>
  );
}

export function LayersStackIcon({ className = "w-4 h-4" }: IconProps) {
  return (
    <svg viewBox="0 0 20 20" fill="none" className={className} aria-hidden="true">
      <path d="M10 3L17.5 7L10 11L2.5 7L10 3Z" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round" />
      <path d="M2.5 10.5L10 14.5L17.5 10.5" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M2.5 14L10 18L17.5 14" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}
