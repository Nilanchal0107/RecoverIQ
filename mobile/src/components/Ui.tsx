import React from "react";
import { ActivityIndicator, Pressable, StyleSheet, Text, TextInput, TextInputProps, View, ViewStyle } from "react-native";
import { Language, translate } from "../localization";
import { colors, radius, space, Tone, toneStyle, type } from "../theme";
import { CaseStatus, RiskBand } from "../cases";

/** Static symbol hidden from screen readers (`Design System` §4 line 181). */
export function HiddenSymbol({ symbol, color, sizeStyle }: { symbol: string; color: string; sizeStyle?: object }) {
  return (
    <Text importantForAccessibility="no" accessibilityElementsHidden style={[sizeStyle ?? type.caption, { color, fontWeight: "700" }]}>
      {symbol}
    </Text>
  );
}

/** Icon + word badge (`Design System` §1: never colour alone, never emoji). */
export function ToneBadge({
  tone,
  symbol,
  label,
  outline = false,
  bold = false,
}: {
  tone: Tone;
  symbol?: string;
  label: string;
  outline?: boolean;
  bold?: boolean;
}) {
  const { bg, fg, border } = toneStyle(tone);
  const textColor = outline && tone === "neutral" ? colors.ink : fg;
  return (
    <View
      style={[
        styles.badge,
        outline ? { backgroundColor: colors.surface, borderWidth: 1, borderColor: border } : { backgroundColor: bg },
      ]}
    >
      <View style={styles.badgeInner}>
        {symbol ? <HiddenSymbol symbol={symbol} color={textColor} /> : null}
        <Text style={[styles.badgeText, { color: textColor, fontWeight: bold ? "700" : "600" }]}>{label}</Text>
      </View>
    </View>
  );
}

export function StatusBadge({ status, lang }: { status: CaseStatus; lang: Language }) {
  const map: Record<CaseStatus, { tone: Tone; symbol: string; key: Parameters<typeof translate>[1] }> = {
    OPEN: { tone: "neutral", symbol: "○", key: "statusOpen" },
    IN_PROGRESS: { tone: "info", symbol: "◔", key: "statusInProgress" },
    PTP: { tone: "info", symbol: "◷", key: "statusPtp" },
    DISPUTED: { tone: "warn", symbol: "!", key: "statusDisputed" },
    PAID: { tone: "ok", symbol: "✓", key: "statusPaid" },
    CLOSED: { tone: "neutral", symbol: "▪", key: "statusClosed" },
  };
  const cfg = map[status] ?? map.OPEN;
  return <ToneBadge tone={cfg.tone} symbol={cfg.symbol} label={translate(lang, cfg.key)} />;
}

export function ScorePill({
  band,
  value,
  source,
  modelVersion,
  lang,
}: {
  band: RiskBand | null;
  value: number | null;
  source: "AI" | "RULES" | null;
  modelVersion?: number | null;
  lang: Language;
}) {
  if (value === null && !band) return null;
  const cfg =
    band === "HIGH" ? { tone: "bad" as Tone, sym: "▲", key: "bandHigh" as const }
    : band === "LOW" ? { tone: "ok" as Tone, sym: "–", key: "bandLow" as const }
    : { tone: "warn" as Tone, sym: "△", key: "bandMedium" as const };
  const label = `${translate(lang, cfg.key)} · ${value ?? "-"}`;
  const sourceLabel = source === "AI"
    ? `${translate(lang, "chipAi")}${modelVersion ? ` ${translate(lang, "versionPrefix")} ${modelVersion}` : ""}`
    : source === "RULES"
      ? `${translate(lang, "chipRules")}${modelVersion ? ` ${translate(lang, "versionPrefix")} ${modelVersion}` : ""}`
      : null;

  return (
    <View style={styles.rowWrap}>
      <ToneBadge tone={cfg.tone} symbol={cfg.sym} label={label} bold />
      {sourceLabel ? (
        <ToneBadge tone={source === "AI" ? "info" : "neutral"} symbol={source === "AI" ? "✦" : "≡"} label={sourceLabel} outline />
      ) : null}
    </View>
  );
}

