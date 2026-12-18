import React, { useState } from "react";
import { Pressable, RefreshControl, ScrollView, StyleSheet, Text, View } from "react-native";
import { CaseDetailData, TimelineEntry } from "../cases";
import {
  ActionButton, Banner, CompactSyncPill, ScreenHeader, ScorePill, StatusBadge, ToneBadge,
} from "../components/Ui";
import {
  addDaysIso, formatDate, formatDateTime, formatDaysOverdue, formatInr, formatIstTime, istDateIso, istHhMm, renderScoreReason, toIstTimestamp,
} from "../format";
import {
  accuracyBandLabel, channelLabel, disputeLabel, fixSourceLabel, formatBucket,
  resultLabel, taskKindLabel, templateLabel, visitFlagLabel, whoLabel,
} from "../labels";
import { TRANSCRIBE_ATTEMPTS } from "../notes";
import { Language, translate } from "../localization";
import { enqueue, SyncCounts } from "../sync";
import { colors, radius, space, type } from "../theme";

function langName(code: "en" | "hi" | "mr", appLang: Language): string {
  if (code === "hi") return translate(appLang, "langHi");
  if (code === "mr") return translate(appLang, "langMr");
  return translate(appLang, "langEn");
}

function sentimentLabel(band: "NEGATIVE" | "NEUTRAL" | "POSITIVE" | null, appLang: Language): string {
  if (band === "NEGATIVE") return translate(appLang, "sentimentNegative");
  if (band === "NEUTRAL") return translate(appLang, "sentimentNeutral");
  if (band === "POSITIVE") return translate(appLang, "sentimentPositive");
  return translate(appLang, "sentimentNone");
}

