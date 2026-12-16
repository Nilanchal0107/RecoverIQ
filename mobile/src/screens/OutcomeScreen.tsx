import React, { useState } from "react";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import * as Crypto from "expo-crypto";
import { CaseDetailData, OutcomeResult, WhoReached } from "../cases";
import { ActionButton, Banner, FormField, RadioGroup, ScreenHeader } from "../components/Ui";
import { addDaysIso, formatDate, istDateIso, istHhMm, toIstTimestamp } from "../format";
import { resultLabel, whoLabel } from "../labels";
import { Language, translate } from "../localization";
import { enqueue } from "../sync";
import { colors, radius, space, type } from "../theme";

const WHO_CODES: readonly WhoReached[] = [
  "BORROWER", "GUARANTOR", "OTHER_PERSON", "NO_ANSWER", "UNREACHABLE",
  "WRONG_NUMBER", "NOBODY_HOME", "ADDRESS_NOT_FOUND", "SHIFTED",
];

const RESULT_CODES: readonly OutcomeResult[] = [
  "PROMISED", "PAID_NOW", "CLAIMS_PAID", "DISPUTE", "CALLBACK", "REFUSED", "HARDSHIP",
];

function validateCallbackHhMm(
  raw: string,
  day: "today" | "tomorrow",
  window: { start: string; end: string },
  effectiveNowMs: number,
  lang: Language,
): string | null {
  const trimmed = raw.trim();
  if (!/^([01]\d|2[0-3]):([0-5]\d)$/.test(trimmed) || trimmed < window.start || trimmed >= window.end) {
    return `${translate(lang, "outcomeCallbackInvalidError")} (${window.start}–${window.end}).`;
  }
  if (day === "today" && trimmed <= istHhMm(effectiveNowMs)) {
    return translate(lang, "outcomeCallbackPastError");
  }
  return null;
}

