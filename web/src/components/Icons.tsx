// Inline stroke icons (2px stroke), never emoji. All are decorative: give the button or link a label.
import type { ReactNode } from 'react'

function Icon({ size = 22, children, strokeWidth = 2 }: { size?: number; children: ReactNode; strokeWidth?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={strokeWidth}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {children}
    </svg>
  )
}

export function LogoMark({ size = 26 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 28 28" aria-hidden="true">
      <rect width="28" height="28" rx="8" fill="#1A1C1E" />
      <circle cx="14" cy="14" r="6" fill="none" stroke="#F7F6F2" strokeWidth="2.2" />
      <circle cx="14" cy="14" r="1.8" fill="#7FD1AE" />
    </svg>
  )
}

export const CheckIcon = ({ size = 14 }: { size?: number }) => (
  <Icon size={size} strokeWidth={3}>
    <path d="M5 12l5 5L20 7" />
  </Icon>
)
export const MicIcon = () => (
  <Icon>
    <rect x="9" y="3" width="6" height="11" rx="3" />
    <path d="M5 11a7 7 0 0 0 14 0M12 18v3" />
  </Icon>
)
export const MailIcon = ({ size = 18 }: { size?: number }) => (
  <Icon size={size}>
    <rect x="3" y="5" width="18" height="14" rx="2" />
    <path d="M3 7l9 6 9-6" />
  </Icon>
)
export const CloseIcon = () => (
  <Icon size={18} strokeWidth={2.2}>
    <path d="M6 6l12 12M18 6L6 18" />
  </Icon>
)
export const CalendarIcon = () => (
  <Icon>
    <rect x="3" y="5" width="18" height="16" rx="2" />
    <path d="M3 10h18M8 3v4M16 3v4" />
  </Icon>
)
export const ChartIcon = () => (
  <Icon>
    <path d="M4 20V10M10 20V4M16 20v-7M22 20H2" />
  </Icon>
)
export const BulbIcon = () => (
  <Icon>
    <path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3.5 10.9V16h7v-2.1A6 6 0 0 0 12 3z" />
  </Icon>
)
export const PinIcon = () => (
  <Icon>
    <path d="M12 21s-7-6.2-7-11a7 7 0 0 1 14 0c0 4.8-7 11-7 11z" />
    <circle cx="12" cy="10" r="2.5" />
  </Icon>
)
