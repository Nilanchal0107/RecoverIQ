import React, { useEffect, useRef, useState } from "react";
import { ActivityIndicator, ScrollView, StyleSheet, Text, View } from "react-native";
import { AuthError } from "../auth";
import { CaseDetailData } from "../cases";
import { ActionButton, Banner, ScreenHeader, ToneBadge } from "../components/Ui";
import { formatDateTime } from "../format";
import { Language, translate } from "../localization";
import { apiCall, TokenSource } from "../sync";
import { colors, radius, space, type } from "../theme";

type StartCallResponse = {
  call_session_id: string;
  contact_attempt_id: string;
  masked_number: string;
  recording_notice: boolean;
  recording_notice_text?: string;
  simulated?: boolean;
  warnings?: { rule_id: string; message: string }[];
};

type EndCallResponse = {
  call_duration_s: number;
  recording_id: string;
  retain_until: string;
  contact_attempt_id: string;
};

function formatElapsed(sec: number): string {
  const m = String(Math.floor(sec / 60)).padStart(2, "0");
  const s = String(sec % 60).padStart(2, "0");
  return `${m}:${s}`;
}

/** M05 Bridged Call: dials via Compliance Guard & mock TelephonyProvider, plays recording notice, never exposes raw phone (`R15-AC8`, `CR-02`). */
export function CallScreen({
  detail,
  tokens,
  lang,
  onBack,
  onEnded,
}: {
  detail: CaseDetailData;
  tokens: TokenSource;
  lang: Language;
  onBack: () => void;
  onEnded: (contactAttemptId: string, noticeToast: string) => void;
}) {
  const { item, borrower, demoMode, warnings: caseWarnings } = detail;
  const [phase, setPhase] = useState<"starting" | "active" | "ending" | "blocked">("starting");
  const [session, setSession] = useState<StartCallResponse | null>(null);
  const [elapsedS, setElapsedS] = useState(0);
  const [errorText, setErrorText] = useState<string | null>(null);
  const [blockedRules, setBlockedRules] = useState<string[]>([]);
  const mountedRef = useRef(true);
  const tokensRef = useRef(tokens);
  tokensRef.current = tokens;

  useEffect(() => {
    mountedRef.current = true;
    (async () => {
      try {
        const res = await apiCall<StartCallResponse>(tokensRef.current, "POST", "/calls", { case_id: item.id });
        if (!mountedRef.current) return;
        setSession(res);
        setPhase("active");
      } catch (e) {
        if (!mountedRef.current) return;
        setPhase("blocked");
        if (e instanceof AuthError) {
          setBlockedRules(e.ruleIds);
          setErrorText(e.detail ?? translate(lang, "callBlockedTitle"));
        } else {
          setErrorText(translate(lang, "serverError"));
        }
      }
    })();
    return () => {
      mountedRef.current = false;
    };
  }, [item.id, lang]);

  useEffect(() => {
    if (phase !== "active") return;
    const timer = setInterval(() => setElapsedS((s) => s + 1), 1000);
    return () => clearInterval(timer);
  }, [phase]);

  async function hangUp() {
    if (!session || phase !== "active") return;
    setPhase("ending");
    setErrorText(null);
    try {
      const ended = await apiCall<EndCallResponse>(
        tokensRef.current,
        "POST",
        `/calls/${encodeURIComponent(session.call_session_id)}/end`,
        { duration_s: Math.max(1, elapsedS) },
      );
      if (!mountedRef.current) return;
      onEnded(
        ended.contact_attempt_id,
        `${translate(lang, "callRetainSaved")} (${formatDateTime(ended.retain_until, lang)})`,
      );
    } catch (e) {
      if (!mountedRef.current) return;
      setPhase("active");
      setErrorText(e instanceof AuthError && e.detail ? e.detail : translate(lang, "serverError"));
    }
  }

  const serverWarnings = session?.warnings ?? [];

  return (
    <View style={styles.root}>
      <ScreenHeader
        title={`${translate(lang, "callTitle")} · ${borrower.name}`}
        lang={lang}
        isSynthetic={item.isSynthetic}
        demoMode={demoMode}
        onBack={phase === "ending" ? undefined : onBack}
      />

      <ScrollView style={styles.scroll} contentContainerStyle={styles.content}>
        <View style={styles.badgeRow}>
          <ToneBadge tone="info" symbol="☎" label={translate(lang, "callDemoSimulated")} />
          <ToneBadge tone="neutral" symbol="■" label={translate(lang, "callNumberHiddenLabel")} outline />
        </View>

        {caseWarnings.some((w) => w.kind === "CR18") ? (
          <Banner tone="warn" text={translate(lang, "tamilNaduBanner")} />
        ) : null}
        {serverWarnings
          .filter((w) => w.rule_id !== "CR-18")
          .map((w, idx) => (
            <Banner key={`${w.rule_id}-${idx}`} tone="warn" text={`${w.rule_id}: ${w.message}`} />
          ))}

        <View style={styles.card}>
          <Text style={styles.sectionLabel}>{translate(lang, "callNumberHiddenLabel")}</Text>
          <Text style={styles.maskedNumber}>
            {session?.masked_number ?? "••••••••••"}
          </Text>
          <Banner tone="info" text={session?.recording_notice_text ?? translate(lang, "callRecordingNotice")} />

          {phase === "starting" ? (
            <View style={styles.statusRow}>
              <ActivityIndicator color={colors.brand} />
              <Text style={styles.statusText}>{translate(lang, "callStarting")}</Text>
            </View>
          ) : null}

          {phase === "active" || phase === "ending" ? (
            <View style={styles.timerBox}>
              <Text style={styles.timerValue}>{formatElapsed(elapsedS)}</Text>
              <Text style={styles.statusText}>
                {phase === "ending" ? translate(lang, "callEnding") : translate(lang, "callActiveStatus")}
              </Text>
            </View>
          ) : null}
        </View>

        {phase === "blocked" && errorText ? (
          <Banner
            tone="bad"
            text={`${translate(lang, "callBlockedTitle")}${blockedRules.length ? ` (${blockedRules.join(", ")})` : ""}: ${errorText}`}
          />
        ) : errorText ? (
          <Banner tone="bad" text={errorText} />
        ) : null}
      </ScrollView>

      <View style={styles.bottomBar}>
        {phase === "blocked" ? (
          <ActionButton label={translate(lang, "back")} variant="secondary" tall onPress={onBack} />
        ) : (
          <ActionButton
            label={translate(lang, "callEndAndOutcome")}
            variant="danger"
            tall
            loading={phase === "ending"}
            disabled={phase !== "active"}
            onPress={() => void hangUp()}
          />
        )}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: colors.bg },
  scroll: { flex: 1 },
  content: { padding: space.s4, paddingBottom: space.s6, gap: space.s3 },
  badgeRow: { flexDirection: "row", flexWrap: "wrap", gap: space.s2 },
  card: {
    backgroundColor: colors.surface,
    borderRadius: radius.card,
    borderWidth: 1,
    borderColor: colors.line,
    padding: space.s5,
    gap: space.s3,
  },
  sectionLabel: { ...type.caption, color: colors.ink2, fontWeight: "700", textTransform: "uppercase" },
  maskedNumber: { ...type.title2, ...type.tabular, color: colors.ink },
  statusRow: { flexDirection: "row", alignItems: "center", gap: space.s2, paddingVertical: space.s2 },
  statusText: { ...type.body, color: colors.ink2 },
  timerBox: { alignItems: "center", paddingVertical: space.s3, gap: space.s1 },
  timerValue: { ...type.figure, ...type.tabular, color: colors.brand },
  bottomBar: {
    backgroundColor: colors.surface,
    borderTopWidth: 1,
    borderColor: colors.line,
    padding: space.s3,
  },
});
