import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { ActivityIndicator, Linking, ScrollView, StyleSheet, Text, View } from "react-native";
import * as Crypto from "expo-crypto";
import * as Device from "expo-device";
import * as Location from "expo-location";
import { CaseDetailData } from "../cases";
import { ActionButton, Banner, ScreenHeader } from "../components/Ui";
import { formatIstTime } from "../format";
import { accuracyBandLabel, fixSourceLabel } from "../labels";
import { Language, translate } from "../localization";
import { enqueue } from "../sync";
import { colors, radius, space, type } from "../theme";
import {
  CapturedFix,
  captureVisitFix,
  collectPhoneWarnings,
  evaluateVisitGates,
  haversineDistanceMeters,
  previewVisitFlags,
} from "../visit";

async function readFixFromDevice(): Promise<CapturedFix> {
  return captureVisitFix({
    requestForegroundPermissionsAsync: () => Location.requestForegroundPermissionsAsync(),
    getCurrentPositionAsync: () => Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.High }),
    getLastKnownPositionAsync: (maxAge) => Location.getLastKnownPositionAsync({ maxAge }),
    getUptimeMs: async () => {
      try {
        return await Device.getUptimeAsync();
      } catch {
        return typeof performance !== "undefined" ? Math.round(performance.now()) : 0;
      }
    },
  });
}

