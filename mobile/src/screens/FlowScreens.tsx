import React, { useState } from "react";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import { AuthError } from "../auth";
import { CaseDetailData, DisputeType, PaymentLink } from "../cases";
import { QrCode } from "../components/QrCode";
import { ActionButton, Banner, FormField, RadioGroup, ScreenHeader } from "../components/Ui";
import { addDaysIso, formatDate, formatInr, istDateIso } from "../format";
import { disputeLabel } from "../labels";
import { Language, translate } from "../localization";
import { call, enqueue, TokenSource } from "../sync";
import { colors, radius, space, type } from "../theme";

function validatePromiseAmount(raw: string, overduePaise: number, lang: Language): string | null {
  const parsed = Number(raw.trim());
  const paise = Math.round(parsed * 100);
  if (!Number.isFinite(parsed) || paise < 100 || paise > overduePaise) {
    return `${translate(lang, "promiseAmountError")} (${translate(lang, "promiseMaxHelper")} ${formatInr(overduePaise)}).`;
  }
  return null;
}

function validatePromiseDate(raw: string, minIso: string, maxIso: string, lang: Language): string | null {
  const clean = raw.trim();
  if (!/^\d{4}-\d{2}-\d{2}$/.test(clean) || clean < minIso || clean > maxIso) {
    return `${translate(lang, "promiseDateError")} (${formatDate(minIso, lang)} – ${formatDate(maxIso, lang)}).`;
  }
  return null;
}

/** M09 Promise to Pay (`R11-BR1`, `Wireframes.md` lines 248–265). */
export function PromiseScreen({
  detail,
  lang,
  onBack,
  onSaved,
}: {
  detail: CaseDetailData;
  lang: Language;
  onBack: () => void;
  onSaved: (msg: string) => void;
}) {
  const { item, borrower, effectiveNowMs, demoMode } = detail;
  const todayIst = istDateIso(effectiveNowMs);
  const maxDateIst = addDaysIso(todayIst, 30);

  const [rupees, setRupees] = useState(String(Math.max(1, Math.floor(item.overdueAmount / 100))));
  const [amountError, setAmountError] = useState<string | null>(null);
  const [dueDate, setDueDate] = useState(addDaysIso(todayIst, 3));
  const [dateError, setDateError] = useState<string | null>(null);
  const [words, setWords] = useState("");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  async function save() {
    if (saving) return;
    setErrorMsg(null);
    const amtErr = validatePromiseAmount(rupees, item.overdueAmount, lang);
    const dtErr = validatePromiseDate(dueDate, todayIst, maxDateIst, lang);
    setAmountError(amtErr);
    setDateError(dtErr);
    if (amtErr || dtErr) {
      setErrorMsg(amtErr ?? dtErr);
      return;
    }
    const paise = Math.round(Number(rupees.trim()) * 100);
    setSaving(true);
    try {
      const cleanWords = words.trim();
      await enqueue("PROMISE", item.id, {
        amount: paise,
        due_date: dueDate.trim(),
        ...(cleanWords ? { borrower_words: cleanWords } : {}),
      });
      onSaved(translate(lang, "promiseSavedNotice"));
    } catch {
      setErrorMsg(translate(lang, "storageUnavailable"));
    } finally {
      setSaving(false);
    }
  }

  return (
    <View style={styles.root}>
      <ScreenHeader
        title={`${translate(lang, "promiseTitle")} · ${borrower.name}`}
        lang={lang}
        isSynthetic={item.isSynthetic}
        demoMode={demoMode}
        onBack={onBack}
      />

      <ScrollView style={styles.scroll} contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled">
        {item.openPromiseDue ? <Banner tone="info" text={translate(lang, "promiseReplacesInfo")} /> : null}

        <View style={styles.card}>
          <FormField
            label={translate(lang, "promiseAmountLabel")}
            helper={`${translate(lang, "promiseMaxHelper")} ${formatInr(item.overdueAmount)}`}
            error={amountError}
            value={rupees}
            onChangeText={setRupees}
            onBlur={() => setAmountError(validatePromiseAmount(rupees, item.overdueAmount, lang))}
            keyboardType="decimal-pad"
          />

          <View style={styles.quickRow}>
            {[0, 3, 7].map((offset) => {
              const iso = addDaysIso(todayIst, offset);
              const active = dueDate === iso;
              return (
                <Pressable
                  key={offset}
                  onPress={() => {
                    setDueDate(iso);
                    setDateError(null);
                  }}
                  accessibilityRole="button"
                  accessibilityState={{ selected: active }}
                  style={[styles.quickChip, active ? styles.quickChipActive : null]}
                >
                  <Text style={[styles.quickChipText, active ? styles.quickChipTextActive : null]}>
                    {formatDate(iso, lang)}
                  </Text>
                </Pressable>
              );
            })}
          </View>

          <FormField
            label={translate(lang, "promiseDueDateLabel")}
            helper={`${translate(lang, "promiseDateHelper")} (${formatDate(todayIst, lang)} – ${formatDate(maxDateIst, lang)})`}
            error={dateError}
            value={dueDate}
            onChangeText={setDueDate}
            onBlur={() => setDateError(validatePromiseDate(dueDate, todayIst, maxDateIst, lang))}
            placeholder={todayIst}
            maxLength={10}
          />

          <FormField
            label={translate(lang, "promiseWordsLabel")}
            helper={translate(lang, "promiseWordsHelper")}
            value={words}
            onChangeText={setWords}
            multiline
            maxLength={1000}
          />
        </View>

        {errorMsg ? <Banner tone="bad" text={errorMsg} /> : null}
      </ScrollView>
      <View style={styles.bottomBar}>
        <ActionButton label={translate(lang, "savePromise")} tall loading={saving} onPress={() => void save()} />
      </View>
    </View>
  );
}

