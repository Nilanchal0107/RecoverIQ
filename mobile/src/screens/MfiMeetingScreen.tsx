import React, { useState } from "react";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import { CaseDetailData } from "../cases";
import { ActionButton, Banner, FormField, ScreenHeader } from "../components/Ui";
import { addDaysIso, istDateIso } from "../format";
import { Language, translate } from "../localization";
import { enqueue } from "../sync";
import { colors, radius, space, type } from "../theme";

/** M11 Microfinance Group Meeting Attendance: records E35 off-line/online to unlock CR-14 / R15-BR6 home visits after 2 consecutive misses. */
export function MfiMeetingScreen({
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
  const { item, borrower, mfiMeetings, compliance, effectiveNowMs, demoMode } = detail;
  const todayIst = istDateIso(effectiveNowMs);
  const [meetingDate, setMeetingDate] = useState(todayIst);
  const [attended, setAttended] = useState<boolean>(false);
  const [dateError, setDateError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const quickDates = [
    { label: translate(lang, "mfiDateToday"), iso: todayIst },
    { label: translate(lang, "mfiDate7Days"), iso: addDaysIso(todayIst, -7) },
    { label: translate(lang, "mfiDate14Days"), iso: addDaysIso(todayIst, -14) },
  ];

  async function save() {
    if (saving) return;
    setDateError(null);
    const trimmed = meetingDate.trim();
    if (!/^\d{4}-\d{2}-\d{2}$/.test(trimmed) || trimmed > todayIst) {
      setDateError(translate(lang, "mfiDateError"));
      return;
    }
    const parsedMs = Date.parse(`${trimmed}T00:00:00Z`);
    if (!Number.isFinite(parsedMs)) {
      setDateError(translate(lang, "mfiDateError"));
      return;
    }
    if (mfiMeetings.some((m) => m.meeting_date === trimmed)) {
      setDateError(translate(lang, "mfiDuplicateDateError"));
      return;
    }
    setSaving(true);
    try {
      await enqueue(
        "MFI_MEETING",
        item.id,
        { meeting_date: trimmed, attended },
        null,
        null,
        undefined,
        { borrower_id: item.borrowerId },
      );
      onSaved(translate(lang, "mfiMeetingSavedNotice"));
    } catch {
      setDateError(translate(lang, "storageUnavailable"));
    } finally {
      setSaving(false);
    }
  }

  return (
    <View style={styles.root}>
      <ScreenHeader
        title={`${translate(lang, "mfiMeetingTitle")} · ${borrower.name}`}
        lang={lang}
        isSynthetic={item.isSynthetic}
        demoMode={demoMode}
        onBack={onBack}
      />

      <ScrollView style={styles.scroll} contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled">
        <Banner
          tone={compliance.mfiGateBlocked ? "warn" : "info"}
          text={`${translate(lang, "mfiStreakPrefix")} ${compliance.missedMfiStreak}/2 · ${
            compliance.mfiGateBlocked
              ? translate(lang, "mfiGateBlockedBanner")
              : translate(lang, "mfiGateUnlocked")
          }`}
        />

        <View style={styles.card}>
          <FormField
            label={translate(lang, "mfiMeetingDateLabel")}
            value={meetingDate}
            onChangeText={(txt) => {
              setMeetingDate(txt);
              setDateError(null);
            }}
            placeholder="YYYY-MM-DD"
            error={dateError}
          />
          <View style={styles.chipRow}>
            {quickDates.map((d) => {
              const selected = meetingDate.trim() === d.iso;
              return (
                <Pressable
                  key={d.iso}
                  onPress={() => {
                    setMeetingDate(d.iso);
                    setDateError(null);
                  }}
                  accessibilityRole="button"
                  style={[styles.chip, selected ? styles.chipActive : null]}
                >
                  <Text style={[styles.chipText, selected ? styles.chipTextActive : null]}>
                    {`${d.label} (${d.iso})`}
                  </Text>
                </Pressable>
              );
            })}
          </View>
        </View>

        <View style={styles.card}>
          <Text style={styles.sectionLabel}>{translate(lang, "mfiAttendanceLabel")}</Text>
          <View style={styles.choiceRow}>
            {[
              { value: false, label: translate(lang, "mfiMissed") },
              { value: true, label: translate(lang, "mfiAttended") },
            ].map((opt) => {
              const selected = attended === opt.value;
              return (
                <Pressable
                  key={String(opt.value)}
                  onPress={() => setAttended(opt.value)}
                  accessibilityRole="radio"
                  accessibilityState={{ checked: selected }}
                  style={[styles.choiceBtn, selected ? styles.choiceBtnActive : null]}
                >
                  <Text style={[styles.choiceText, selected ? styles.choiceTextActive : null]}>
                    {`${selected ? "● " : "○ "}${opt.label}`}
                  </Text>
                </Pressable>
              );
            })}
          </View>
        </View>
      </ScrollView>

      <View style={styles.bottomBar}>
        <ActionButton
          label={translate(lang, "mfiSaveMeeting")}
          variant="primary"
          tall
          loading={saving}
          onPress={() => void save()}
        />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: colors.bg },
  scroll: { flex: 1 },
  content: { padding: space.s4, paddingBottom: space.s6, gap: space.s3 },
  card: {
    backgroundColor: colors.surface,
    borderRadius: radius.card,
    borderWidth: 1,
    borderColor: colors.line,
    padding: space.s4,
    gap: space.s3,
  },
  sectionLabel: { ...type.caption, color: colors.ink2, fontWeight: "700", textTransform: "uppercase" },
  chipRow: { flexDirection: "row", flexWrap: "wrap", gap: space.s2 },
  chip: {
    minHeight: 48,
    paddingHorizontal: space.s3,
    justifyContent: "center",
    borderRadius: radius.pill,
    borderWidth: 1,
    borderColor: colors.lineControl,
    backgroundColor: colors.surface,
  },
  chipActive: { borderColor: colors.brand, backgroundColor: colors.brandSoft },
  chipText: { ...type.caption, ...type.tabular, color: colors.ink, fontWeight: "600" },
  chipTextActive: { color: colors.brand },
  choiceRow: { flexDirection: "row", gap: space.s2 },
  choiceBtn: {
    flex: 1,
    minHeight: 56,
    borderRadius: radius.card,
    borderWidth: 1,
    borderColor: colors.lineControl,
    alignItems: "center",
    justifyContent: "center",
    paddingHorizontal: space.s2,
    backgroundColor: colors.surface,
  },
  choiceBtnActive: { borderColor: colors.brand, backgroundColor: colors.brandSoft },
  choiceText: { ...type.body, color: colors.ink, fontWeight: "600" },
  choiceTextActive: { color: colors.brand },
  bottomBar: {
    backgroundColor: colors.surface,
    borderTopWidth: 1,
    borderColor: colors.line,
    padding: space.s3,
  },
});
