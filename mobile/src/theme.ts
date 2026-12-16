import { Platform } from "react-native";

// Exact Design System §2–§3 light outdoor high-contrast tokens (agent app uses ink + ink2 only, never ink3).
export const colors = {
  bg: "#f6f6f3",
  surface: "#ffffff",
  surface2: "#fafaf8",
  line: "#e6e5e0",
  lineControl: "#8a8f8c",
  ink: "#1b1d1c",
  ink2: "#4a4f4d",
  brand: "#0f3d3e",
  brand2: "#1d5c5e",
  brandSoft: "#e6efee",
  accent: "#a8561c",
  ok: "#276843",
  okSoft: "#e7f2ea",
  warn: "#8a5508",
  warnSoft: "#fbf1df",
  bad: "#b2412f",
  badSoft: "#f8e8e4",
  info: "#3a5f8f",
  infoSoft: "#e8eef6",
  neutralSoft: "#f0efea",
  disabledBg: "#e9e8e3",
  white: "#ffffff",
} as const;

export const space = {
  s1: 4,
  s2: 8,
  s3: 12,
  s4: 16,
  s5: 24,
  s6: 32,
  s7: 48,
} as const;

export const radius = {
  card: 8,
  pill: 999,
} as const;

export const type = {
  caption: { fontSize: 14 },
  body: { fontSize: 16 },
  title3: { fontSize: 18, fontWeight: "600" as const },
  title2: { fontSize: 20, fontWeight: "600" as const },
  figure: { fontSize: 28, fontWeight: "600" as const, fontVariant: ["tabular-nums"] as ("tabular-nums")[] },
  tabular: { fontVariant: ["tabular-nums"] as ("tabular-nums")[] },
  mono: { fontFamily: Platform.OS === "android" ? "monospace" : "Courier" },
} as const;

export type Tone = "neutral" | "ok" | "warn" | "bad" | "info" | "brand";

export function toneStyle(tone: Tone) {
  switch (tone) {
    case "ok":
      return { bg: colors.okSoft, fg: colors.ok, border: colors.ok };
    case "warn":
      return { bg: colors.warnSoft, fg: colors.warn, border: colors.warn };
    case "bad":
      return { bg: colors.badSoft, fg: colors.bad, border: colors.bad };
    case "info":
      return { bg: colors.infoSoft, fg: colors.info, border: colors.info };
    case "brand":
      return { bg: colors.brandSoft, fg: colors.brand, border: colors.brand };
    default:
      return { bg: colors.neutralSoft, fg: colors.ink2, border: colors.lineControl };
  }
}
