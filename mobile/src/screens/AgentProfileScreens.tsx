import React, { useCallback, useEffect, useState } from "react";
import { Pressable, RefreshControl, ScrollView, StyleSheet, Text, View } from "react-native";
import Constants from "expo-constants";
import { AgentProfileData } from "../cases";
import { ActionButton, Banner, LanguagePicker, ScreenHeader, ToneBadge } from "../components/Ui";
import { formatDate, formatDateTime, formatInr } from "../format";
import { Language, TranslationKey, translate } from "../localization";
import { readCachedProgress, refreshProgress } from "../progress";
import {
  formatProgressRank,
  formatPromiseRate,
  type CachedProgress,
  type ProgressPeriod,
} from "../progressModel";
import type { TokenSource } from "../sync";
import { colors, radius, space, type } from "../theme";

function initialsOf(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return "AG";
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
}

/** M14 My ID Card & Navigation hub (`Wireframes.md` lines 307–323; CR-17). */
export function MeScreen({
  profile,
  demoMode,
  lang,
  running,
  pendingCount,
  onOpenAuthLetter,
  onOpenSettings,
  onRefresh,
}: {
  profile: AgentProfileData | null;
  demoMode: boolean;
  lang: Language;
  running: boolean;
  pendingCount: number;
  onOpenAuthLetter: () => void;
  onOpenSettings: () => void;
  onRefresh: () => void;
}) {
  return (
    <View style={styles.root}>
      <ScreenHeader title={translate(lang, "meTitle")} lang={lang} isSynthetic demoMode={demoMode} />
      <ScrollView
        style={styles.scroll}
        contentContainerStyle={styles.content}
        refreshControl={<RefreshControl refreshing={running} onRefresh={onRefresh} />}
      >
        {!profile ? (
          <Banner tone="info" text={translate(lang, "profileNotSynced")} />
        ) : (
          <View style={styles.card}>
            <Text style={styles.sectionLabel}>{translate(lang, "idCardTitle")}</Text>
            <View style={styles.idHeaderRow}>
              <View style={styles.avatar}>
                <Text style={styles.avatarText}>{initialsOf(profile.agent_name)}</Text>
              </View>
              <View style={styles.idMeta}>
                <Text style={styles.agentName}>{profile.agent_name}</Text>
                <Text style={styles.metaText}>{`${translate(lang, "idNumberLabel")}: ${profile.id_card_no}`}</Text>
                <Text style={styles.metaText}>{`${translate(lang, "agencyLabel")}: ${profile.agency_name}`}</Text>
              </View>
            </View>

            <Text style={styles.metaText}>{`${translate(lang, "lenderLabel")}: ${profile.lender_name}`}</Text>
            <Text style={styles.metaText}>
              {`${translate(lang, "validDatesLabel")}: ${formatDate(profile.authorised_from, lang)} – ${formatDate(profile.authorised_until, lang)}`}
            </Text>
            <Text style={styles.metaText}>
              {`${translate(lang, "iibfLabel")}: ${profile.iibf_cert_no ?? translate(lang, "notProvided")}${profile.iibf_valid_until ? ` (${formatDate(profile.iibf_valid_until, lang)})` : ""}`}
            </Text>
            <Text style={styles.monoLine}>{`${translate(lang, "photoRefLabel")}: ${profile.photo_ref}`}</Text>

            <ActionButton label={translate(lang, "showAuthLetter")} tall onPress={onOpenAuthLetter} />
          </View>
        )}

        <View style={styles.card}>
          <ActionButton label={translate(lang, "settingsTitle")} variant="secondary" onPress={onOpenSettings} />
          {pendingCount > 0 ? <Banner tone="warn" text={translate(lang, "logoutUnsentWarning")} /> : null}
        </View>
      </ScrollView>
    </View>
  );
}