/** M04 Visit check-in (`Wireframes.md` lines 135–158; `R06-BR1`–`R06-BR8`, `CR-20`, `Maps §9`). */
export function CheckInScreen({
  detail,
  online,
  lang,
  onBack,
  onCheckedIn,
}: {
  detail: CaseDetailData;
  online: boolean;
  lang: Language;
  onBack: () => void;
  onCheckedIn: (visitId: string) => void;
}) {
  const { item, borrower, contactWindow, compliance, farVisitKm, recentVisitAt, demoMode, effectiveNowMs } = detail;
  const [capturing, setCapturing] = useState(true);
  const [fix, setFix] = useState<CapturedFix | null>(null);
  const [saving, setSaving] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [mapsHint, setMapsHint] = useState<string | null>(null);
  const visitUuidRef = useRef<string>(Crypto.randomUUID());
  const submittedRef = useRef(false);

  const fetchFix = useCallback(async () => {
    setCapturing(true);
    setErrorMsg(null);
    const next = await readFixFromDevice();
    setFix(next);
    setCapturing(false);
  }, []);

  useEffect(() => {
    void fetchFix();
  }, [fetchFix]);

  const distanceM = useMemo(() => {
    if (!fix || fix.lat === null || fix.lng === null || item.pinLat === null || item.pinLng === null) {
      return null;
    }
    return haversineDistanceMeters(fix.lat, fix.lng, item.pinLat, item.pinLng);
  }, [fix, item.pinLat, item.pinLng]);

  const flags = useMemo(() => {
    if (!fix) return [];
    return previewVisitFlags({
      fixSource: fix.fixSource,
      accuracyM: fix.accuracyM,
      gpsTimeIso: fix.gpsTimeIso,
      deviceTimeIso: fix.deviceTimeIso,
      mocked: fix.mocked,
      distanceM,
      farVisitKm,
    });
  }, [fix, distanceM, farVisitKm]);

  const gatePreview = useMemo(() => {
    if (!fix) return null;
    const checkMs = Date.parse(fix.gpsTimeIso ?? fix.deviceTimeIso);
    return evaluateVisitGates({
      checkAtMs: Number.isFinite(checkMs) ? checkMs : effectiveNowMs,
      contactWindow,
      visitableFromIso: item.visitableFrom,
      awaitingPostDate: item.awaitingPostDate,
      conductDisputeOpen: compliance.conductDisputeOpen,
      isMfiPortfolio: compliance.isMfiPortfolio,
      missedMfiStreak: compliance.missedMfiStreak,
      isTerminal: compliance.isTerminal,
      readOnly: item.readOnly,
    });
  }, [fix, effectiveNowMs, contactWindow, item, compliance]);

  const gateRefusalText = useMemo(() => {
    if (!gatePreview || gatePreview.allowed) return null;
    const parts: string[] = [];
    if (gatePreview.blocks.includes("OUTSIDE_WINDOW")) {
      parts.push(`${translate(lang, "checkInOutsideWindowGps")} (${contactWindow.start}–${contactWindow.end} · CR-01)`);
    }
    if (gatePreview.blocks.includes("AWAITING_POST")) {
      parts.push(translate(lang, "awaitingPostBanner"));
    } else if (gatePreview.blocks.includes("BEFORE_VISITABLE") && item.visitableFrom) {
      parts.push(`${translate(lang, "beforeVisitablePrefix")} (${formatIstTime(item.visitableFrom)} · CR-03)`);
    }
    if (gatePreview.blocks.includes("MFI_MEETING_GATE")) {
      parts.push(translate(lang, "mfiGateBlockedBanner"));
    }
    if (gatePreview.blocks.includes("CONDUCT_DISPUTE")) {
      parts.push(translate(lang, "conductBlockBanner"));
    }
    return `${translate(lang, "checkInRefusedBanner")} ${parts.join(" · ") || gatePreview.ruleIds.join(", ")}`;
  }, [gatePreview, lang, contactWindow, item.visitableFrom]);

  const phoneWarnings = useMemo(() => {
    return collectPhoneWarnings({
      borrowerState: borrower.state,
      graceDaysLeft: detail.graceDaysLeft,
      flags,
      accuracyBand: fix?.accuracyBand,
    });
  }, [borrower.state, detail.graceDaysLeft, flags, fix]);

  async function submitCheckIn() {
    if (submittedRef.current || saving) return;
    if (recentVisitAt) {
      setErrorMsg(`${translate(lang, "alreadyCheckedInPrefix")} ${formatIstTime(recentVisitAt)}`);
      return;
    }
    submittedRef.current = true;
    setSaving(true);
    setErrorMsg(null);
    try {
      const currentFix = fix ?? (await readFixFromDevice());
      const checkMs = Date.parse(currentFix.gpsTimeIso ?? currentFix.deviceTimeIso);
      const freshGate = evaluateVisitGates({
        checkAtMs: Number.isFinite(checkMs) ? checkMs : effectiveNowMs,
        contactWindow,
        visitableFromIso: item.visitableFrom,
        awaitingPostDate: item.awaitingPostDate,
        conductDisputeOpen: compliance.conductDisputeOpen,
        isMfiPortfolio: compliance.isMfiPortfolio,
        missedMfiStreak: compliance.missedMfiStreak,
        isTerminal: compliance.isTerminal,
        readOnly: item.readOnly,
      });
      if (!freshGate.allowed) {
        submittedRef.current = false;
        setFix(currentFix);
        setErrorMsg(gateRefusalText ?? `${translate(lang, "checkInRefusedBanner")} ${freshGate.ruleIds.join(", ")}`);
        return;
      }
      const dist =
        currentFix.lat !== null && currentFix.lng !== null && item.pinLat !== null && item.pinLng !== null
          ? haversineDistanceMeters(currentFix.lat, currentFix.lng, item.pinLat, item.pinLng)
          : null;
      const visitFlags = previewVisitFlags({
        fixSource: currentFix.fixSource,
        accuracyM: currentFix.accuracyM,
        gpsTimeIso: currentFix.gpsTimeIso,
        deviceTimeIso: currentFix.deviceTimeIso,
        mocked: currentFix.mocked,
        distanceM: dist,
        farVisitKm,
      });
      const visitId = visitUuidRef.current;
      await enqueue(
        "VISIT_CHECKIN",
        item.id,
        {
          lat: currentFix.lat,
          lng: currentFix.lng,
          accuracy_m: currentFix.accuracyM,
          fix_source: currentFix.fixSource,
          mocked: currentFix.mocked,
        },
        currentFix.gpsTimeIso,
        currentFix.uptimeMs,
        visitId,
        {
          accuracy_band: currentFix.accuracyBand,
          distance_m: dist,
          flags: visitFlags,
          is_mine: true,
        },
        currentFix.deviceTimeIso,
      );
      onCheckedIn(visitId);
    } catch {
      submittedRef.current = false;
      setErrorMsg(translate(lang, "storageUnavailable"));
    } finally {
      setSaving(false);
    }
  }

  function openInMaps() {
    if (!online) {
      setMapsHint(translate(lang, "offlineBanner"));
      return;
    }
    setMapsHint(null);
    const targetLat = item.pinLat ?? fix?.lat;
    const targetLng = item.pinLng ?? fix?.lng;
    const url =
      targetLat !== null && targetLat !== undefined && targetLng !== null && targetLng !== undefined
        ? `https://www.openstreetmap.org/?mlat=${targetLat}&mlon=${targetLng}#map=15/${targetLat}/${targetLng}`
        : `https://www.openstreetmap.org/search?query=${encodeURIComponent(borrower.address || borrower.pincode)}`;
    void Linking.openURL(url);
  }

  const timeDisplay = fix
    ? `${formatIstTime(fix.gpsTimeIso ?? fix.deviceTimeIso)} (${translate(lang, fix.gpsTimeIso ? "checkInTimeGps" : "checkInTimeDevice")})`
    : "—";

  return (
    <View style={styles.root}>
      <ScreenHeader
        title={`${translate(lang, "checkInTitle")} · ${borrower.name}`}
        lang={lang}
        isSynthetic={item.isSynthetic}
        demoMode={demoMode}
        onBack={onBack}
      />

      <ScrollView style={styles.scroll} contentContainerStyle={styles.content}>
        <View style={styles.card}>
          {capturing ? (
            <View style={styles.loadingRow}>
              <ActivityIndicator color={colors.brand} />
              <Text style={styles.secondaryText}>{translate(lang, "checkInFetchingGps")}</Text>
            </View>
          ) : null}

          <View style={styles.kvRow}>
            <Text style={styles.kvLabel}>{translate(lang, "checkInLocationLabel")}</Text>
            <Text style={styles.kvValue}>
              {fix
                ? `${accuracyBandLabel(fix.accuracyBand, lang)} · ${fixSourceLabel(fix.fixSource, lang)}${fix.accuracyM !== null ? ` · ±${Math.round(fix.accuracyM)} m` : ""}`
                : "—"}
            </Text>
          </View>

          <View style={styles.kvRow}>
            <Text style={styles.kvLabel}>{translate(lang, "checkInTimeLabel")}</Text>
            <Text style={styles.kvValue}>{timeDisplay}</Text>
          </View>

          <View style={styles.kvRow}>
            <Text style={styles.kvLabel}>{translate(lang, "checkInDistanceLabel")}</Text>
            <Text style={styles.kvValue}>
              {distanceM !== null
                ? `${(distanceM / 1000).toFixed(1)} ${translate(lang, "kmUnit")} ${translate(lang, "checkInFromPinCentre")}`
                : translate(lang, "checkInNoPinCoords")}
            </Text>
          </View>

          {!capturing ? (
            <ActionButton
              label={translate(lang, "checkInRefreshGps")}
              variant="secondary"
              disabled={saving}
              onPress={() => void fetchFix()}
            />
          ) : null}
        </View>

        {flags.includes("NO_FIX") ? <Banner tone="warn" text={translate(lang, "flagNoFix")} /> : null}
        {flags.includes("MOCK_LOCATION") ? <Banner tone="warn" text={translate(lang, "flagMock")} /> : null}
        {flags.includes("FAR") && distanceM !== null ? (
          <Banner
            tone="warn"
            text={`${translate(lang, "flagFar")} (${(distanceM / 1000).toFixed(1)} ${translate(lang, "kmUnit")})`}
          />
        ) : null}
        {flags.includes("CLOCK_MISMATCH") ? <Banner tone="warn" text={translate(lang, "flagClockMismatch")} /> : null}
        {fix && !flags.includes("NO_FIX") && (fix.accuracyBand === "WEAK" || fix.accuracyBand === "POOR") ? (
          <Banner tone="warn" text={translate(lang, "checkInWeakWarning")} />
        ) : null}
        {phoneWarnings.some((w) => w.kind === "CR18") ? (
          <Banner tone="warn" text={translate(lang, "tamilNaduBanner")} />
        ) : null}
        {phoneWarnings.some((w) => w.kind === "CR04") && detail.graceDaysLeft !== null ? (
          <Banner
            tone="warn"
            text={`${translate(lang, "graceWarningPrefix")} ${detail.graceDaysLeft} ${translate(lang, "graceWarningSuffix")}`}
          />
        ) : null}
        {gateRefusalText ? <Banner tone="bad" text={gateRefusalText} /> : null}

        <View style={styles.card}>
          <Text style={styles.kvLabel}>{translate(lang, "addressLabel")}</Text>
          <Text style={styles.kvValue}>{borrower.address ?? borrower.pincode}</Text>
          <ActionButton
            label={online ? translate(lang, "checkInOpenInMaps") : `${translate(lang, "checkInOpenInMaps")} · ${translate(lang, "needsNetwork")}`}
            variant={online ? "secondary" : "needsNetwork"}
            onPress={openInMaps}
          />
          {mapsHint ? <Banner tone="info" text={mapsHint} /> : null}
        </View>

        {errorMsg ? <Banner tone="bad" text={errorMsg} /> : null}
      </ScrollView>

      <View style={styles.bottomBar}>
        <ActionButton
          label={translate(lang, "checkInNowAction")}
          variant="primary"
          tall
          loading={saving}
          disabled={capturing || saving}
          onPress={() => void submitCheckIn()}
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
    gap: space.s2,
  },
  loadingRow: { flexDirection: "row", alignItems: "center", gap: space.s2, marginBottom: space.s1 },
  secondaryText: { ...type.caption, color: colors.ink2, flexShrink: 1 },
  kvRow: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", gap: space.s2, flexWrap: "wrap" },
  kvLabel: { ...type.caption, color: colors.ink2, fontWeight: "600" },
  kvValue: { ...type.body, ...type.tabular, color: colors.ink },
  bottomBar: {
    backgroundColor: colors.surface,
    borderTopWidth: 1,
    borderColor: colors.line,
    padding: space.s3,
  },
});
