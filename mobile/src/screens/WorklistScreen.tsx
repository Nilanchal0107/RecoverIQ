import React, { useMemo } from "react";
import { FlatList, Pressable, RefreshControl, StyleSheet, Text, View } from "react-native";
import { SortMode, WorklistItem } from "../cases";
import { ActionButton, Banner, CompactSyncPill, ScreenHeader, ScorePill, StatusBadge, ToneBadge } from "../components/Ui";
import { formatDate, formatDaysOverdue, formatInr, formatIstTime, renderScoreReason } from "../format";
import { formatBucket } from "../labels";
import { Language, translate } from "../localization";
import { SyncCounts } from "../sync";
import { colors, radius, space, type } from "../theme";

export function WorklistScreen({
  items,
  sortMode,
  onChangeSortMode,
  onSelectCase,
  lang,
  online,
  running,
  lastSynced,
  counts,
  demoMode,
  storageError,
  offlineUnlock,
  onOpenSync,
  onRefresh,
  onRetryConnection,
  busy,
}: {
  items: WorklistItem[];
  sortMode: SortMode;
  onChangeSortMode: (mode: SortMode) => void;
  onSelectCase: (caseId: string) => void;
  lang: Language;
  online: boolean;
  running: boolean;
  lastSynced: string | null;
  counts: SyncCounts;
  demoMode: boolean;
  storageError: boolean;
  offlineUnlock: boolean;
  onOpenSync: () => void;
  onRefresh: () => void;
  onRetryConnection: () => void;
  busy: boolean;
}) {
  const firstTierIds = useMemo(() => {
    const seen = new Set<string>();
    const map = new Map<string, WorklistItem["tier"]>();
    if (sortMode !== "queue") return map;
    for (const item of items) {
      if (!seen.has(item.tier)) {
        seen.add(item.tier);
        map.set(item.id, item.tier);
      }
    }
    return map;
  }, [items, sortMode]);

  const anySynthetic = items.some((i) => i.isSynthetic) || items.length === 0;

  const listHeader = (
    <View style={styles.topSection}>
      <Text style={styles.metaLine}>
        {lastSynced ? `${translate(lang, "lastSynced")} ${formatIstTime(lastSynced)}` : translate(lang, "notSynced")}
      </Text>

      {offlineUnlock ? (
        <View style={styles.noticeBox}>
          <Text style={styles.noticeText}>{translate(lang, "offlineUnlock")}</Text>
          <ActionButton label={translate(lang, "retryConnection")} variant="secondary" onPress={onRetryConnection} disabled={busy} />
        </View>
      ) : null}

      {storageError ? <Banner tone="bad" text={translate(lang, "storageUnavailable")} /> : null}

      <View style={styles.toggleRow}>
        {(["queue", "nearest"] as const).map((mode) => {
          const active = sortMode === mode;
          const label = translate(lang, mode === "queue" ? "sortQueueOrder" : "sortNearestFirst");
          return (
            <Pressable
              key={mode}
              onPress={() => onChangeSortMode(mode)}
              accessibilityRole="button"
              accessibilityLabel={label}
              accessibilityState={{ selected: active }}
              style={[styles.sortChip, active ? styles.sortChipActive : null]}
            >
              <Text style={[styles.sortChipText, active ? styles.sortChipTextActive : null]}>{label}</Text>
            </Pressable>
          );
        })}
      </View>
    </View>
  );

  return (
    <View style={styles.root}>
      <ScreenHeader
        title={translate(lang, "casesTitle")}
        lang={lang}
        isSynthetic={anySynthetic}
        demoMode={demoMode}
        rightSlot={
          <CompactSyncPill
            online={online}
            pending={counts.pending}
            failed={counts.failed}
            running={running}
            lang={lang}
            onPress={onOpenSync}
          />
        }
      />

      <FlatList
        data={items}
        keyExtractor={(item) => item.id}
        style={styles.list}
        contentContainerStyle={styles.listContent}
        ListHeaderComponent={listHeader}
        refreshControl={<RefreshControl refreshing={running} onRefresh={onRefresh} />}
        ListEmptyComponent={
          <View style={styles.emptyCard}>
            <Text style={styles.emptyTitle}>{translate(lang, "emptyWork")}</Text>
            <Text style={styles.emptyHint}>{translate(lang, "emptyWorkHint")}</Text>
            <ActionButton
              label={online ? translate(lang, "syncNow") : `${translate(lang, "syncNow")} · ${translate(lang, "needsNetwork")}`}
              variant={online ? "primary" : "needsNetwork"}
              onPress={onRefresh}
              disabled={!online || running}
              loading={running}
            />
          </View>
        }
        renderItem={({ item }) => {
          const tierLabel = firstTierIds.get(item.id);
          const locality = item.city ? `${item.city} · ${item.pincode}` : item.pincode;
          const firstReason = item.scoreReasons[0] ? renderScoreReason(item.scoreReasons[0], lang) : null;
          const bucketText = formatBucket(item.assetTag, lang);
          const visitText = item.awaitingPostDate
            ? translate(lang, "chipAwaitingPostDate")
            : item.visitableFrom
              ? `${translate(lang, "chipVisitableFrom")} ${formatIstTime(item.visitableFrom)}`
              : null;

          return (
            <View>
              {tierLabel === "TOP" ? (
                <Text style={styles.sectionHeader}>{translate(lang, "sectionDueTodayOrBroken")}</Text>
              ) : tierLabel === "MIDDLE" && firstTierIds.size > 1 ? (
                <Text style={styles.sectionHeader}>{translate(lang, "sectionPriorityQueue")}</Text>
              ) : tierLabel === "BOTTOM" ? (
                <Text style={styles.sectionHeader}>{translate(lang, "sectionNotYetVisitable")}</Text>
              ) : null}

              <Pressable
                onPress={() => onSelectCase(item.id)}
                accessibilityRole="button"
                accessibilityLabel={`${item.borrowerName}, ${formatInr(item.overdueAmount)}`}
                style={({ pressed }) => [styles.card, pressed ? styles.cardPressed : null, item.notVisitable ? styles.cardMuted : null]}
              >
                <View style={styles.cardTopRow}>
                  <Text style={styles.borrowerName}>{item.borrowerName}</Text>
                  <ScorePill
                    band={item.scoreBand}
                    value={item.scoreValue}
                    source={item.scoreSource}
                    modelVersion={item.modelVersion}
                    lang={lang}
                  />
                </View>

                <View style={styles.rowBetween}>
                  <Text style={styles.secondaryText}>{locality}</Text>
                  {item.distanceKm !== null ? (
                    <Text style={styles.distanceText}>{`${item.distanceKm.toFixed(1)} ${translate(lang, "kmUnit")}`}</Text>
                  ) : null}
                </View>

                <View style={styles.rowBetween}>
                  <View style={styles.bucketRow}>
                    <ToneBadge tone="neutral" label={bucketText} outline bold={item.assetTag === "NPA"} />
                    <Text style={styles.dpdText}>{`· ${formatDaysOverdue(item.dpd, lang)}`}</Text>
                  </View>
                  <Text style={styles.overdueAmount}>{formatInr(item.overdueAmount)}</Text>
                </View>

                {firstReason ? <Text style={styles.reasonLine}>{`"${firstReason}"`}</Text> : null}

                <View style={styles.chipRow}>
                  <StatusBadge status={item.status} lang={lang} />
                  {item.dueToday ? <ToneBadge tone="brand" symbol="◷" label={translate(lang, "chipDueToday")} bold /> : null}
                  {item.brokenSinceSync ? <ToneBadge tone="bad" symbol="!" label={translate(lang, "chipBroken")} bold /> : null}
                  {item.followUpRest ? <ToneBadge tone="warn" symbol="!" label={translate(lang, "taskFollowUpRest")} bold /> : null}
                  {item.openPromiseDue && !item.dueToday ? (
                    <ToneBadge tone="info" symbol="◷" label={`${translate(lang, "duePrefix")} ${formatDate(item.openPromiseDue, lang)}`} outline />
                  ) : null}
                  {item.notVisitable && visitText ? <ToneBadge tone="warn" symbol="◷" label={visitText} /> : null}
                  {item.defaultFlag ? <ToneBadge tone="bad" symbol="⚑" label={translate(lang, "defaultFlag")} outline /> : null}
                  {item.readOnly ? <ToneBadge tone="warn" symbol="▪" label={translate(lang, "readOnly")} /> : null}
                  {item.unsentCount > 0 ? (
                    <ToneBadge tone="warn" symbol="↑" label={`${translate(lang, "unsent")} ${item.unsentCount}`} bold />
                  ) : null}
                </View>
              </Pressable>
            </View>
          );
        }}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: colors.bg },
  list: { flex: 1 },
  listContent: { padding: space.s4, paddingBottom: space.s6 },
  topSection: { marginBottom: space.s3, gap: space.s2 },
  metaLine: { ...type.caption, ...type.tabular, color: colors.ink2 },
  noticeBox: {
    padding: space.s3,
    borderRadius: radius.card,
    backgroundColor: colors.infoSoft,
    borderWidth: 1,
    borderColor: colors.info,
    gap: space.s2,
  },
  noticeText: { ...type.caption, color: colors.ink },
  toggleRow: { flexDirection: "row", flexWrap: "wrap", gap: space.s2, marginTop: space.s1 },
  sortChip: {
    minHeight: space.s7,
    borderRadius: radius.pill,
    borderWidth: 1,
    borderColor: colors.lineControl,
    backgroundColor: colors.surface,
    paddingHorizontal: space.s4,
    justifyContent: "center",
    alignItems: "center",
  },
  sortChipActive: { backgroundColor: colors.brand, borderColor: colors.brand },
  sortChipText: { ...type.body, fontWeight: "600", color: colors.ink },
  sortChipTextActive: { color: colors.white },
  sectionHeader: {
    ...type.caption,
    fontWeight: "700",
    color: colors.ink2,
    textTransform: "uppercase",
    marginTop: space.s3,
    marginBottom: space.s2,
  },
  emptyCard: {
    backgroundColor: colors.surface,
    borderRadius: radius.card,
    borderWidth: 1,
    borderColor: colors.line,
    padding: space.s5,
    alignItems: "center",
    gap: space.s3,
    marginTop: space.s3,
  },
  emptyTitle: { ...type.title3, color: colors.ink, textAlign: "center" },
  emptyHint: { ...type.body, color: colors.ink2, textAlign: "center" },
  card: {
    backgroundColor: colors.surface,
    borderRadius: radius.card,
    borderWidth: 1,
    borderColor: colors.line,
    padding: space.s4,
    marginBottom: space.s3,
    gap: space.s2,
  },
  cardMuted: { backgroundColor: colors.surface2 },
  cardPressed: { backgroundColor: colors.brandSoft },
  cardTopRow: { flexDirection: "row", justifyContent: "space-between", alignItems: "flex-start", gap: space.s2, flexWrap: "wrap" },
  borrowerName: { ...type.title3, color: colors.ink, flexShrink: 1 },
  rowBetween: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", gap: space.s2, flexWrap: "wrap" },
  secondaryText: { ...type.caption, ...type.tabular, color: colors.ink2 },
  distanceText: { ...type.caption, ...type.tabular, color: colors.ink2, fontWeight: "600" },
  bucketRow: { flexDirection: "row", alignItems: "center", gap: space.s2, flexWrap: "wrap" },
  dpdText: { ...type.caption, ...type.tabular, color: colors.ink2 },
  overdueAmount: { ...type.title3, ...type.tabular, color: colors.ink },
  reasonLine: { ...type.caption, color: colors.ink2 },
  chipRow: { flexDirection: "row", flexWrap: "wrap", alignItems: "center", gap: space.s2, marginTop: space.s1 },
});