function renderTimelineContent(entry: TimelineEntry, lang: Language): { title: string; subtitle: string } {
  switch (entry.kind) {
    case "outcome": {
      const via = entry.raw.visit_id ? translate(lang, "tlVisit") : translate(lang, "tlCall");
      const who = whoLabel(entry.raw.who_reached, lang);
      const res = entry.raw.result ? ` · ${resultLabel(entry.raw.result, lang)}` : "";
      const parts: string[] = [];
      if (entry.raw.callback_at) parts.push(formatDateTime(entry.raw.callback_at, lang));
      if (entry.raw.note) parts.push(entry.raw.note);
      return { title: `${via} · ${who}${res}`, subtitle: parts.join(" · ") };
    }
    case "attempt": {
      const prefix = entry.raw.kind === "CALL" ? translate(lang, "tlCall") : translate(lang, "tlNudge");
      const ch = channelLabel(entry.raw.channel, lang);
      const tplText = templateLabel(entry.raw.template_key, lang);
      const statusWord =
        entry.raw.status === "BLOCKED" ? translate(lang, "tlBlocked")
        : entry.raw.status === "SIMULATED" ? translate(lang, "tlSimulated")
        : entry.raw.status === "DELIVERED" ? translate(lang, "tlDelivered")
        : entry.raw.status === "FAILED" ? translate(lang, "tlFailed")
        : entry.raw.status === "SCHEDULED" || entry.raw.status === "DEFERRED" ? translate(lang, "tlWaiting")
        : entry.raw.status === "CANCELLED" ? translate(lang, "tlCancelled")
        : entry.raw.status === "UNKNOWN" ? translate(lang, "tlNoAnswer")
        : entry.raw.status === "READ" ? translate(lang, "tlRead")
        : translate(lang, "tlSent");
      const durPart = typeof entry.raw.call_duration_s === "number" ? ` · ${entry.raw.call_duration_s}s` : "";
      const subParts: string[] = [];
      if (entry.raw.rule_ids?.length) subParts.push(entry.raw.rule_ids.join(", "));
      if (entry.raw.retain_until) subParts.push(`${translate(lang, "tlRetainUntil")}: ${formatDate(entry.raw.retain_until, lang)}`);
      return {
        title: `${prefix} · ${ch}${tplText ? ` · ${tplText}` : ""} · ${statusWord}${durPart}`,
        subtitle: subParts.join(" · "),
      };
    }
    case "promise": {
      const amt = formatInr(entry.raw.amount);
      const st = entry.raw.state;
      const stWord =
        st === "KEPT" ? translate(lang, "tlKept")
        : st === "PARTIALLY_KEPT" ? translate(lang, "tlPartKept")
        : st === "BROKEN" ? translate(lang, "tlBroken")
        : st === "CANCELLED" || st === "CANCELLED_LOCAL" ? translate(lang, "tlCancelled")
        : translate(lang, "tlCreated");
      const dueStr = `${translate(lang, "duePrefix")} ${formatDate(entry.raw.due_date, lang)}`;
      return {
        title: `${translate(lang, "tlPromise")} ${amt} · ${stWord}`,
        subtitle: [dueStr, entry.raw.borrower_words ?? ""].filter(Boolean).join(" · "),
      };
    }
    case "dispute": {
      const stWord =
        entry.raw.state === "RESOLVED_FOR_BORROWER" ? translate(lang, "tlResolvedBorrower")
        : entry.raw.state === "RESOLVED_FOR_LENDER" ? translate(lang, "tlResolvedLender")
        : translate(lang, "statusOpen");
      return {
        title: `${translate(lang, "tlDispute")}: ${disputeLabel(entry.raw.type, lang)} · ${stWord}`,
        subtitle: entry.raw.note ?? "",
      };
    }
    case "payment": {
      const amt = formatInr(entry.raw.amount);
      const stWord =
        entry.raw.state === "CONFIRMED" ? translate(lang, "tlConfirmed")
        : entry.raw.state === "REJECTED" ? translate(lang, "tlRejected")
        : translate(lang, "tlProvisional");
      return {
        title: `${translate(lang, "tlPayment")} · ${amt} · ${stWord}`,
        subtitle: entry.raw.source === "CASH" ? translate(lang, "payCash") : translate(lang, "payOnline"),
      };
    }
    case "allocation": {
      if (entry.raw.state === "ENDED") {
        return {
          title: translate(lang, "tlReassigned"),
          subtitle: entry.raw.ended_at ? formatDateTime(entry.raw.ended_at, lang) : "",
        };
      }
      return {
        title: translate(lang, "tlAllocation"),
        subtitle: entry.raw.visitable_from
          ? `${translate(lang, "chipVisitableFrom")} ${formatDateTime(entry.raw.visitable_from, lang)}`
          : "",
      };
    }
    case "task": {
      const stWord = entry.raw.state === "DONE" ? translate(lang, "tlDone") : translate(lang, "statusOpen");
      return {
        title: `${translate(lang, "tlTask")} · ${taskKindLabel(entry.raw.kind, lang)} · ${stWord}`,
        subtitle: formatDateTime(entry.raw.due_at, lang),
      };
    }
    case "visit": {
      const parts = [
        translate(lang, "tlVisit"),
        fixSourceLabel(entry.raw.fix_source, lang),
        accuracyBandLabel(entry.raw.accuracy_band, lang),
      ];
      if (typeof entry.raw.distance_m === "number") {
        parts.push(`${(entry.raw.distance_m / 1000).toFixed(1)} ${translate(lang, "kmUnit")}`);
      }
      const subParts = (entry.raw.flags ?? []).map((f) => visitFlagLabel(f, lang));
      if (entry.raw.sync_result === "FLAGGED_VIOLATION" && entry.raw.rule_ids?.length) {
        subParts.push(`FLAGGED_VIOLATION (${entry.raw.rule_ids.join(", ")})`);
      }
      return {
        title: parts.join(" · "),
        subtitle: subParts.join(" · "),
      };
    }
    case "mfi_meeting": {
      return {
        title: `${translate(lang, "tlMfiMeeting")} · ${entry.raw.attended ? translate(lang, "mfiAttended") : translate(lang, "mfiMissed")}`,
        subtitle: `${formatDate(entry.raw.meeting_date, lang)} · R15-BR6`,
      };
    }
    case "note": {
      // R20-BR6, R20-BR7: the typed text, or the latest transcript with its state.
      const n = entry.raw;
      if (n.kind !== "VOICE") {
        return { title: `${translate(lang, "tlNoteTyped")} · ${n.language}`, subtitle: n.text ?? "" };
      }
      const state =
        n.transcript ? `${n.transcript}${(n.transcript_version ?? 1) > 1 ? ` (${translate(lang, "tlEdited")})` : ""}`
        : n.state === "FAILED" && (n.transcribe_attempts ?? 0) >= TRANSCRIBE_ATTEMPTS ? translate(lang, "tlTranscriptFailed")
        : n.state === "CAPTURED" ? translate(lang, "tlAudioQueued")
        : translate(lang, "tlTranscriptPending");
      const dur = typeof n.duration_s === "number" ? ` · ${n.duration_s}s` : "";
      return { title: `${translate(lang, "tlNoteVoice")} · ${n.language}${dur}`, subtitle: state };
    }
  }
}