/** Rule / warning / info banner (`Design System` §4). */
export function Banner({ tone, text }: { tone: "bad" | "warn" | "info"; text: string }) {
  const { bg, fg, border } = toneStyle(tone);
  const symbol = tone === "bad" ? "■" : tone === "warn" ? "▲" : "ℹ";
  return (
    <View style={[styles.banner, { backgroundColor: bg, borderColor: border }]} accessibilityRole="alert">
      <View style={styles.bannerInner}>
        <HiddenSymbol symbol={symbol} color={fg} />
        <Text style={[styles.bannerText, { color: fg }]}>{text}</Text>
      </View>
    </View>
  );
}

/** Honesty badges strip (`Design System` §1 rule 6). */
export function HonestyStrip({
  isSynthetic = true,
  demoMode = false,
  lang,
  extraTestMode = false,
}: {
  isSynthetic?: boolean;
  demoMode?: boolean;
  lang: Language;
  extraTestMode?: boolean;
}) {
  if (!isSynthetic && !demoMode && !extraTestMode) return null;
  return (
    <View style={styles.honestyRow}>
      {isSynthetic ? <ToneBadge tone="warn" symbol="◆" label={translate(lang, "syntheticData")} outline /> : null}
      {demoMode ? <ToneBadge tone="warn" symbol="◷" label={translate(lang, "simulatedTime")} /> : null}
      {extraTestMode ? <ToneBadge tone="warn" symbol="◆" label={translate(lang, "testMode")} /> : null}
    </View>
  );
}

/** Sticky header across non-tab screens (`Design System` §1 rule 6 + §3 48dp touch targets). */
export function ScreenHeader({
  title,
  lang,
  isSynthetic = true,
  demoMode = false,
  extraTestMode = false,
  onBack,
  rightSlot,
}: {
  title: string;
  lang: Language;
  isSynthetic?: boolean;
  demoMode?: boolean;
  extraTestMode?: boolean;
  onBack?: () => void;
  rightSlot?: React.ReactNode;
}) {
  return (
    <View style={styles.stickyHeader}>
      <View style={styles.topRow}>
        {onBack ? (
          <Pressable
            onPress={onBack}
            accessibilityRole="button"
            accessibilityLabel={translate(lang, "back")}
            style={styles.backBtn}
          >
            <Text style={styles.backText}>{`← ${translate(lang, "back")}`}</Text>
          </Pressable>
        ) : null}
        <Text style={onBack ? styles.topTitleSub : styles.topTitleMain} numberOfLines={1}>{title}</Text>
        {rightSlot}
      </View>
      <HonestyStrip isSynthetic={isSynthetic} demoMode={demoMode} extraTestMode={extraTestMode} lang={lang} />
    </View>
  );
}

/** Compact sync indicator (`minHeight >= 48dp`, static symbol + word). */
export function CompactSyncPill({
  online,
  pending,
  failed,
  running,
  lang,
  onPress,
}: {
  online: boolean;
  pending: number;
  failed: number;
  running: boolean;
  lang: Language;
  onPress: () => void;
}) {
  const tone: Tone = failed > 0 ? "bad" : !online ? "neutral" : pending > 0 ? "info" : "ok";
  const { bg, fg } = toneStyle(tone);
  const symbol = running ? "⟳" : failed > 0 ? "!" : !online ? "⊘" : pending > 0 ? "↑" : "✓";
  const countText = failed > 0 ? ` · ${failed}` : pending > 0 ? ` · ${pending}` : "";
  const statusText = running
    ? translate(lang, "syncing")
    : !online
      ? `${translate(lang, "offline")}${countText}`
      : pending > 0
        ? `${translate(lang, "pending")} ${pending}`
        : failed > 0
          ? `${translate(lang, "failed")} ${failed}`
          : translate(lang, "online");

  return (
    <Pressable
      onPress={onPress}
      style={[styles.syncPill, { backgroundColor: bg }]}
      accessibilityRole="button"
      accessibilityLabel={`${translate(lang, "syncTitle")}: ${statusText}`}
    >
      <HiddenSymbol symbol={symbol} color={fg} />
      <Text style={[styles.syncPillText, { color: fg }]}>{statusText}</Text>
    </Pressable>
  );
}