/** M14 Full-screen offline Authorisation Letter (`CR-17`, `R05-BR4`). */
export function AuthLetterScreen({
  profile,
  demoMode,
  lang,
  onClose,
}: {
  profile: AgentProfileData | null;
  demoMode: boolean;
  lang: Language;
  onClose: () => void;
}) {
  return (
    <View style={styles.root}>
      <ScreenHeader
        title={translate(lang, "authLetterTitle")}
        lang={lang}
        isSynthetic
        demoMode={demoMode}
        onBack={onClose}
      />
      <ScrollView style={styles.scroll} contentContainerStyle={styles.content}>
        {!profile ? (
          <Banner tone="info" text={translate(lang, "profileNotSynced")} />
        ) : (
          <View style={styles.letterPaper}>
            <ToneBadge tone="ok" symbol="✓" label={translate(lang, "authLetterOfflineReady")} />
            <Text style={styles.letterOrg}>{profile.lender_name}</Text>
            <Text style={styles.letterHeading}>{translate(lang, "authLetterTitle")}</Text>
            <Text style={styles.monoLine}>{`${translate(lang, "authLetterRefLabel")}: ${profile.auth_letter_ref}`}</Text>
            <Text style={styles.monoLine}>{`${translate(lang, "idNumberLabel")}: ${profile.id_card_no}`}</Text>
            <Text style={styles.monoLine}>{`${translate(lang, "photoRefLabel")}: ${profile.photo_ref}`}</Text>

            <View style={styles.divider} />
            <Text style={styles.letterBody}>
              {`${translate(lang, "authLetterBodyStart")} ${profile.agent_name} ${translate(lang, "authLetterBodyMid")} ${profile.lender_name} (${translate(lang, "authLetterBodyVia")} ${profile.agency_name}).`}
            </Text>
            <Text style={styles.letterBody}>
              {`${translate(lang, "validDatesLabel")}: ${formatDate(profile.authorised_from, lang)} – ${formatDate(profile.authorised_until, lang)}`}
            </Text>
            <Text style={styles.metaText}>{`${translate(lang, "agencyLabel")}: ${profile.agency_name} · ${profile.agency_address}`}</Text>

            <View style={styles.divider} />
            <Text style={styles.sectionLabel}>{translate(lang, "iibfLabel")}</Text>
            <Text style={styles.metaText}>
              {`${profile.iibf_cert_no ?? translate(lang, "notProvided")}${profile.iibf_valid_until ? ` (${formatDate(profile.iibf_valid_until, lang)})` : ""}`}
            </Text>

            <View style={styles.divider} />
            <Text style={styles.sectionLabel}>{translate(lang, "authLetterBodyGrievance")}</Text>
            <Text style={styles.metaText}>{profile.gro_name}</Text>
            <Text style={styles.metaText}>{`${profile.gro_phone} · ${profile.gro_email}`}</Text>
            <Text style={styles.metaText}>{profile.gro_address}</Text>
          </View>
        )}
      </ScrollView>
      <View style={styles.bottomBar}>
        <ActionButton label={translate(lang, "hideAuthLetter")} variant="secondary" tall onPress={onClose} />
      </View>
    </View>
  );
}

/** M15 Settings (`Wireframes.md` lines 324–328; native-script language picker `R05-BR8`). */
export function SettingsScreen({
  lang,
  demoMode,
  deviceId,
  pendingCount,
  errorKey,
  busy,
  onSelectLanguage,
  onLogout,
  onBack,
}: {
  lang: Language;
  demoMode: boolean;
  deviceId: string;
  pendingCount: number;
  errorKey: TranslationKey | null;
  busy: boolean;
  onSelectLanguage: (lang: Language) => void;
  onLogout: () => void;
  onBack: () => void;
}) {
  const version = Constants.expoConfig?.version ?? "1.0.0";

  return (
    <View style={styles.root}>
      <ScreenHeader
        title={translate(lang, "settingsTitle")}
        lang={lang}
        isSynthetic
        demoMode={demoMode}
        onBack={onBack}
      />
      <ScrollView style={styles.scroll} contentContainerStyle={styles.content}>
        <View style={styles.card}>
          <Text style={styles.sectionLabel}>{translate(lang, "languageSettings")}</Text>
          <LanguagePicker language={lang} onSelect={onSelectLanguage} />
        </View>

        <View style={styles.card}>
          <Text style={styles.sectionLabel}>{translate(lang, "appVersionLabel")}</Text>
          <Text style={styles.monoLine}>{version}</Text>
          <Text style={styles.sectionLabel}>{translate(lang, "deviceIdLabel")}</Text>
          <Text style={styles.monoLine}>{deviceId}</Text>
        </View>

        {pendingCount > 0 ? <Banner tone="warn" text={translate(lang, "logoutUnsentWarning")} /> : null}
        {errorKey ? <Banner tone="bad" text={translate(lang, errorKey)} /> : null}

        <ActionButton label={translate(lang, "logout")} variant="danger" tall loading={busy} onPress={onLogout} />
      </ScrollView>
    </View>
  );
}

