import React, { useEffect, useRef, useState } from "react";
import { StyleSheet, Text, View } from "react-native";
import * as Crypto from "expo-crypto";
import { AuthError } from "../auth";
import { cashRefusal, parseRupees, provisionalNumber } from "../cash";
import { AgentProfileData, CaseDetailData, readAgentProfile, readAppClockAndDemo } from "../cases";
import { ActionButton, Banner, FormField } from "../components/Ui";
import { formatDateTime, formatInr } from "../format";
import { Language, translate, TranslationKey } from "../localization";
import { readFixFromDevice } from "../location";
import { call, enqueue, TokenSource } from "../sync";
import { colors, space, type } from "../theme";
import { CapturedFix } from "../visit";

type Dues = { principal: number; interest: number; penal: number; penalReason: string | null; total: number };
type Receipt = { id: string; amount: number; takenAt: string; dues: Dues; agent: AgentProfileData | null };

/**
 * M08, cash tab (R09-BR3 to R09-BR5). Three steps: check the amount, take and count the money, show the receipt.
 * The check comes before the agent takes the money. After that, the phone always records the cash.
 */
export function CashPanel({
  detail,
  online,
  tokens,
  lang,
  onRecorded,
}: {
  detail: CaseDetailData;
  online: boolean;
  tokens: TokenSource;
  lang: Language;
  onRecorded: () => void;
}) {
  const { item, borrower, loan, cashLimit, cashToday, compliance } = detail;
  const t = (key: TranslationKey) => translate(lang, key);
  const [rupees, setRupees] = useState("");
  const [checked, setChecked] = useState<{ amount: number; byServer: boolean } | null>(null);
  const [receipt, setReceipt] = useState<Receipt | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const cashId = useRef(Crypto.randomUUID()); // one id for one hand-over, so two taps make one payment
  const fix = useRef<Promise<CapturedFix> | null>(null);
  const mounted = useRef(true);
  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);

  const refusalText = (why: "RANGE" | "LIMIT") =>
    why === "RANGE" ? `${t("cashRangeError")} (${formatInr(item.overdueAmount)}).` : t("cashLimitRefused");

  async function check() {
    if (busy) return;
    setError(null);
    const amount = parseRupees(rupees);
    const why = cashRefusal({ amount, overdue: item.overdueAmount, limit: cashLimit, takenToday: cashToday });
    if (why) {
      setError(refusalText(why));
      return;
    }
    setBusy(true);
    let byServer = false;
    try {
      if (online) {
        await call(tokens, "POST", `/cases/${item.id}/cash-check`, { amount });
        byServer = true;
      }
    } catch (e) {
      const code = e instanceof AuthError ? e.code : "";
      if (code !== "NETWORK") {
        setError(
          code === "RULE_BLOCKED" ? t("cashLimitRefused")
          : code === "OUT_OF_RANGE" ? refusalText("RANGE")
          : code === "STATUS_LOCKED" || code === "FORBIDDEN" ? t("cashRefused")
          : t("cashCheckFailed"),
        );
        return;
      }
    } finally {
      setBusy(false);
    }
    fix.current = readFixFromDevice(); // it can take 20 s, so it starts while the agent counts the money
    setChecked({ amount, byServer });
  }

  async function record() {
    if (busy || !checked) return;
    setBusy(true);
    setError(null);
    try {
      const at = new Date().toISOString();
      const position = await (fix.current ?? readFixFromDevice());
      const located = position.lat !== null && position.lng !== null && position.accuracyM !== null;
      // The server counts from the GPS time too. The local copy is on the business clock, as the pulled copy is.
      const { effectiveNowMs } = await readAppClockAndDemo();
      const takenAt = new Date(Date.parse(position.gpsTimeIso ?? at) + (effectiveNowMs - Date.now())).toISOString();
      const agent = await readAgentProfile();
      await enqueue(
        "CASH",
        item.id,
        {
          amount: checked.amount,
          collected_at: at,
          ...(located ? { lat: position.lat, lng: position.lng, accuracy_m: position.accuracyM } : {}),
        },
        position.gpsTimeIso,
        position.uptimeMs,
        cashId.current,
        { source: "CASH", state: "PROVISIONAL", collected_at: takenAt },
        at,
      );
      onRecorded();
      if (!mounted.current) return;
      setReceipt({
        id: cashId.current,
        amount: checked.amount,
        takenAt,
        agent,
        dues: {
          principal: loan.overduePrincipal,
          interest: loan.overdueInterest,
          penal: loan.penalCharges,
          penalReason: loan.penalReason,
          total: item.overdueAmount,
        },
      });
    } catch {
      if (mounted.current) setError(t("storageUnavailable"));
    } finally {
      if (mounted.current) setBusy(false);
    }
  }

  if (receipt) return <ProvisionalReceipt receipt={receipt} detail={detail} lang={lang} />;
  if (!compliance.canAct) return <Banner tone="warn" text={t("cashRefused")} />;

  if (checked) {
    return (
      <View style={styles.box}>
        <Text style={styles.label}>{t("cashCountLabel")}</Text>
        <Text style={styles.figure}>{formatInr(checked.amount)}</Text>
        <Text style={styles.helper}>{`${t("cashCountHelp")} ${borrower.name}`}</Text>
        {checked.byServer ? null : <Banner tone="warn" text={t("cashOfflineCheck")} />}
        {error ? <Banner tone="bad" text={error} /> : null}
        <ActionButton label={t("cashConfirmAction")} tall loading={busy} onPress={() => void record()} />
        <ActionButton label={t("cashChangeAmount")} variant="secondary" disabled={busy} onPress={() => setChecked(null)} />
      </View>
    );
  }

  return (
    <View style={styles.box}>
      {item.pendingAmount > 0 ? (
        <Banner tone="info" text={`${t("cashPendingNotice")} ${formatInr(item.pendingAmount)}`} />
      ) : null}
      <FormField
        label={t("amountRupeesLabel")}
        helper={t("cashLimitNotice")}
        error={error}
        value={rupees}
        onChangeText={setRupees}
        keyboardType="decimal-pad"
      />
      <ActionButton label={t("recordCashAction")} loading={busy} onPress={() => void check()} />
    </View>
  );
}

