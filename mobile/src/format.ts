import { Language, translate } from "./localization";

// Months match `scoring.py` and `Design System.md` §5 (`12 Dec 2026`, month names in app language, Western digits).
const MONTHS: Record<Language, readonly string[]> = {
  en: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
  hi: ["जन", "फ़र", "मार्च", "अप्रै", "मई", "जून", "जुल", "अग", "सितं", "अक्टू", "नवं", "दिसं"],
  mr: ["जाने", "फेब्रु", "मार्च", "एप्रि", "मे", "जून", "जुलै", "ऑग", "सप्टें", "ऑक्टो", "नोव्हें", "डिसें"],
};

const REASON_TEMPLATES: Record<Language, Record<string, string>> = {
  en: {
    DPD: "{dpd} days overdue",
    BOUNCES: "{n} EMIs bounced in the last 6 months",
    MISSED: "{n} EMIs missed",
    BROKEN_PTP: "Promise of ₹{amount} due {due_date} was broken",
    NO_ANSWER: "No answer for {days} days",
  },
  hi: {
    DPD: "{dpd} दिन से बकाया",
    BOUNCES: "पिछले 6 महीनों में {n} ईएमआई बाउंस हुईं",
    MISSED: "{n} ईएमआई छूटी हैं",
    BROKEN_PTP: "{due_date} को देय ₹{amount} का वादा टूटा",
    NO_ANSWER: "{days} दिनों से कोई जवाब नहीं",
  },
  mr: {
    DPD: "{dpd} दिवस थकीत",
    BOUNCES: "मागील 6 महिन्यांत {n} ईएमआय बाउन्स झाल्या",
    MISSED: "{n} ईएमआय चुकल्या आहेत",
    BROKEN_PTP: "{due_date} रोजी देय ₹{amount} चे आश्वासन मोडले",
    NO_ANSWER: "{days} दिवसांपासून कोणताही प्रतिसाद नाही",
  },
};

const IST_OFFSET_MS = 19_800_000; // UTC+05:30 fixed, no DST

/** Indian number grouping on paise (`500000 -> "5,000"`, `500050 -> "5,000.50"`), Western digits always. */
export function formatInrDigits(paise: number): string {
  const safe = Number.isFinite(paise) ? Math.trunc(paise) : 0;
  const abs = Math.abs(safe);
  const rupees = Math.floor(abs / 100);
  const rem = abs % 100;
  const raw = String(rupees);
  let grouped = raw;
  if (raw.length > 3) {
    const last3 = raw.slice(-3);
    let rest = raw.slice(0, -3);
    const parts: string[] = [];
    while (rest.length > 2) {
      parts.unshift(rest.slice(-2));
      rest = rest.slice(0, -2);
    }
    if (rest) parts.unshift(rest);
    grouped = `${parts.join(",")},${last3}`;
  }
  const prefix = safe < 0 ? "-" : "";
  return rem === 0 ? `${prefix}${grouped}` : `${prefix}${grouped}.${String(rem).padStart(2, "0")}`;
}

export function formatInr(paise: number): string {
  return `₹${formatInrDigits(paise)}`;
}

/** Format `YYYY-MM-DD` or ISO timestamp as `dd MMM yyyy` in `en`/`hi`/`mr` using Western digits (`Design System` §5). */
export function formatDate(input: string | null | undefined, lang: Language): string {
  if (!input) return "";
  const datePart = input.length >= 10 && /^\d{4}-\d{2}-\d{2}/.test(input) ? input.slice(0, 10) : istDateIso(Date.parse(input));
  const [y, m, d] = datePart.split("-").map((v) => Number(v));
  if (!y || !m || !d || m < 1 || m > 12) return input;
  return `${d} ${MONTHS[lang][m - 1]} ${y}`;
}

export function istDateIso(ms: number): string {
  const d = new Date(ms + IST_OFFSET_MS);
  return `${d.getUTCFullYear()}-${String(d.getUTCMonth() + 1).padStart(2, "0")}-${String(d.getUTCDate()).padStart(2, "0")}`;
}

export function addDaysIso(dateIso: string, days: number): string {
  const [y, m, d] = dateIso.split("-").map(Number);
  const dt = new Date(Date.UTC(y, m - 1, d + days));
  return `${dt.getUTCFullYear()}-${String(dt.getUTCMonth() + 1).padStart(2, "0")}-${String(dt.getUTCDate()).padStart(2, "0")}`;
}

export function istHhMm(ms: number): string {
  const d = new Date(ms + IST_OFFSET_MS);
  return `${String(d.getUTCHours()).padStart(2, "0")}:${String(d.getUTCMinutes()).padStart(2, "0")}`;
}

/** Format ISO time respecting device 12h/24h locale (`Design System` §5) while formatting IST date. */
export function formatIstTime(iso: string | null | undefined): string {
  if (!iso) return "";
  const ms = Date.parse(iso);
  if (!Number.isFinite(ms)) return "";
  try {
    return new Intl.DateTimeFormat(undefined, { hour: "2-digit", minute: "2-digit", timeZone: "Asia/Kolkata" }).format(ms);
  } catch {
    return istHhMm(ms);
  }
}

export function formatDateTime(iso: string | null | undefined, lang: Language): string {
  if (!iso) return "";
  const ms = Date.parse(iso);
  if (!Number.isFinite(ms)) return "";
  return `${formatDate(istDateIso(ms), lang)} · ${formatIstTime(iso)}`;
}

export function formatDaysOverdue(dpd: number, lang: Language): string {
  const unit = Math.abs(dpd) === 1 ? translate(lang, "dayOverdueSingular") : translate(lang, "daysOverduePlural");
  return `${dpd} ${unit}`;
}

export function toIstTimestamp(dateIso: string, hhmm: string): string {
  return `${dateIso}T${hhmm}:00+05:30`;
}

export type ScoreReasonItem = { code: string; params?: Record<string, unknown> };

/** Render one `{code, params}` item using the fixed `R02-BR5` templates offline in `en`/`hi`/`mr`. */
export function renderScoreReason(reason: ScoreReasonItem, lang: Language): string {
  const template = REASON_TEMPLATES[lang]?.[reason.code] ?? REASON_TEMPLATES.en[reason.code];
  if (!template) return reason.code;
  const params = reason.params ?? {};
  if (reason.code === "BROKEN_PTP") {
    return template
      .replace("{amount}", formatInrDigits(Number(params.amount ?? 0)))
      .replace("{due_date}", formatDate(typeof params.due_date === "string" ? params.due_date : "", lang));
  }
  return template.replace(/\{(\w+)\}/g, (_match, key) => String(params[key] ?? ""));
}
