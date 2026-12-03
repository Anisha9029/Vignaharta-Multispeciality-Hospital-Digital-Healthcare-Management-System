import { useEffect } from "react";
import { create } from "zustand";
import { getSession, setSession, type AuthSession } from "./api";

interface AuthState {
  session: AuthSession | null;
  login: (s: AuthSession) => void;
  logout: () => void;
}

export const useAuth = create<AuthState>((set) => ({
  session: typeof window !== "undefined" ? getSession() : null,
  login: (s) => {
    setSession(s);
    set({ session: s });
  },
  logout: () => {
    setSession(null);
    set({ session: null });
  },
}));

export const ROLE_LABELS: Record<string, string> = {
  PATIENT: "Patient",
  DOCTOR: "Doctor",
  NURSE: "Nurse",
  PHARMACIST: "Pharmacist",
  ADMIN: "Administrator",
};

/* ---------- Theme (light/dark), persisted locally ---------- */

export type Theme = "light" | "dark";

const THEME_KEY = "vmh.theme";

function initialTheme(): Theme {
  if (typeof window === "undefined") return "light";
  const saved = window.localStorage.getItem(THEME_KEY);
  if (saved === "dark" || saved === "light") return saved;
  return window.matchMedia?.("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

interface ThemeState {
  theme: Theme;
  toggleTheme: () => void;
}

export const useTheme = create<ThemeState>((set) => ({
  theme: initialTheme(),
  toggleTheme: () =>
    set((s) => {
      const next: Theme = s.theme === "dark" ? "light" : "dark";
      try {
        window.localStorage.setItem(THEME_KEY, next);
      } catch {
        /* private mode — theme just won't persist */
      }
      return { theme: next };
    }),
}));

/** Apply the theme to <html data-theme> (call once from the component tree). */
export function useApplyTheme() {
  const theme = useTheme((s) => s.theme);
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
  }, [theme]);
}