/** Design-system button: >=48dp (56dp tall), disabled uses solid neutral contrast (no opacity fade). */
export function ActionButton({
  label,
  onPress,
  variant = "primary",
  disabled = false,
  loading = false,
  tall = false,
  style,
}: {
  label: string;
  onPress: () => void;
  variant?: "primary" | "secondary" | "needsNetwork" | "danger";
  disabled?: boolean;
  loading?: boolean;
  tall?: boolean;
  style?: ViewStyle;
}) {
  const isNeedsNetwork = variant === "needsNetwork";
  const isMutedDisabled = disabled && !isNeedsNetwork;
  const bgStyle =
    isNeedsNetwork || isMutedDisabled ? { backgroundColor: colors.disabledBg, borderWidth: 1, borderColor: colors.lineControl }
    : variant === "secondary" ? { backgroundColor: colors.surface, borderWidth: 1, borderColor: colors.brand }
    : variant === "danger" ? { backgroundColor: colors.bad }
    : { backgroundColor: colors.brand };
  const textColor =
    isNeedsNetwork || isMutedDisabled ? colors.ink2
    : variant === "secondary" ? colors.brand
    : colors.white;

  return (
    <Pressable
      onPress={onPress}
      disabled={disabled || loading}
      accessibilityRole="button"
      accessibilityLabel={label}
      accessibilityState={{ disabled: disabled || loading || isNeedsNetwork }}
      style={[styles.button, tall ? styles.buttonTall : null, bgStyle, style]}
    >
      {loading ? (
        <ActivityIndicator color={textColor} />
      ) : (
        <View style={styles.btnInner}>
          {isNeedsNetwork ? <HiddenSymbol symbol="⊘" color={textColor} sizeStyle={type.body} /> : null}
          <Text style={[styles.buttonText, { color: textColor }]}>{label}</Text>
        </View>
      )}
    </Pressable>
  );
}

/** Shared form field with visible label, helper under input, and field-level error (`Design System` §4). */
export function FormField({
  label,
  helper,
  error,
  multiline = false,
  ...inputProps
}: {
  label: string;
  helper?: string;
  error?: string | null;
  multiline?: boolean;
} & TextInputProps) {
  return (
    <View style={styles.fieldWrap}>
      <Text style={styles.fieldLabel}>{label}</Text>
      <TextInput
        {...inputProps}
        multiline={multiline}
        accessibilityLabel={inputProps.accessibilityLabel ?? label}
        style={[
          styles.input,
          multiline ? styles.multiline : null,
          error ? styles.inputError : null,
          inputProps.style,
        ]}
      />
      {helper ? <Text style={styles.helperText}>{helper}</Text> : null}
      {error ? <Banner tone="bad" text={error} /> : null}
    </View>
  );
}

/** Shared 48dp+ radio option group (`OutcomeScreen`, `DisputeScreen`). */
export function RadioGroup<T extends string>({
  options,
  selected,
  onSelect,
}: {
  options: readonly { value: T; label: string }[];
  selected: T | null;
  onSelect: (val: T) => void;
}) {
  return (
    <View style={styles.radioList}>
      {options.map((opt) => {
        const checked = selected === opt.value;
        return (
          <Pressable
            key={opt.value}
            onPress={() => onSelect(opt.value)}
            accessibilityRole="radio"
            accessibilityLabel={opt.label}
            accessibilityState={{ checked }}
            style={[styles.radioRow, checked ? styles.radioSelected : null]}
          >
            <HiddenSymbol symbol={checked ? "●" : "○"} color={checked ? colors.brand : colors.ink2} sizeStyle={type.body} />
            <Text style={[styles.radioLabel, checked ? styles.radioLabelSelected : null]}>{opt.label}</Text>
          </Pressable>
        );
      })}
    </View>
  );
}

