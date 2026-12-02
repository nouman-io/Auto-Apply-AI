import React from "react";

export function BrandLogo({ id, size = 24 }: { id: string; size?: number }) {
  const s = size;
  switch (id) {
    case "linkedin":
      return (
        <svg width={s} height={s} viewBox="0 0 24 24" aria-label="LinkedIn">
          <rect width="24" height="24" rx="5" fill="#0A66C2" />
          <path
            fill="#fff"
            d="M7.5 9.5H5v9h2.5v-9zM6.25 5.25a1.45 1.45 0 100 2.9 1.45 1.45 0 000-2.9zM19 13.4c0-2.55-1.36-4.1-3.55-4.1-1.26 0-2.12.66-2.48 1.3V9.5H10.5v9H13v-4.7c0-1.24.6-1.95 1.65-1.95.97 0 1.45.7 1.45 1.95v4.7H19v-5.1z"
          />
        </svg>
      );
    case "indeed":
      return (
        <svg width={s} height={s} viewBox="0 0 24 24" aria-label="Indeed">
          <rect width="24" height="24" rx="5" fill="#003A9B" />
          <path
            fill="#fff"
            d="M12.7 6.2a3.3 3.3 0 00-3.1 2.2.5.5 0 00.8.54 2.4 2.4 0 013.68 1.56.45.45 0 00.88-.18A3.3 3.3 0 0012.7 6.2zm-.2 4.6a1.15 1.15 0 100-2.3 1.15 1.15 0 000 2.3zm-1.1 1.4v6h2.2v-6h-2.2z"
          />
        </svg>
      );
    case "google":
      return (
        <svg width={s} height={s} viewBox="0 0 24 24" aria-label="Google">
          <rect width="24" height="24" rx="5" fill="#fff" />
          <path fill="#4285F4" d="M18.6 12.2c0-.5-.05-.98-.13-1.44H12v2.73h3.7a3.17 3.17 0 01-1.37 2.08v1.72h2.22c1.3-1.2 2.05-2.96 2.05-5.09z" />
          <path fill="#34A853" d="M12 18.9c1.85 0 3.41-.61 4.55-1.66l-2.22-1.72c-.62.41-1.4.66-2.33.66-1.79 0-3.31-1.21-3.85-2.84H5.86v1.77A6.9 6.9 0 0012 18.9z" />
          <path fill="#FBBC05" d="M8.15 13.34a4.1 4.1 0 010-2.68V8.89H5.86a6.9 6.9 0 000 6.22l2.29-1.77z" />
          <path fill="#EA4335" d="M12 7.82c1.01 0 1.91.35 2.63 1.03l1.97-1.97A6.6 6.6 0 0012 5.1a6.9 6.9 0 00-6.14 3.79l2.29 1.77c.54-1.63 2.06-2.84 3.85-2.84z" />
        </svg>
      );
    case "greenhouse":
      return (
        <svg width={s} height={s} viewBox="0 0 24 24" aria-label="Greenhouse">
          <rect width="24" height="24" rx="5" fill="#186D53" />
          <path
            fill="#fff"
            d="M12 5.2c-3.4 0-6 2.6-6 6v5.2a2.4 2.4 0 002.4 2.4h7.2a2.4 2.4 0 002.4-2.4v-5.2c0-3.4-2.6-6-6-6zm0 2.3a3.7 3.7 0 013.7 3.7v4.1a.9.9 0 01-.9.9H9.2a.9.9 0 01-.9-.9v-4.1A3.7 3.7 0 0112 7.5zm0 2.1a1.7 1.7 0 00-1.7 1.7v2.9h3.4v-2.9A1.7 1.7 0 0012 9.6z"
          />
        </svg>
      );
    case "gmail":
      return (
        <svg width={s} height={s} viewBox="0 0 24 24" aria-label="Gmail">
          <rect width="24" height="24" rx="5" fill="#fff" />
          <path fill="#EA4335" d="M6.2 17.5h2.2v-5.4L5.5 9.9v6.9c0 .4.3.7.7.7z" />
          <path fill="#34A853" d="M15.6 17.5h2.2c.4 0 .7-.3.7-.7V9.9l-2.9 2.2v5.4z" />
          <path fill="#FBBC04" d="M15.6 7.4v4.7l2.9-2.2V8.2c0-.9-1-1.4-1.7-.9l-1.2.9z" />
          <path fill="#4285F4" d="M8.4 12.1V7.4L12 10.1l3.6-2.7v4.7L12 14.8l-3.6-2.7z" />
          <path fill="#C5221F" d="M5.5 8.2v1.7l2.9 2.2V7.4l-1.2-.9c-.7-.5-1.7 0-1.7.9z" />
        </svg>
      );
    default:
      return (
        <svg width={s} height={s} viewBox="0 0 24 24" aria-label="AI Engine">
          <rect width="24" height="24" rx="5" fill="#18181B" />
          <path
            stroke="#fff"
            strokeWidth="1.6"
            fill="none"
            d="M12 4.8l6.2 3.6v7.2L12 19.2l-6.2-3.6V8.4L12 4.8zm0 3.7v7m-3.5-5.2l7 4m0-4l-7 4"
          />
        </svg>
      );
  }
}

export const Icon = {
  Briefcase: () => (
    <svg className="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.75}>
      <rect x="2" y="7" width="20" height="14" rx="2" />
      <path d="M16 7V5a2 2 0 00-2-2h-4a2 2 0 00-2 2v2" />
    </svg>
  ),
  CheckList: () => (
    <svg className="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.75}>
      <path d="M9 11l3 3L22 4" />
      <path d="M21 12v7a2 2 0 01-2 2H5a2 2 0 01-2-2V5a2 2 0 012-2h11" />
    </svg>
  ),
  User: () => (
    <svg className="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.75}>
      <circle cx="12" cy="8" r="4" />
      <path d="M4 20c0-3.3 3.6-6 8-6s8 2.7 8 6" />
    </svg>
  ),
  Plug: () => (
    <svg className="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.75}>
      <path d="M12 22v-5m-3-9V3m6 5V3M7 8h10v4a5 5 0 01-10 0V8z" />
    </svg>
  ),
  Bell: () => (
    <svg className="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.75}>
      <path d="M18 8a6 6 0 10-12 0c0 7-3 9-3 9h18s-3-2-3-9M13.7 21a2 2 0 01-3.4 0" />
    </svg>
  ),
  Search: () => (
    <svg className="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.75}>
      <circle cx="11" cy="11" r="7" />
      <path d="M21 21l-4.35-4.35" />
    </svg>
  ),
  Upload: () => (
    <svg className="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.75}>
      <path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4M17 8l-5-5-5 5M12 3v12" />
    </svg>
  ),
  Close: () => (
    <svg className="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.75}>
      <path d="M18 6L6 18M6 6l12 12" />
    </svg>
  ),
  External: () => (
    <svg className="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.75}>
      <path d="M18 13v6a2 2 0 01-2 2H5a2 2 0 01-2-2V8a2 2 0 012-2h6M15 3h6v6M10 14L21 3" />
    </svg>
  ),
  Refresh: () => (
    <svg className="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.75}>
      <path d="M21 12a9 9 0 11-2.64-6.36M21 3v6h-6" />
    </svg>
  ),
  Eye: () => (
    <svg className="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.75}>
      <path d="M1 12s4-7 11-7 11 7 11 7-4 7-11 7S1 12 1 12z" />
      <circle cx="12" cy="12" r="3" />
    </svg>
  ),
};