/** The content of B03 on the phone, with no network (R09-BR4). */
function ProvisionalReceipt({ receipt, detail, lang }: { receipt: Receipt; detail: CaseDetailData; lang: Language }) {
  const t = (key: TranslationKey) => translate(lang, key);
  const { agent, dues } = receipt;
  const rows: [string, string][] = [
    [t("receiptNumber"), provisionalNumber(receipt.id)],
    [t("receiptLender"), agent?.lender_name ?? "—"],
    [t("receiptBorrower"), detail.borrower.name],
    [t("receiptLoan"), `•••• ${detail.loan.last4}`],
    [t("receiptMode"), t("payCash")],
    [t("receiptTime"), formatDateTime(receipt.takenAt, lang)],
    [t("receiptAgent"), agent ? `${agent.agent_name} · ${agent.id_card_no}` : "—"],
  ];
  const before: [string, string][] = [
    [t("principalLabel"), formatInr(dues.principal)],
    [t("interestLabel"), formatInr(dues.interest)],
    [t("overdueLabel"), formatInr(dues.total)],
    [`${t("penalLabel")}${dues.penalReason ? ` (${dues.penalReason})` : ""}`, formatInr(dues.penal)],
  ];
  return (
    <View style={styles.box} accessibilityLiveRegion="polite">
      <Banner tone="warn" text={t("receiptProvisional")} />
      <Text style={styles.figure}>{formatInr(receipt.amount)}</Text>
      <Text style={styles.helper}>{t("receiptShow")}</Text>
      {rows.map(([k, v]) => <Row key={k} name={k} value={v} />)}
      <Text style={styles.label}>{t("receiptDuesBefore")}</Text>
      {before.map(([k, v]) => <Row key={k} name={k} value={v} />)}
      <Text style={styles.body}>{t("receiptFollows")}</Text>
      {agent ? <Text style={styles.helper}>{`${t("receiptGrievance")}: ${agent.gro_name}, ${agent.gro_phone}`}</Text> : null}
      {detail.item.isSynthetic ? <Text style={styles.label}>SYNTHETIC DEMO DATA</Text> : null}
    </View>
  );
}

function Row({ name, value }: { name: string; value: string }) {
  return (
    <View style={styles.row}>
      <Text style={styles.helper}>{name}</Text>
      <Text style={styles.value}>{value}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  box: { gap: space.s2, marginTop: space.s2 },
  label: { ...type.caption, fontWeight: "600", color: colors.ink2 },
  figure: { ...type.figure, color: colors.ink },
  helper: { ...type.caption, color: colors.ink2, flexShrink: 1 },
  body: { ...type.body, color: colors.ink },
  row: { flexDirection: "row", justifyContent: "space-between", gap: space.s3 },
  value: { ...type.caption, ...type.tabular, fontWeight: "600", color: colors.ink, flexShrink: 1, textAlign: "right" },
});