/** M13 My Progress (`R13-BR3`, `R13-BR4`, `R13-AC5`, `R13-AC6`): own Fair Score, rank, trend, spread, offline copy. */
export function ProgressScreen({
  lang,
  demoMode,
  tokens,
  agentId,
  online,
  syncTick,
}: {
  lang: Language;
  demoMode: boolean;
  tokens: TokenSource;
  agentId: string;
  online: boolean;
  syncTick: number;
}) {
  const [period, setPeriod] = useState<ProgressPeriod>("CURRENT");
  const [cached, setCached] = useState<CachedProgress | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(
    async (forceRemote: boolean) => {
      const local = await readCachedProgress(period).catch(() => null);
      if (local) setCached(local);
      if (!online && !forceRemote) return;
      if (!agentId) return;
      setBusy(true);
      try {
        const fresh = await refreshProgress(tokens, agentId, period);
        setCached(fresh);
      } catch {
        // Offline / transient network error keeps the last synced SQLite copy visible (`User Flows` M13).
      } finally {
        setBusy(false);
      }
    },
    [period, online, agentId, tokens],
  );

  useEffect(() => {
    void load(false);
  }, [load, syncTick]);

  const progress = cached?.progress;
  const events = cached?.events;
  const me = progress?.me;
  const isSynthetic = progress?.is_synthetic ?? true;
  const maxBar = Math.max(
    100,
    ...(progress?.weekly_trend.map((p) => p.fair_score) ?? [100]),
    ...(progress?.score_spread.map((s) => s.score) ?? [100]),
  );

  const sourceLabel = (src: string) =>
    src === "CASH"
      ? translate(lang, "progressSourceCash")
      : src === "POLL"
        ? translate(lang, "progressSourcePoll")
        : translate(lang, "progressSourceWebhook");

  const penaltyLabel = (kind: string) =>
    kind === "AGENT_CONDUCT_DISPUTE"
      ? translate(lang, "progressPenaltyConduct")
      : translate(lang, "progressPenaltyViolation");

  return (
    <View style={styles.root}>
      <ScreenHeader title={translate(lang, "progressTitle")} lang={lang} isSynthetic={isSynthetic} demoMode={demoMode} />
      <ScrollView
        style={styles.scroll}
        contentContainerStyle={styles.content}
        refreshControl={<RefreshControl refreshing={busy} onRefresh={() => void load(true)} />}
      >
        <View style={styles.segRow}>
          {(
            [
              ["CURRENT", translate(lang, "progressPeriodCurrent")],
              ["LAST_MONTH", translate(lang, "progressPeriodLast")],
            ] as const
          ).map(([key, label]) => {
            const active = period === key;
            return (
              <Pressable
                key={key}
                accessibilityRole="button"
                accessibilityState={{ selected: active }}
                onPress={() => setPeriod(key)}
                style={[styles.segBtn, active ? styles.segBtnActive : null]}
              >
                <Text style={[styles.segLabel, active ? styles.segLabelActive : null]}>{label}</Text>
              </Pressable>
            );
          })}
        </View>

        {cached ? (
          <Banner
            tone={online ? "info" : "warn"}
            text={`${translate(lang, "progressLastCopied")} · ${formatDateTime(cached.cachedAt, lang)}`}
          />
        ) : null}

        {!progress || !me ? (
          <View style={styles.card}>
            <Text style={styles.metaText}>{translate(lang, "progressNotSynced")}</Text>
            <ActionButton
              label={translate(lang, "progressRefresh")}
              variant="secondary"
              loading={busy}
              onPress={() => void load(true)}
            />
          </View>
        ) : (
          <>
            <View style={styles.card}>
              <View style={styles.heroRow}>
                <View style={{ flex: 1 }}>
                  <Text style={styles.sectionLabel}>{translate(lang, "progressFairScore")}</Text>
                  <Text style={styles.heroScore}>{me.fair_score.toFixed(1)}</Text>
                </View>
                <View style={{ alignItems: "flex-end", gap: space.s1 }}>
                  <ToneBadge
                    tone={me.ranked ? "brand" : "neutral"}
                    label={formatProgressRank(me, translate(lang, "progressNotRanked"))}
                  />
                  <Text style={styles.captionMuted}>
                    {translate(lang, "progressWeightsVersion")} v{progress.weights_version}
                  </Text>
                </View>
              </View>

              <View style={styles.divider} />

              <View style={styles.metricGrid}>
                <View style={styles.metricCell}>
                  <Text style={styles.sectionLabel}>{translate(lang, "progressBranchRank")}</Text>
                  <Text style={styles.metaText}>
                    {formatProgressRank(me, translate(lang, "progressNotRanked"))}
                  </Text>
                </View>
                <View style={styles.metricCell}>
                  <Text style={styles.sectionLabel}>{translate(lang, "progressCountedCases")}</Text>
                  <Text style={styles.metaText}>
                    {me.counted_cases} / {me.total_allocated_cases}
                  </Text>
                </View>
                <View style={styles.metricCell}>
                  <Text style={styles.sectionLabel}>{translate(lang, "progressConfirmed")}</Text>
                  <Text style={styles.metaText}>{formatInr(me.confirmed_amount_paise)}</Text>
                </View>
                <View style={styles.metricCell}>
                  <Text style={styles.sectionLabel}>{translate(lang, "progressPromiseKept")}</Text>
                  <Text style={styles.metaText}>{formatPromiseRate(me.promise_kept, me.promise_total)}</Text>
                </View>
                <View style={styles.metricCell}>
                  <Text style={styles.sectionLabel}>{translate(lang, "progressVerifiedVisits")}</Text>
                  <Text style={styles.metaText}>{String(me.verified_visits)}</Text>
                </View>
                <View style={styles.metricCell}>
                  <Text style={styles.sectionLabel}>{translate(lang, "progressContactsPerCase")}</Text>
                  <Text style={styles.metaText}>{me.contacts_per_case.toFixed(2)}</Text>
                </View>
              </View>
            </View>

            {progress.weekly_trend.length > 0 ? (
              <View style={styles.card}>
                <Text style={styles.sectionLabel}>{translate(lang, "progressWeeklyTrend")}</Text>
                {progress.weekly_trend.map((pt) => (
                  <View key={pt.label} style={styles.barRow}>
                    <Text style={styles.barLabel}>{pt.label}</Text>
                    <View style={styles.barTrack}>
                      <View
                        style={[
                          styles.barFill,
                          { width: `${Math.min(100, Math.max(4, (pt.fair_score / maxBar) * 100))}%`, backgroundColor: colors.brand },
                        ]}
                      />
                    </View>
                    <Text style={styles.barVal}>{pt.fair_score.toFixed(1)}</Text>
                  </View>
                ))}
              </View>
            ) : null}

            {progress.score_spread.length > 0 ? (
              <View style={styles.card}>
                <Text style={styles.sectionLabel}>{translate(lang, "progressScoreSpread")}</Text>
                {progress.score_spread.map((entry, idx) => (
                  <View key={`${idx}-${entry.is_me ? "me" : "peer"}`} style={styles.barRow}>
                    <Text style={[styles.barLabel, entry.is_me ? { color: colors.brand, fontWeight: "700" } : null]}>
                      {entry.is_me ? translate(lang, "progressYourScore") : `${translate(lang, "progressPeerScore")} #${idx + 1}`}
                    </Text>
                    <View style={styles.barTrack}>
                      <View
                        style={[
                          styles.barFill,
                          {
                            width: `${Math.min(100, Math.max(4, (entry.score / maxBar) * 100))}%`,
                            backgroundColor: entry.is_me ? colors.brand : colors.ink2,
                          },
                        ]}
                      />
                    </View>
                    <Text style={[styles.barVal, entry.is_me ? { color: colors.brand, fontWeight: "700" } : null]}>
                      {entry.score.toFixed(1)}
                    </Text>
                  </View>
                ))}
              </View>
            ) : null}

            <View style={styles.card}>
              <Text style={styles.sectionLabel}>{translate(lang, "progressEvidence")}</Text>
              {events && (events.payments.length > 0 || events.penalties.length > 0) ? (
                <>
                  {events.payments.map((pay) => (
                    <View key={pay.id} style={styles.evidenceRow}>
                      <View style={{ flex: 1 }}>
                        <Text style={styles.metaText}>
                          +{formatInr(pay.applied_paise)} · ••••{pay.loan_account_last4} ({sourceLabel(pay.source)})
                        </Text>
                        <Text style={styles.monoLine}>
                          {formatDate(pay.confirmed_at, lang)} · {translate(lang, "progressAuditHash")}{" "}
                          {pay.audit_hash ? `${pay.audit_hash.slice(0, 12)}…` : "—"}
                        </Text>
                      </View>
                    </View>
                  ))}
                  {events.penalties.map((pen) => (
                    <View key={`${pen.entity}-${pen.entity_id}`} style={styles.evidenceRow}>
                      <View style={{ flex: 1 }}>
                        <Text style={[styles.metaText, { color: colors.bad }]}>
                          −{pen.points} · {penaltyLabel(pen.kind)} · ••••{pen.loan_account_last4}
                        </Text>
                        <Text style={styles.monoLine}>
                          {formatDate(pen.occurred_at, lang)} · {translate(lang, "progressAuditHash")}{" "}
                          {pen.audit_hash ? `${pen.audit_hash.slice(0, 12)}…` : "—"}
                        </Text>
                      </View>
                    </View>
                  ))}
                </>
              ) : (
                <Text style={styles.captionMuted}>{translate(lang, "progressNoEvidence")}</Text>
              )}
            </View>
          </>
        )}
      </ScrollView>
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
  idHeaderRow: { flexDirection: "row", alignItems: "center", gap: space.s3, marginVertical: space.s1 },
  avatar: {
    width: 56,
    height: 56,
    borderRadius: 28,
    backgroundColor: colors.brandSoft,
    borderWidth: 1,
    borderColor: colors.brand,
    alignItems: "center",
    justifyContent: "center",
  },
  avatarText: { ...type.title3, color: colors.brand },
  idMeta: { flex: 1, gap: space.s1 },
  agentName: { ...type.title3, color: colors.ink },
  metaText: { ...type.body, ...type.tabular, color: colors.ink },
  letterPaper: {
    backgroundColor: colors.surface,
    borderRadius: radius.card,
    borderWidth: 2,
    borderColor: colors.brand,
    padding: space.s4,
    gap: space.s2,
  },
  letterOrg: { ...type.title3, color: colors.brand, marginTop: space.s1 },
  letterHeading: { ...type.title2, color: colors.ink },
  monoLine: { ...type.caption, ...type.mono, color: colors.ink2 },
  letterBody: { ...type.body, color: colors.ink },
  divider: { height: 1, backgroundColor: colors.line, marginVertical: space.s2 },
  bottomBar: {
    backgroundColor: colors.surface,
    borderTopWidth: 1,
    borderColor: colors.line,
    padding: space.s3,
  },
  segRow: {
    flexDirection: "row",
    gap: space.s2,
    marginBottom: space.s3,
  },
  segBtn: {
    flex: 1,
    minHeight: 48,
    borderRadius: radius.card,
    borderWidth: 1,
    borderColor: colors.line,
    backgroundColor: colors.surface,
    alignItems: "center",
    justifyContent: "center",
    paddingHorizontal: space.s3,
  },
  segBtnActive: {
    backgroundColor: colors.brandSoft,
    borderColor: colors.brand,
  },
  segLabel: { ...type.body, fontWeight: "600", color: colors.ink2 },
  segLabelActive: { color: colors.brand },
  heroRow: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: space.s3 },
  heroScore: { ...type.figure, ...type.tabular, color: colors.brand },
  captionMuted: { ...type.caption, color: colors.ink2 },
  metricGrid: { flexDirection: "row", flexWrap: "wrap", gap: space.s3 },
  metricCell: { width: "46%", gap: space.s1 },
  barRow: { flexDirection: "row", alignItems: "center", gap: space.s2, paddingVertical: 4 },
  barLabel: { width: 66, ...type.caption, color: colors.ink2 },
  barTrack: { flex: 1, height: 8, backgroundColor: colors.bg, borderRadius: 4, overflow: "hidden" },
  barFill: { height: 8, borderRadius: 4 },
  barVal: { width: 42, textAlign: "right", ...type.caption, ...type.tabular, color: colors.ink },
  evidenceRow: { paddingVertical: space.s2, borderTopWidth: 1, borderTopColor: colors.line },
});