/** Native-script language picker (`Design System` §5: English · हिन्दी · मराठी). */
export function LanguagePicker({ language, onSelect }: { language: Language; onSelect: (lang: Language) => void }) {
  const choices: { code: Language; nativeLabel: string }[] = [
    { code: "en", nativeLabel: "English" },
    { code: "hi", nativeLabel: "हिन्दी" },
    { code: "mr", nativeLabel: "मराठी" },
  ];
  return (
    <View style={styles.langRow}>
      {choices.map((c) => {
        const active = language === c.code;
        return (
          <Pressable
            key={c.code}
            onPress={() => onSelect(c.code)}
            accessibilityRole="button"
            accessibilityLabel={c.nativeLabel}
            accessibilityState={{ selected: active }}
            style={[styles.langChip, active ? styles.langChipActive : null]}
          >
            <Text style={[styles.langChipText, active ? styles.langChipTextActive : null]}>{c.nativeLabel}</Text>
          </Pressable>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  rowWrap: { flexDirection: "row", flexWrap: "wrap", alignItems: "center", gap: space.s1 },
  badge: {
    borderRadius: radius.pill,
    paddingHorizontal: space.s2,
    paddingVertical: space.s1,
    alignSelf: "flex-start",
  },
  badgeInner: { flexDirection: "row", alignItems: "center", gap: space.s1 },
  badgeText: { ...type.caption, ...type.tabular },
  banner: {
    borderWidth: 1,
    borderRadius: radius.card,
    paddingHorizontal: space.s3,
    paddingVertical: space.s2,
    marginBottom: space.s3,
  },
  bannerInner: { flexDirection: "row", alignItems: "flex-start", gap: space.s2 },
  bannerText: { ...type.caption, fontWeight: "600", flex: 1 },
  honestyRow: { flexDirection: "row", flexWrap: "wrap", gap: space.s2, marginTop: space.s1 },
  stickyHeader: {
    backgroundColor: colors.surface,
    borderBottomWidth: 1,
    borderColor: colors.line,
    paddingHorizontal: space.s4,
    paddingVertical: space.s2,
  },
  topRow: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: space.s2, minHeight: space.s7 },
  topTitleMain: { ...type.title2, color: colors.ink, flex: 1 },
  topTitleSub: { ...type.title3, color: colors.ink, flex: 1 },
  backBtn: { minHeight: space.s7, justifyContent: "center", paddingRight: space.s2 },
  backText: { ...type.body, fontWeight: "600", color: colors.brand },
  syncPill: {
    minHeight: space.s7,
    borderRadius: radius.pill,
    paddingHorizontal: space.s3,
    flexDirection: "row",
    gap: space.s1,
    justifyContent: "center",
    alignItems: "center",
  },
  syncPillText: { ...type.caption, fontWeight: "600", ...type.tabular },
  button: {
    minHeight: space.s7,
    borderRadius: radius.card,
    paddingHorizontal: space.s4,
    paddingVertical: space.s2,
    alignItems: "center",
    justifyContent: "center",
  },
  buttonTall: { minHeight: 56 },
  btnInner: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: space.s2 },
  buttonText: { ...type.body, fontWeight: "600", textAlign: "center" },
  fieldWrap: { gap: space.s1, marginTop: space.s2 },
  fieldLabel: { ...type.caption, fontWeight: "600", color: colors.ink },
  helperText: { ...type.caption, color: colors.ink2 },
  input: {
    minHeight: space.s7,
    borderWidth: 1,
    borderColor: colors.lineControl,
    borderRadius: radius.card,
    backgroundColor: colors.surface,
    paddingHorizontal: space.s3,
    paddingVertical: space.s2,
    ...type.body,
    ...type.tabular,
    color: colors.ink,
  },
  inputError: { borderColor: colors.bad, borderWidth: 2 },
  multiline: { minHeight: 92, textAlignVertical: "top" },
  radioList: { gap: space.s2 },
  radioRow: {
    minHeight: space.s7,
    borderRadius: radius.card,
    borderWidth: 1,
    borderColor: colors.line,
    backgroundColor: colors.surface2,
    paddingHorizontal: space.s3,
    paddingVertical: space.s2,
    flexDirection: "row",
    alignItems: "center",
    gap: space.s2,
  },
  radioSelected: { borderColor: colors.brand, backgroundColor: colors.brandSoft },
  radioLabel: { ...type.body, color: colors.ink, flex: 1 },
  radioLabelSelected: { fontWeight: "600", color: colors.brand },
  langRow: { flexDirection: "row", flexWrap: "wrap", gap: space.s2 },
  langChip: {
    minWidth: 88,
    minHeight: space.s7,
    borderRadius: radius.pill,
    borderWidth: 1,
    borderColor: colors.lineControl,
    backgroundColor: colors.surface,
    paddingHorizontal: space.s3,
    justifyContent: "center",
    alignItems: "center",
  },
  langChipActive: { backgroundColor: colors.brand, borderColor: colors.brand },
  langChipText: { ...type.body, fontWeight: "600", color: colors.ink },
  langChipTextActive: { color: colors.white },
});