function TimelineRow({ entry, lang }: { entry: TimelineEntry; lang: Language }) {
  const { title, subtitle } = renderTimelineContent(entry, lang);
  return (
    <View style={styles.timelineRow}>
      <View style={styles.timelineHeader}>
        <Text style={styles.timelineTime}>{formatDateTime(entry.timestampIso, lang)}</Text>
        {entry.pendingSync ? <ToneBadge tone="warn" symbol="↑" label={translate(lang, "unsent")} /> : null}
      </View>
      <Text style={styles.timelineTitleText}>{title}</Text>
      {subtitle ? <Text style={styles.secondaryText}>{subtitle}</Text> : null}
    </View>
  );
}

export function CaseScreen({
  detail,
  lang,
  online,
  running,
  counts,
  toast,
  onClearToast,
  onBack,
  onOpenSync,
  onOpenIdCard,
  onOpenCall,
  onOpenCheckIn,
  onOpenMfiMeeting,
  onOpenNote,
  onOpenOutcome,
  onOpenPromise,
  onOpenDispute,
  onOpenCollect,
  onRefresh,
  onReminderSaved,
}: {
  detail: CaseDetailData;
  lang: Language;
  online: boolean;
  running: boolean;
  counts: SyncCounts;
  toast: string | null;
  onClearToast: () => void;
  onBack: () => void;
  onOpenSync: () => void;
  onOpenIdCard: () => void;
  onOpenCall: () => void;
  onOpenCheckIn: () => void;
  onOpenMfiMeeting: () => void;
  onOpenNote: () => void;
  onOpenOutcome: (mode: "CALL" | "VISIT") => void;
  onOpenPromise: () => void;
  onOpenDispute: () => void;
  onOpenCollect: () => void;
  onRefresh: () => void;
  onReminderSaved: (msg: string) => void;
}) {
  const [showAllTimeline, setShowAllTimeline] = useState(false);
  const [inlineHint, setInlineHint] = useState<string | null>(null);
  const { item, loan, borrower, contactWindow, compliance, timeline, effectiveNowMs, demoMode } = detail;

  const visibleTimeline = showAllTimeline ? timeline : timeline.slice(0, 5);
  const contactBlockedReason =
    compliance.conductDisputeOpen
      ? translate(lang, "conductBlockBanner")
      : compliance.awaitingPostDate
        ? translate(lang, "awaitingPostBanner")
        : compliance.notVisitable && item.visitableFrom
          ? `${translate(lang, "beforeVisitablePrefix")} (${formatDateTime(item.visitableFrom, lang)}). ${translate(lang, "beforeVisitableSuffix")}`
          : compliance.outsideWindow
            ? `${translate(lang, "outsideWindowPrefix")} (${contactWindow.start}–${contactWindow.end}). ${translate(lang, "outsideWindowSuffix")}`
            : null;

  async function scheduleCallReminder() {
    const twoHoursMs = effectiveNowMs + 2 * 60 * 60 * 1000;
    const targetDate = istDateIso(twoHoursMs);
    const hhmm24 = istHhMm(twoHoursMs);
    let dueIso: string;
    if (hhmm24 >= contactWindow.start && hhmm24 < contactWindow.end) {
      dueIso = toIstTimestamp(targetDate, hhmm24);
    } else if (hhmm24 < contactWindow.start) {
      dueIso = toIstTimestamp(targetDate, contactWindow.start);
    } else {
      dueIso = toIstTimestamp(addDaysIso(targetDate, 1), contactWindow.start);
    }
    await enqueue("CALL_REMINDER", item.id, { due_at: dueIso });
    onReminderSaved(translate(lang, "reminderSaved"));
  }

  const visitableBlocked = compliance.notVisitable || compliance.outsideWindow;

  return (
    <View style={styles.root}>
      <ScreenHeader
        title={borrower.name}
        lang={lang}
        isSynthetic={item.isSynthetic}
        demoMode={demoMode}
        onBack={onBack}
        rightSlot={
          <View style={styles.headerActions}>
            <Pressable
              onPress={onOpenIdCard}
              accessibilityRole="button"
              accessibilityLabel={translate(lang, "actionIdCard")}
              style={styles.idShortcut}
            >
              <Text style={styles.idShortcutText}>{translate(lang, "actionIdCard")}</Text>
            </Pressable>
            <CompactSyncPill
              online={online}
              pending={counts.pending}
              failed={counts.failed}
              running={running}
              lang={lang}
              onPress={onOpenSync}
            />
          </View>
        }
      />

      <ScrollView
        style={styles.scroll}
        contentContainerStyle={styles.scrollContent}
        refreshControl={<RefreshControl refreshing={running} onRefresh={onRefresh} />}
      >
        {toast ? (
          <Pressable onPress={onClearToast} style={styles.toastPress} accessibilityRole="button">
            <Banner tone="info" text={toast} />
          </Pressable>
        ) : null}

        {item.readOnly ? (
          <Banner
            tone="warn"
            text={
              item.reassignedAt
                ? `${translate(lang, "reassignedByManagerPrefix")} ${formatDate(item.reassignedAt, lang)}`
                : translate(lang, "readOnlyBanner")
            }
          />
        ) : null}
        {compliance.tamilNaduWarning ? <Banner tone="warn" text={translate(lang, "tamilNaduBanner")} /> : null}
        {detail.graceDaysLeft !== null ? (
          <Banner
            tone="warn"
            text={`${translate(lang, "graceWarningPrefix")} ${detail.graceDaysLeft} ${translate(lang, "graceWarningSuffix")}`}
          />
        ) : null}
        {compliance.isMfiPortfolio ? (
          <Banner
            tone={compliance.mfiGateBlocked ? "bad" : "info"}
            text={`${translate(lang, "mfiStreakPrefix")} ${compliance.missedMfiStreak}/2 · ${
              compliance.mfiGateBlocked ? translate(lang, "mfiGateBlockedBanner") : translate(lang, "mfiGateUnlocked")
            }`}
          />
        ) : null}
        {compliance.conductDisputeOpen ? (
          <Banner tone="bad" text={translate(lang, "conductBlockBanner")} />
        ) : compliance.anyDisputeOpen ? (
          <Banner tone="warn" text={translate(lang, "disputeOpenBanner")} />
        ) : null}
        {!item.readOnly && !compliance.conductDisputeOpen && contactBlockedReason ? (
          <Banner tone="bad" text={contactBlockedReason} />
        ) : null}

        {/* Score + Top 3 Reasons card (`R05-BR4`, `R02-BR5`). */}
        <View style={styles.card}>
          <ScorePill
            band={item.scoreBand}
            value={item.scoreValue}
            source={item.scoreSource}
            modelVersion={item.modelVersion}
            lang={lang}
          />
          {item.scoreReasons.length > 0 ? (
            <View style={styles.reasonsList}>
              <Text style={styles.sectionLabel}>{translate(lang, "scoreReasonsTitle")}</Text>
              {item.scoreReasons.slice(0, 3).map((r, idx) => (
                <Text key={`${r.code}-${idx}`} style={styles.reasonItem}>
                  {`${idx + 1}. ${renderScoreReason(r, lang)}`}
                </Text>
              ))}
            </View>
          ) : null}
        </View>

        {/* Amounts split (`CR-16`) & Borrower details (`R16-BR1` — phone never shown!). */}
        <View style={styles.card}>
          <View style={styles.amountHeader}>
            <View>
              <Text style={styles.sectionLabel}>{translate(lang, "overdueLabel")}</Text>
              <Text style={styles.figure}>{formatInr(item.overdueAmount)}</Text>
            </View>
            <StatusBadge status={item.status} lang={lang} />
          </View>

          <Text style={styles.splitText}>
            {`${translate(lang, "principalLabel")} ${formatInr(loan.overduePrincipal)} · ${translate(lang, "interestLabel")} ${formatInr(loan.overdueInterest)} · ${translate(lang, "penalLabel")} ${formatInr(loan.penalCharges)}${loan.penalReason ? ` (${loan.penalReason})` : ""}`}
          </Text>

          <View style={styles.bucketRow}>
            <ToneBadge tone="neutral" label={formatBucket(item.assetTag, lang)} outline bold={item.assetTag === "NPA"} />
            <Text style={styles.metaText}>{`· ${formatDaysOverdue(item.dpd, lang)} · ${translate(lang, "loanLabel")} ${item.loanAccountNo}`}</Text>
          </View>

          <Text style={styles.metaText}>
            {`${translate(lang, "languageLabel")}: ${langName(borrower.preferredLanguage, lang)}`}
          </Text>

          {borrower.address ? (
            <Text style={styles.metaText}>{`${translate(lang, "addressLabel")}: ${borrower.address}`}</Text>
          ) : null}

          {item.openPromiseDue ? (
            <Text style={styles.metaText}>
              {`${translate(lang, "openPromisePrefix")}: ${item.openPromiseAmount ? `${formatInr(item.openPromiseAmount)} · ` : ""}${translate(lang, "duePrefix")} ${formatDate(item.openPromiseDue, lang)}`}
            </Text>
          ) : null}

          <View style={styles.flagsRow}>
            {item.defaultFlag ? <ToneBadge tone="bad" symbol="⚑" label={translate(lang, "defaultFlag")} outline /> : null}
            <ToneBadge
              tone={borrower.sentimentBand === "NEGATIVE" ? "warn" : borrower.sentimentBand === "POSITIVE" ? "info" : "neutral"}
              symbol="ℹ"
              label={`${translate(lang, "sentimentLabel")}: ${sentimentLabel(borrower.sentimentBand, lang)}`}
            />
          </View>

          {/* R19-BR4: the reasons behind the band, to choose the approach (e.g. HARDSHIP → refer for restructuring) */}
          {borrower.sentimentSignals.map((sig) => (
            <Text key={`${sig.occurred_at}-${sig.reason}`} style={styles.metaText}>
              {`${formatDate(istDateIso(Date.parse(sig.occurred_at)), lang)} · ${sig.reason} · ${sentimentLabel(sig.value < 0 ? "NEGATIVE" : sig.value > 0 ? "POSITIVE" : "NEUTRAL", lang)} · ${translate(lang, sig.label_by === "AI" ? "chipAi" : "chipRules")}`}
            </Text>
          ))}
        </View>

        {/* Secondary allowed actions (`R05-BR5`), hidden when read-only/terminal; Call reminder hidden under AGENT_CONDUCT (`R11-BR7`). */}
        {compliance.canAct ? (
          <View style={styles.card}>
            <View style={styles.secondaryActions}>
              <ActionButton label={translate(lang, "actionPromise")} variant="secondary" onPress={onOpenPromise} style={styles.halfBtn} />
              <ActionButton label={translate(lang, "actionDispute")} variant="secondary" onPress={onOpenDispute} style={styles.halfBtn} />
              <ActionButton label={translate(lang, "actionCollect")} variant="secondary" onPress={onOpenCollect} style={styles.halfBtn} />
              <ActionButton label={translate(lang, "actionNote")} variant="secondary" onPress={onOpenNote} style={styles.halfBtn} />
              {compliance.isMfiPortfolio ? (
                <ActionButton label={translate(lang, "actionRecordMfiMeeting")} variant="secondary" onPress={onOpenMfiMeeting} style={styles.halfBtn} />
              ) : null}
              {!compliance.conductDisputeOpen ? (
                <ActionButton label={translate(lang, "actionRemindMe")} variant="secondary" onPress={() => void scheduleCallReminder()} style={styles.halfBtn} />
              ) : null}
            </View>
          </View>
        ) : null}

        {inlineHint ? <Banner tone="info" text={inlineHint} /> : null}

        {/* Full Timeline (newest first, `R05-BR4`). */}
        <View style={styles.card}>
          <Text style={styles.sectionHeading}>{translate(lang, "timelineTitle")}</Text>
          {visibleTimeline.length === 0 ? (
            <Text style={styles.secondaryText}>{translate(lang, "noTimeline")}</Text>
          ) : (
            visibleTimeline.map((entry) => <TimelineRow key={`${entry.kind}-${entry.id}`} entry={entry} lang={lang} />)
          )}
          {timeline.length > 5 ? (
            <ActionButton
              label={showAllTimeline ? translate(lang, "showLess") : `${translate(lang, "showAll")} (${timeline.length})`}
              variant="secondary"
              onPress={() => setShowAllTimeline((prev) => !prev)}
            />
          ) : null}
        </View>
      </ScrollView>

      {compliance.canAct && !compliance.conductDisputeOpen ? (
        <View style={styles.bottomBar}>
          <ActionButton
            label={online ? translate(lang, "actionCall") : `${translate(lang, "actionCall")} · ${translate(lang, "needsNetwork")}`}
            variant={!online ? "needsNetwork" : "secondary"}
            tall
            disabled={visitableBlocked}
            onPress={() => {
              if (!online) setInlineHint(translate(lang, "callOfflineHint"));
              else onOpenCall();
            }}
            style={styles.barBtn}
          />
          <ActionButton
            label={translate(lang, "actionCheckIn")}
            variant="secondary"
            tall
            disabled={visitableBlocked || compliance.mfiGateBlocked}
            onPress={() => {
              if (detail.recentVisitAt) {
                setInlineHint(`${translate(lang, "alreadyCheckedInPrefix")} ${formatIstTime(detail.recentVisitAt)}`);
              } else {
                onOpenCheckIn();
              }
            }}
            style={styles.barBtn}
          />
          <ActionButton
            label={translate(lang, "actionLogOutcome")}
            variant="primary"
            tall
            disabled={visitableBlocked}
            onPress={() => onOpenOutcome("VISIT")}
            style={styles.barBtnPrimary}
          />
        </View>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: colors.bg },
  headerActions: { flexDirection: "row", alignItems: "center", gap: space.s2 },
  idShortcut: {
    minHeight: space.s7,
    borderRadius: radius.pill,
    borderWidth: 1,
    borderColor: colors.brand,
    paddingHorizontal: space.s3,
    justifyContent: "center",
    alignItems: "center",
  },
  idShortcutText: { ...type.caption, fontWeight: "600", color: colors.brand },
  toastPress: { minHeight: space.s7, justifyContent: "center" },
  scroll: { flex: 1 },
  scrollContent: { padding: space.s4, paddingBottom: space.s7 },
  card: {
    backgroundColor: colors.surface,
    borderRadius: radius.card,
    borderWidth: 1,
    borderColor: colors.line,
    padding: space.s4,
    marginBottom: space.s3,
    gap: space.s2,
  },
  sectionLabel: { ...type.caption, color: colors.ink2, fontWeight: "600" },
  sectionHeading: { ...type.title3, color: colors.ink, marginBottom: space.s1 },
  reasonsList: { marginTop: space.s2, gap: space.s1 },
  reasonItem: { ...type.body, color: colors.ink },
  amountHeader: { flexDirection: "row", justifyContent: "space-between", alignItems: "flex-start", gap: space.s2 },
  figure: { ...type.figure, color: colors.ink },
  splitText: { ...type.caption, ...type.tabular, color: colors.ink2 },
  bucketRow: { flexDirection: "row", alignItems: "center", gap: space.s2, flexWrap: "wrap" },
  metaText: { ...type.body, ...type.tabular, color: colors.ink },
  flagsRow: { flexDirection: "row", flexWrap: "wrap", gap: space.s2, marginTop: space.s1 },
  secondaryActions: { flexDirection: "row", flexWrap: "wrap", gap: space.s2 },
  halfBtn: { flexGrow: 1, minWidth: "46%" },
  timelineRow: { paddingVertical: space.s2, borderTopWidth: 1, borderColor: colors.line, gap: space.s1 },
  timelineHeader: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", gap: space.s2 },
  timelineTime: { ...type.caption, ...type.tabular, color: colors.ink2 },
  timelineTitleText: { ...type.body, color: colors.ink, fontWeight: "600" },
  secondaryText: { ...type.caption, color: colors.ink2 },
  bottomBar: {
    flexDirection: "row",
    backgroundColor: colors.surface,
    borderTopWidth: 1,
    borderColor: colors.line,
    paddingHorizontal: space.s3,
    paddingVertical: space.s2,
    gap: space.s2,
  },
  barBtn: { flex: 1 },
  barBtnPrimary: { flex: 1.2 },
});
