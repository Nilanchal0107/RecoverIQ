import React from "react";
import { RefreshControl, ScrollView, StyleSheet, Text, View } from "react-native";
import Constants from "expo-constants";
import { AgentProfileData } from "../cases";
import { ActionButton, Banner, LanguagePicker, ScreenHeader, ToneBadge } from "../components/Ui";
import { formatDate } from "../format";
import { Language, TranslationKey, translate } from "../localization";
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

/** M13 My Progress placeholder (`User Flows` 4-tab bar). */
export function ProgressScreen({ lang, demoMode }: { lang: Language; demoMode: boolean }) {
  return (
    <View style={styles.root}>
      <ScreenHeader title={translate(lang, "progressTitle")} lang={lang} isSynthetic demoMode={demoMode} />
      <ScrollView style={styles.scroll} contentContainerStyle={styles.content}>
        <View style={styles.card}>
          <Text style={styles.metaText}>{translate(lang, "progressPlaceholder")}</Text>
        </View>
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
});