export function OutcomeScreen({
  detail,
  mode,
  visitId,
  contactAttemptId,
  lang,
  onBack,
  onSaved,
}: {
  detail: CaseDetailData;
  mode: "CALL" | "VISIT";
  visitId?: string | null;
  contactAttemptId?: string | null;
  lang: Language;
  onBack: () => void;
  onSaved: (result: OutcomeResult | null) => void;
}) {
  const { item, borrower, contactWindow, effectiveNowMs, demoMode } = detail;
  const [who, setWho] = useState<WhoReached | null>(null);
  const [result, setResult] = useState<OutcomeResult | null>(null);
  const [callbackDay, setCallbackDay] = useState<"today" | "tomorrow">("tomorrow");
  const [callbackTime, setCallbackTime] = useState(contactWindow.start);
  const [callbackFieldError, setCallbackFieldError] = useState<string | null>(null);
  const [note, setNote] = useState("");
  const [noteFieldError, setNoteFieldError] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const reachedPerson = who === "BORROWER" || who === "GUARANTOR";
  const todayIst = istDateIso(effectiveNowMs);
  const tomorrowIso = addDaysIso(todayIst, 1);

  function selectWho(next: WhoReached) {
    setWho(next);
    setErrorMsg(null);
    setCallbackFieldError(null);
    setNoteFieldError(null);
    if (next !== "BORROWER" && next !== "GUARANTOR") setResult(null);
  }

  async function save() {
    if (saving) return;
    setErrorMsg(null);
    setCallbackFieldError(null);
    setNoteFieldError(null);

    if (!who) {
      setErrorMsg(translate(lang, "outcomeWhoRequiredError"));
      return;
    }
    if (reachedPerson && !result) {
      setErrorMsg(translate(lang, "outcomeResultRequiredError"));
      return;
    }

    let callbackAt: string | undefined;
    if (reachedPerson && result === "CALLBACK") {
      const cbErr = validateCallbackHhMm(callbackTime, callbackDay, contactWindow, effectiveNowMs, lang);
      if (cbErr) {
        setCallbackFieldError(cbErr);
        setErrorMsg(cbErr);
        return;
      }
      callbackAt = toIstTimestamp(callbackDay === "today" ? todayIst : tomorrowIso, callbackTime.trim());
    }

    const trimmedNote = note.trim();
    if (reachedPerson && result === "HARDSHIP" && !trimmedNote) {
      const nErr = translate(lang, "outcomeHardshipNoteError");
      setNoteFieldError(nErr);
      setErrorMsg(nErr);
      return;
    }

    setSaving(true);
    try {
      const refUuid = Crypto.randomUUID();
      const payload: Record<string, unknown> = {
        ...(mode === "CALL"
          ? { contact_attempt_id: contactAttemptId ?? refUuid }
          : { visit_id: visitId ?? refUuid }),
        who_reached: who,
        ...(reachedPerson && result ? { result } : {}),
        ...(callbackAt ? { callback_at: callbackAt } : {}),
        ...(result === "HARDSHIP" && trimmedNote ? { note: trimmedNote } : {}),
      };
      await enqueue("OUTCOME", item.id, payload);
      onSaved(reachedPerson ? result : null);
    } catch {
      setErrorMsg(translate(lang, "storageUnavailable"));
    } finally {
      setSaving(false);
    }
  }

  return (
    <View style={styles.root}>
      <ScreenHeader
        title={`${translate(lang, "outcomeTitle")} · ${translate(lang, mode === "CALL" ? "outcomeModeCall" : "outcomeModeVisit")} · ${borrower.name}`}
        lang={lang}
        isSynthetic={item.isSynthetic}
        demoMode={demoMode}
        onBack={onBack}
      />

      <ScrollView style={styles.scroll} contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled">
        <View style={styles.card}>
          <Text style={styles.stepTitle}>{translate(lang, "stepWhoReached")}</Text>
          <RadioGroup
            options={WHO_CODES.map((code) => ({ value: code, label: whoLabel(code, lang) }))}
            selected={who}
            onSelect={selectWho}
          />
        </View>

        {who === "OTHER_PERSON" ? <Banner tone="warn" text={translate(lang, "confidentialityWarning")} /> : null}

        {reachedPerson ? (
          <View style={styles.card}>
            <Text style={styles.stepTitle}>{translate(lang, "stepResult")}</Text>
            <RadioGroup
              options={RESULT_CODES.map((code) => ({ value: code, label: resultLabel(code, lang) }))}
              selected={result}
              onSelect={(next) => {
                setResult(next);
                setErrorMsg(null);
                setCallbackFieldError(null);
                setNoteFieldError(null);
              }}
            />

            {result === "CALLBACK" ? (
              <View style={styles.subBox}>
                <View style={styles.segmentRow}>
                  {([
                    { id: "today" as const, label: `${translate(lang, "callbackDateToday")} (${formatDate(todayIst, lang)})` },
                    { id: "tomorrow" as const, label: `${translate(lang, "callbackDateTomorrow")} (${formatDate(tomorrowIso, lang)})` },
                  ]).map((day) => {
                    const active = callbackDay === day.id;
                    return (
                      <Pressable
                        key={day.id}
                        onPress={() => {
                          setCallbackDay(day.id);
                          setCallbackFieldError(null);
                        }}
                        accessibilityRole="button"
                        accessibilityState={{ selected: active }}
                        style={[styles.segmentBtn, active ? styles.segmentActive : null]}
                      >
                        <Text style={[styles.segmentText, active ? styles.segmentTextActive : null]}>{day.label}</Text>
                      </Pressable>
                    );
                  })}
                </View>

                <FormField
                  label={translate(lang, "callbackTimeLabel")}
                  helper={`${translate(lang, "callbackHelper")}: ${contactWindow.start}–${contactWindow.end}`}
                  error={callbackFieldError}
                  value={callbackTime}
                  onChangeText={setCallbackTime}
                  onBlur={() => setCallbackFieldError(validateCallbackHhMm(callbackTime, callbackDay, contactWindow, effectiveNowMs, lang))}
                  placeholder={contactWindow.start}
                  keyboardType="numbers-and-punctuation"
                  maxLength={5}
                />
              </View>
            ) : null}

            {/* Per Wireframes.md M06: note is specifically required & shown when Hardship is chosen. */}
            {result === "HARDSHIP" ? (
              <View style={styles.subBox}>
                <FormField
                  label={translate(lang, "outcomeNoteRequired")}
                  helper={translate(lang, "outcomeNoteHelper")}
                  error={noteFieldError}
                  value={note}
                  onChangeText={setNote}
                  onBlur={() => setNoteFieldError(note.trim() ? null : translate(lang, "outcomeHardshipNoteError"))}
                  multiline
                  maxLength={2000}
                />
              </View>
            ) : null}
          </View>
        ) : null}

        {errorMsg ? <Banner tone="bad" text={errorMsg} /> : null}
      </ScrollView>

      <View style={styles.bottomBar}>
        <ActionButton label={translate(lang, "saveOutcome")} tall loading={saving} onPress={() => void save()} />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: colors.bg },
  scroll: { flex: 1 },
  content: { padding: space.s4, paddingBottom: space.s6 },
  card: {
    backgroundColor: colors.surface,
    borderRadius: radius.card,
    borderWidth: 1,
    borderColor: colors.line,
    padding: space.s4,
    marginBottom: space.s3,
    gap: space.s2,
  },
  stepTitle: { ...type.title3, color: colors.ink, marginBottom: space.s1 },
  subBox: { marginTop: space.s2, gap: space.s1 },
  segmentRow: { flexDirection: "row", flexWrap: "wrap", gap: space.s2, marginBottom: space.s1 },
  segmentBtn: {
    flex: 1,
    minWidth: "45%",
    minHeight: space.s7,
    borderRadius: radius.card,
    borderWidth: 1,
    borderColor: colors.lineControl,
    backgroundColor: colors.surface,
    justifyContent: "center",
    alignItems: "center",
    paddingHorizontal: space.s2,
  },
  segmentActive: { backgroundColor: colors.brand, borderColor: colors.brand },
  segmentText: { ...type.caption, ...type.tabular, fontWeight: "600", color: colors.ink, textAlign: "center" },
  segmentTextActive: { color: colors.white },
  bottomBar: {
    backgroundColor: colors.surface,
    borderTopWidth: 1,
    borderColor: colors.line,
    padding: space.s3,
  },
});
