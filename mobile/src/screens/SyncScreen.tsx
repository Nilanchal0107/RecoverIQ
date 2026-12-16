import React from "react";
import { RefreshControl, ScrollView, StyleSheet, Text, View } from "react-native";
import { ActionButton, Banner, ScreenHeader, ToneBadge } from "../components/Ui";
import { formatIstTime } from "../format";
import { actionLabel } from "../labels";
import { Language, translate } from "../localization";
import { FailedRow, SyncCounts } from "../sync";
import { colors, radius, space, type } from "../theme";

/** M12 Sync screen (`Offline Sync Spec`, `Wireframes.md` lines 277–300; `R07-BR5`, `R07-BR9`). */
export function SyncScreen({
  lang,
  online,
  running,
  syncError,
  lastSynced,
  counts,
  failedRows,
  demoMode,
  onSyncNow,
  onDismissFailed,
}: {
  lang: Language;
  online: boolean;
  running: boolean;
  syncError: string | null;
  lastSynced: string | null;
  counts: SyncCounts;
  failedRows: FailedRow[];
  demoMode: boolean;
  onSyncNow: () => void;
  onDismissFailed?: (clientUuid: string) => void;
}) {
  return (
    <View style={styles.root}>
      <ScreenHeader title={translate(lang, "syncTitle")} lang={lang} isSynthetic demoMode={demoMode} />
      <ScrollView
        style={styles.scroll}
        contentContainerStyle={styles.content}
        refreshControl={<RefreshControl refreshing={running} onRefresh={onSyncNow} />}
      >
        {!online ? <Banner tone="info" text={translate(lang, "offlineBanner")} /> : null}

        <View style={styles.card}>
          <Text style={styles.metaText}>
            {lastSynced ? `${translate(lang, "lastSynced")} ${formatIstTime(lastSynced)}` : translate(lang, "notSynced")}
          </Text>

          <View style={styles.countRow}>
            {([
              { key: "pending", val: counts.pending, tone: "info", sym: "↑" },
              { key: "sent", val: counts.sent, tone: "ok", sym: "✓" },
              { key: "failed", val: counts.failed, tone: counts.failed > 0 ? "bad" : "neutral", sym: "!" },
            ] as const).map((tile) => (
              <View key={tile.key} style={styles.countTile}>
                <Text style={styles.countNumber}>{tile.val}</Text>
                <ToneBadge tone={tile.tone} symbol={tile.sym} label={translate(lang, tile.key)} />
              </View>
            ))}
          </View>

          {syncError && syncError !== "NETWORK" ? <Banner tone="bad" text={translate(lang, "syncFailed")} /> : null}

          <ActionButton
            label={running ? translate(lang, "syncing") : online ? translate(lang, "syncNow") : `${translate(lang, "syncNow")} · ${translate(lang, "needsNetwork")}`}
            variant={online ? "primary" : "needsNetwork"}
            tall
            loading={running}
            disabled={!online || running}
            onPress={onSyncNow}
          />
        </View>

        {failedRows.length > 0 ? (
          <View style={styles.card}>
            <ToneBadge tone="bad" symbol="!" label={translate(lang, "failed")} bold />
            {failedRows.map((r) => (
              <View key={r.client_uuid} style={styles.failedRow}>
                <Text style={styles.failedTitle}>{`${actionLabel(r.action_type, lang)} · ${r.case_id.slice(0, 8)}`}</Text>
                {r.reason ? <Banner tone="bad" text={r.reason} /> : null}
                {onDismissFailed ? (
                  <ActionButton
                    label={translate(lang, "dismissFailedAction")}
                    variant="secondary"
                    onPress={() => onDismissFailed(r.client_uuid)}
                  />
                ) : null}
              </View>
            ))}
          </View>
        ) : null}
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
    gap: space.s3,
  },
  metaText: { ...type.caption, ...type.tabular, color: colors.ink2 },
  countRow: { flexDirection: "row", gap: space.s2 },
  countTile: {
    flex: 1,
    alignItems: "center",
    padding: space.s3,
    borderRadius: radius.card,
    backgroundColor: colors.surface2,
    borderWidth: 1,
    borderColor: colors.line,
    gap: space.s2,
  },
  countNumber: { ...type.figure, color: colors.ink },
  failedRow: {
    paddingTop: space.s2,
    borderTopWidth: 1,
    borderColor: colors.line,
    gap: space.s2,
  },
  failedTitle: { ...type.body, fontWeight: "600", color: colors.ink },
});