const DISPUTE_TYPES: readonly DisputeType[] = [
  "PAID_CLAIM", "AMOUNT_WRONG", "NOT_MY_LOAN", "AGENT_CONDUCT", "OTHER",
];

/** M10 Dispute (`R11-BR7`, `R11-BR8`, `Wireframes.md` lines 266–270). */
export function DisputeScreen({
  detail,
  initialType,
  lang,
  onBack,
  onSaved,
}: {
  detail: CaseDetailData;
  initialType?: DisputeType;
  lang: Language;
  onBack: () => void;
  onSaved: (msg: string) => void;
}) {
  const { item, borrower, demoMode } = detail;
  const [dtype, setDtype] = useState<DisputeType>(initialType ?? "PAID_CLAIM");
  const [note, setNote] = useState("");
  const [noteError, setNoteError] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  async function save() {
    if (saving) return;
    setErrorMsg(null);
    setNoteError(null);
    const trimmed = note.trim();
    if (dtype === "OTHER" && !trimmed) {
      const err = translate(lang, "disputeNoteRequiredError");
      setNoteError(err);
      setErrorMsg(err);
      return;
    }
    setSaving(true);
    try {
      await enqueue("DISPUTE", item.id, {
        type: dtype,
        ...(trimmed ? { note: trimmed } : {}),
      });
      onSaved(translate(lang, "disputeSavedNotice"));
    } catch {
      setErrorMsg(translate(lang, "storageUnavailable"));
    } finally {
      setSaving(false);
    }
  }

  return (
    <View style={styles.root}>
      <ScreenHeader
        title={`${translate(lang, "disputeTitle")} · ${borrower.name}`}
        lang={lang}
        isSynthetic={item.isSynthetic}
        demoMode={demoMode}
        onBack={onBack}
      />

      <ScrollView style={styles.scroll} contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled">
        <View style={styles.card}>
          <Text style={styles.sectionLabel}>{translate(lang, "disputeTypeLabel")}</Text>
          <RadioGroup
            options={DISPUTE_TYPES.map((value) => ({ value, label: disputeLabel(value, lang) }))}
            selected={dtype}
            onSelect={(next) => {
              setDtype(next);
              setErrorMsg(null);
              if (next !== "OTHER") setNoteError(null);
            }}
          />

          <FormField
            label={translate(lang, dtype === "OTHER" ? "disputeNoteRequired" : "disputeNoteLabel")}
            helper={translate(lang, "disputeNoteHelper")}
            error={noteError}
            value={note}
            onChangeText={setNote}
            onBlur={() => {
              if (dtype === "OTHER" && !note.trim()) setNoteError(translate(lang, "disputeNoteRequiredError"));
              else setNoteError(null);
            }}
            multiline
            maxLength={2000}
          />
        </View>

        {errorMsg ? <Banner tone="bad" text={errorMsg} /> : null}
      </ScrollView>
      <View style={styles.bottomBar}>
        <ActionButton label={translate(lang, "saveDispute")} tall loading={saving} onPress={() => void save()} />
      </View>
    </View>
  );
}

/** M08 Collect payment (R09-BR1, BR2). The QR tab works here; the Cash tab comes with TK-19. */
export function CollectScreen({
  detail,
  online,
  tokens,
  onSync,
  lang,
  onBack,
}: {
  detail: CaseDetailData;
  online: boolean;
  tokens: TokenSource;
  onSync: () => void;
  lang: Language;
  onBack: () => void;
}) {
  const { item, borrower, demoMode, compliance, paymentLinks } = detail;
  const [tab, setTab] = useState<"QR" | "CASH">("QR");
  const [amountRupees, setAmountRupees] = useState(String(item.overdueAmount / 100));
  const [created, setCreated] = useState<PaymentLink | null>(null);
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // The link of this visit, or the active link from the last sync. The synced copy wins: it has the newest status.
  const shown = created ?? paymentLinks.find((l) => l.status === "CREATED") ?? null;
  const link = shown && (paymentLinks.find((l) => l.id === shown.id) ?? shown);
  const active = link?.status === "CREATED" && Date.parse(link.expire_by) > Date.now() ? link : null;

  const showQr = async () => {
    const paise = Math.round(Number(amountRupees.trim()) * 100);
    if (!Number.isFinite(paise) || paise < 100 || paise > item.overdueAmount) {
      setError(`${translate(lang, "amountRangeError")} (${formatInr(item.overdueAmount)}).`);
      return;
    }
    setError(null);
    setCreating(true);
    try {
      setCreated(await call<PaymentLink>(tokens, "POST", `/cases/${item.id}/payment-links`, { amount: paise, purpose: "QR" }));
      onSync();
    } catch (e) {
      const code = e instanceof AuthError ? e.code : "";
      setError(translate(lang,
        code === "NETWORK" ? "networkError"
        : ["STATUS_LOCKED", "OUT_OF_RANGE", "FORBIDDEN"].includes(code) ? "linkRefused"
        : "linkFailed"));
    } finally {
      setCreating(false);
    }
  };

  return (
    <View style={styles.root}>
      <ScreenHeader
        title={`${translate(lang, "collectTitle")} · ${borrower.name}`}
        lang={lang}
        isSynthetic={item.isSynthetic}
        demoMode={demoMode}
        extraTestMode
        onBack={onBack}
      />

      <ScrollView style={styles.scroll} contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled">
        <View style={styles.card}>
          <Text style={styles.sectionLabel}>{translate(lang, "overdueLabel")}</Text>
          <Text style={styles.figure}>{formatInr(item.overdueAmount)}</Text>

          <View style={styles.quickRow}>
            {(["QR", "CASH"] as const).map((m) => {
              const selected = tab === m;
              return (
                <Pressable
                  key={m}
                  onPress={() => setTab(m)}
                  accessibilityRole="button"
                  accessibilityState={{ selected }}
                  style={[styles.segmentBtn, selected ? styles.segmentActive : null]}
                >
                  <Text style={[styles.segmentText, selected ? styles.segmentTextActive : null]}>
                    {translate(lang, m === "QR" ? "tabQrLink" : "tabCash")}
                  </Text>
                </Pressable>
              );
            })}
          </View>

          {link?.status === "PAID" ? <Banner tone="info" text={translate(lang, "paymentReceived")} /> : null}

          {tab === "QR" && compliance.canAct ? (
            <>
              <FormField
                label={translate(lang, "amountRupeesLabel")}
                helper={translate(lang, "amountRupeesHelper")}
                error={error}
                value={amountRupees}
                onChangeText={setAmountRupees}
                keyboardType="decimal-pad"
              />
              <ActionButton
                label={online ? translate(lang, "showQrAction") : `${translate(lang, "showQrAction")} · ${translate(lang, "needsNetwork")}`}
                variant={online ? "primary" : "needsNetwork"}
                disabled={!online}
                loading={creating}
                onPress={() => void showQr()}
              />
            </>
          ) : null}

          {tab === "CASH" ? (
            <View style={styles.cashBox}>
              <Banner tone="info" text={translate(lang, "cashPhaseNote")} />
              <Text style={styles.helperText}>{translate(lang, "cashLimitNotice")}</Text>
              <ActionButton
                label={`${translate(lang, "recordCashAction")} (${translate(lang, "comingLater")})`}
                variant="secondary"
                disabled
                onPress={() => undefined}
              />
            </View>
          ) : null}
        </View>

        {tab === "QR" && active && !creating ? (
          <View style={styles.card}>
            <Text style={styles.figure}>{formatInr(active.amount)}</Text>
            <QrCode value={active.short_url} label={translate(lang, "qrLabel")} />
            <Text style={styles.helperText}>{translate(lang, "qrHelp")}</Text>
            <Banner tone="warn" text={translate(lang, "paymentPending")} />
            <ActionButton
              label={translate(lang, "checkPayment")}
              variant={online ? "secondary" : "needsNetwork"}
              disabled={!online}
              onPress={onSync}
            />
          </View>
        ) : null}
      </ScrollView>
      <View style={styles.bottomBar}>
        <ActionButton label={translate(lang, "back")} variant="secondary" tall onPress={onBack} />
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
  sectionLabel: { ...type.caption, fontWeight: "600", color: colors.ink2 },
  figure: { ...type.figure, color: colors.ink },
  helperText: { ...type.caption, color: colors.ink2 },
  quickRow: { flexDirection: "row", flexWrap: "wrap", gap: space.s2, marginTop: space.s2 },
  quickChip: {
    minHeight: space.s7,
    borderRadius: radius.pill,
    borderWidth: 1,
    borderColor: colors.lineControl,
    backgroundColor: colors.surface2,
    paddingHorizontal: space.s3,
    justifyContent: "center",
    alignItems: "center",
  },
  quickChipActive: { backgroundColor: colors.brand, borderColor: colors.brand },
  quickChipText: { ...type.caption, ...type.tabular, fontWeight: "600", color: colors.ink },
  quickChipTextActive: { color: colors.white },
  segmentBtn: {
    flex: 1,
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
  segmentText: { ...type.body, fontWeight: "600", color: colors.ink },
  segmentTextActive: { color: colors.white },
  cashBox: { gap: space.s2, marginTop: space.s2 },
  bottomBar: {
    backgroundColor: colors.surface,
    borderTopWidth: 1,
    borderColor: colors.line,
    padding: space.s3,
  },
});
