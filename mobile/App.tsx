import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  ActivityIndicator, BackHandler, Platform, Pressable, SafeAreaView,
  ScrollView, StatusBar, StyleSheet, Text, View,
} from "react-native";
import * as SecureStore from "expo-secure-store";
import * as Crypto from "expo-crypto";
import { AuthError, authApi, DeviceSession, isDeviceSession } from "./src/auth";
import {
  AgentProfileData, CaseDetailData, DisputeType, OutcomeResult,
  readAgentProfile, readCaseDetail, readWorklist, SortMode, WorklistItem,
} from "./src/cases";
import { ActionButton, Banner, FormField, HiddenSymbol, HonestyStrip, LanguagePicker } from "./src/components/Ui";
import { Language, TranslationKey, translate, translations } from "./src/localization";
import { clearPinData, clearPinVerifier, clearSessionData, createPin, DEVICE_KEY, hasPinVerifier, LANGUAGE_KEY, PHONE_KEY, SESSION_KEY, verifyPin } from "./src/pin";
import { AuthLetterScreen, MeScreen, ProgressScreen, SettingsScreen } from "./src/screens/AgentProfileScreens";
import { CallScreen } from "./src/screens/CallScreen";
import { CaseScreen } from "./src/screens/CaseScreen";
import { CheckInScreen } from "./src/screens/CheckInScreen";
import { CollectScreen, DisputeScreen, PromiseScreen } from "./src/screens/FlowScreens";
import { MfiMeetingScreen } from "./src/screens/MfiMeetingScreen";
import { NoteScreen } from "./src/screens/NoteScreen";
import { OutcomeScreen } from "./src/screens/OutcomeScreen";
import { SyncScreen } from "./src/screens/SyncScreen";
import { WorklistScreen } from "./src/screens/WorklistScreen";
import { dismissFailedRow, FailedRow, readCounts, readFailed, readLastSynced, SyncCounts, useSync } from "./src/sync";
import { colors, radius, space, type } from "./src/theme";

type AuthScreen = "loading" | "welcome" | "phone" | "otp" | "createPin" | "pinLogin" | "app" | "revoked" | "expired";
type TabName = "cases" | "sync" | "progress" | "me";
type AppRoute =
  | { name: "tabs" }
  | { name: "case"; caseId: string }
  | { name: "call"; caseId: string }
  | { name: "checkin"; caseId: string }
  | { name: "mfiMeeting"; caseId: string }
  | { name: "outcome"; caseId: string; mode: "CALL" | "VISIT"; visitId?: string; contactAttemptId?: string }
  | { name: "promise"; caseId: string }
  | { name: "dispute"; caseId: string; initialType?: DisputeType }
  | { name: "collect"; caseId: string }
  | { name: "note"; caseId: string }
  | { name: "authLetter" }
  | { name: "settings" };

export default function App() {
  const [screen, setScreen] = useState<AuthScreen>("loading");
  const [tab, setTab] = useState<TabName>("cases");
  const [route, setRoute] = useState<AppRoute>({ name: "tabs" });
  const [language, setLanguage] = useState<Language>("en");
  const [phone, setPhone] = useState("");
  const [otp, setOtp] = useState("");
  const [pin, setPin] = useState("");
  const [confirmPin, setConfirmPin] = useState("");
  const [errorKey, setErrorKey] = useState<TranslationKey | null>(null);
  const [noticeKey, setNoticeKey] = useState<TranslationKey | null>(null);
  const [toast, setToast] = useState<string | null>(null);
  const [session, setSession] = useState<DeviceSession | null>(null);
  const [busy, setBusy] = useState(false);
  const [offlineUnlock, setOfflineUnlock] = useState(false);
  const [sortMode, setSortMode] = useState<SortMode>("queue");
  const [dataRevision, setDataRevision] = useState(0);

  const t = translations[language];
  const sessionRef = useRef(session);
  sessionRef.current = session;

  const [counts, setCounts] = useState<SyncCounts>({ pending: 0, sent: 0, failed: 0 });
  const [failedRows, setFailedRows] = useState<FailedRow[]>([]);
  const [worklist, setWorklist] = useState<WorklistItem[]>([]);
  const [demoMode, setDemoMode] = useState(false);
  const [caseDetail, setCaseDetail] = useState<CaseDetailData | null>(null);
  const [agentProfile, setAgentProfile] = useState<AgentProfileData | null>(null);
  const [lastSynced, setLastSynced] = useState<string | null>(null);
  const [storageError, setStorageError] = useState(false);

  const signedIn = Boolean(session) && screen === "app";
  const bumpRevision = useCallback(() => setDataRevision((r) => r + 1), []);

  const onRevoked = useCallback(() => {
    setSession(null);
    setRoute({ name: "tabs" });
    setScreen("revoked");
    clearPinData().catch(() => setErrorKey("secureStorageError"));
  }, []);

  const tokens = useMemo(() => ({
    current: () => sessionRef.current?.access_token ?? "",
    refresh: async () => (await refreshSavedSession()).access_token,
  }), []);
  const { state: sync, syncNow } = useSync(tokens, signedIn, onRevoked);

  const activeCaseId =
    route.name === "case" || route.name === "call" || route.name === "checkin" || route.name === "mfiMeeting" || route.name === "outcome" || route.name === "promise" || route.name === "dispute" || route.name === "collect" || route.name === "note"
      ? route.caseId
      : null;

  useEffect(() => {
    if (!signedIn) return;
    let cancelled = false;
    (async () => {
      try {
        const [c, f, wl, last, prof, detail] = await Promise.all([
          readCounts(),
          readFailed(),
          readWorklist(sortMode),
          readLastSynced(),
          readAgentProfile(),
          activeCaseId ? readCaseDetail(activeCaseId) : Promise.resolve(null),
        ]);
        if (cancelled) return;
        setCounts(c);
        setFailedRows(f);
        setWorklist(wl.items);
        setDemoMode(wl.demoMode);
        setLastSynced(last);
        setAgentProfile(prof);
        setCaseDetail(detail);
        setStorageError(false);
      } catch {
        if (!cancelled) setStorageError(true);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [signedIn, sync.tick, sortMode, dataRevision, activeCaseId]);

  useEffect(() => {
    if (screen !== "app") return;
    const sub = BackHandler.addEventListener("hardwareBackPress", () => {
      if (route.name === "call" || route.name === "checkin" || route.name === "mfiMeeting" || route.name === "outcome" || route.name === "promise" || route.name === "dispute" || route.name === "collect" || route.name === "note") {
        setRoute({ name: "case", caseId: route.caseId });
        return true;
      }
      if (route.name === "case" || route.name === "authLetter" || route.name === "settings") {
        setRoute({ name: "tabs" });
        return true;
      }
      return false;
    });
    return () => sub.remove();
  }, [screen, route]);

  useEffect(() => {
    (async () => {
      try {
        const savedLanguage = await SecureStore.getItemAsync(LANGUAGE_KEY);
        if (savedLanguage === "en" || savedLanguage === "hi" || savedLanguage === "mr") setLanguage(savedLanguage);
        const savedSession = await SecureStore.getItemAsync(SESSION_KEY);
        const savedPhone = await SecureStore.getItemAsync(PHONE_KEY);
        if (savedPhone) setPhone(savedPhone);
        if (savedSession) {
          let parsed: unknown;
          try {
            parsed = JSON.parse(savedSession);
          } catch {
            await clearPinData();
            setErrorKey("corruptedSession");
            setScreen("welcome");
            return;
          }
          if (!isDeviceSession(parsed)) {
            await clearPinData();
            setErrorKey("corruptedSession");
            setScreen("welcome");
            return;
          }
          setSession(parsed);
          if (Date.parse(parsed.expires_at) <= Date.now()) {
            await clearSessionData();
            await clearPinVerifier();
            setSession(null);
            setScreen("expired");
          } else if (!(await hasPinVerifier())) {
            await clearSessionData();
            setSession(null);
            setErrorKey("pinSetupInterrupted");
            setScreen("phone");
          } else {
            setScreen("pinLogin");
          }
        } else {
          setScreen("welcome");
        }
      } catch {
        setScreen("welcome");
        setErrorKey("secureStorageError");
      }
    })();
  }, []);

  async function chooseLanguage(value: Language) {
    setLanguage(value);
    try {
      await SecureStore.setItemAsync(LANGUAGE_KEY, value);
    } catch {
      setErrorKey("secureStorageError");
    }
  }

  async function sendOtp() {
    setErrorKey(null);
    setNoticeKey(null);
    if (!/^\+[1-9]\d{7,14}$/.test(phone)) {
      setErrorKey("invalidPhone");
      return;
    }
    setBusy(true);
    try {
      await authApi.requestOtp(phone);
      await SecureStore.setItemAsync(PHONE_KEY, phone);
      setNoticeKey("otpRequestHint");
      setScreen("otp");
    } catch (e) {
      setErrorKey(e instanceof AuthError ? errorKeyFor(e) : "secureStorageError");
    } finally {
      setBusy(false);
    }
  }

  async function register() {
    setErrorKey(null);
    setNoticeKey(null);
    if (!/^\d{6}$/.test(otp)) {
      setErrorKey("invalidOtp");
      return;
    }
    setBusy(true);
    let registrationComplete = false;
    try {
      let deviceUid = await SecureStore.getItemAsync(DEVICE_KEY);
      if (!deviceUid) {
        const bytes = await Crypto.getRandomBytesAsync(16);
        deviceUid = Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
        await SecureStore.setItemAsync(DEVICE_KEY, deviceUid);
      }
      const result = await authApi.register(phone, otp, deviceUid);
      registrationComplete = true;
      await SecureStore.setItemAsync(SESSION_KEY, JSON.stringify(result));
      setSession(result);
      setScreen("createPin");
    } catch (e) {
      if (registrationComplete) {
        setOtp("");
        setScreen("phone");
        setErrorKey("secureStorageError");
      } else {
        setErrorKey(e instanceof AuthError ? errorKeyFor(e) : "secureStorageError");
      }
    } finally {
      setBusy(false);
    }
  }

  async function savePin() {
    if (busy) return;
    setErrorKey(null);
    if (!/^\d{4,6}$/.test(pin)) {
      setErrorKey("invalidPinFormat");
      return;
    }
    if (pin !== confirmPin) {
      setErrorKey("pinMismatch");
      return;
    }
    setBusy(true);
    try {
      await createPin(pin);
      setPin("");
      setConfirmPin("");
      setOfflineUnlock(false);
      setTab("cases");
      setRoute({ name: "tabs" });
      setScreen("app");
    } catch {
      setErrorKey("secureStorageError");
    } finally {
      setBusy(false);
    }
  }

  async function signInWithPin() {
    if (busy) return;
    setBusy(true);
    try {
      await signInWithPinFlow();
    } finally {
      setBusy(false);
    }
  }

  async function refreshSavedSession() {
    const saved = sessionRef.current;
    if (!saved) throw new AuthError("UNAUTHENTICATED");
    const refreshed = await authApi.refresh(saved.refresh_token);
    const currentSession = { ...saved, ...refreshed };
    sessionRef.current = currentSession;
    setSession(currentSession);
    await SecureStore.setItemAsync(SESSION_KEY, JSON.stringify(currentSession));
    return currentSession;
  }

  async function signInWithPinFlow() {
    setErrorKey(null);
    if (!session) {
      setErrorKey("missingSession");
      setScreen("welcome");
      return;
    }
    try {
      if (!(await hasPinVerifier())) {
        await clearSessionData();
        setSession(null);
        setErrorKey("pinSetupInterrupted");
        setScreen("phone");
        return;
      }
      const valid = await verifyPin(pin);
      if (!valid) {
        setErrorKey("invalidPin");
        return;
      }
    } catch (e) {
      setErrorKey(e instanceof Error && e.message === "PIN_LOCKED" ? "pinLocked" : "secureStorageError");
      return;
    }
    try {
      await refreshSavedSession();
      setPin("");
      setOfflineUnlock(false);
      setTab("cases");
      setRoute({ name: "tabs" });
      setScreen("app");
    } catch (e) {
      if (e instanceof AuthError && e.code === "DEVICE_REVOKED") {
        setSession(null);
        setScreen("revoked");
        try {
          await clearPinData();
        } catch {
          setErrorKey("secureStorageError");
        }
      } else if (e instanceof AuthError && (e.code === "SESSION_EXPIRED" || e.code === "UNAUTHENTICATED")) {
        setSession(null);
        setScreen("expired");
        try {
          await clearSessionData();
          await clearPinVerifier();
        } catch {
          setErrorKey("secureStorageError");
        }
      } else if (e instanceof AuthError && e.code === "NETWORK") {
        setPin("");
        setOfflineUnlock(true);
        setTab("cases");
        setRoute({ name: "tabs" });
        setScreen("app");
      } else {
        setErrorKey(e instanceof AuthError ? errorKeyFor(e) : "secureStorageError");
      }
    }
  }

  async function retryConnection() {
    if (busy) return;
    setErrorKey(null);
    setBusy(true);
    try {
      await refreshSavedSession();
      setOfflineUnlock(false);
      void syncNow();
    } catch (e) {
      if (e instanceof AuthError && e.code === "DEVICE_REVOKED") {
        setSession(null);
        setScreen("revoked");
        try {
          await clearPinData();
        } catch {
          setErrorKey("secureStorageError");
        }
      } else if (e instanceof AuthError && (e.code === "SESSION_EXPIRED" || e.code === "UNAUTHENTICATED")) {
        setSession(null);
        setScreen("expired");
        try {
          await clearSessionData();
          await clearPinVerifier();
        } catch {
          setErrorKey("secureStorageError");
        }
      } else {
        setErrorKey(e instanceof AuthError ? errorKeyFor(e) : "secureStorageError");
      }
    } finally {
      setBusy(false);
    }
  }

  async function logout() {
    setErrorKey(null);
    if (!session?.access_token) {
      setErrorKey("missingSession");
      return;
    }
    try {
      if ((await readCounts()).pending > 0) {
        setErrorKey("unsentBlocksLogout");
        return;
      }
    } catch {
      // ignore missing DB
    }
    let serverRevoked = false;
    try {
      setBusy(true);
      let accessToken = session.access_token;
      try {
        const refreshed = await authApi.refresh(session.refresh_token);
        const currentSession = { ...session, ...refreshed };
        setSession(currentSession);
        await SecureStore.setItemAsync(SESSION_KEY, JSON.stringify(currentSession));
        accessToken = currentSession.access_token;
      } catch (e) {
        if (e instanceof AuthError && (e.code === "NETWORK" || e.code === "UNAUTHENTICATED")) {
          await authApi.logout(accessToken);
          serverRevoked = true;
        } else {
          throw e;
        }
      }
      if (!serverRevoked) {
        await authApi.logout(accessToken);
        serverRevoked = true;
      }
      await clearPinData();
      setSession(null);
      setPin("");
      setConfirmPin("");
      setOfflineUnlock(false);
      setRoute({ name: "tabs" });
      setScreen("welcome");
    } catch (e) {
      if (serverRevoked) {
        setSession(null);
        setScreen("welcome");
        setErrorKey("secureStorageError");
      } else if (e instanceof AuthError && e.code === "DEVICE_REVOKED") {
        setSession(null);
        setScreen("revoked");
        try {
          await clearPinData();
        } catch {
          setErrorKey("secureStorageError");
        }
      } else if (e instanceof AuthError && e.code === "SESSION_EXPIRED") {
        setSession(null);
        setScreen("expired");
        try {
          await clearSessionData();
          await clearPinVerifier();
        } catch {
          setErrorKey("secureStorageError");
        }
      } else {
        setErrorKey("logoutFailed");
      }
    } finally {
      setBusy(false);
    }
  }

  async function reregisterAfterRevocation() {
    try {
      await clearPinData();
      setSession(null);
      setPin("");
      setConfirmPin("");
      setOtp("");
      setErrorKey(null);
      setNoticeKey(null);
      setScreen("phone");
    } catch {
      setErrorKey("secureStorageError");
    }
  }

  function handleOutcomeSaved(caseId: string, result: OutcomeResult | null) {
    bumpRevision();
    if (result === "PROMISED") setRoute({ name: "promise", caseId });
    else if (result === "PAID_NOW") setRoute({ name: "collect", caseId });
    else if (result === "CLAIMS_PAID") setRoute({ name: "dispute", caseId, initialType: "PAID_CLAIM" });
    else if (result === "DISPUTE") setRoute({ name: "dispute", caseId });
    else {
      setToast(translate(language, "outcomeSavedNotice"));
      setRoute({ name: "case", caseId });
    }
  }

  function handleFlowSaved(caseId: string, msg: string) {
    bumpRevision();
    setToast(msg);
    setRoute({ name: "case", caseId });
  }

  if (screen === "loading") {
    return (
      <View style={styles.center}>
        <ActivityIndicator color={colors.brand} />
        <Text style={styles.loadingText}>{t.loading}</Text>
      </View>
    );
  }

  if (screen === "app" && session) {
    const syncAttention = counts.pending + counts.failed;
    const goSyncTab = () => {
      setRoute({ name: "tabs" });
      setTab("sync");
    };
    const goAuthLetter = () => setRoute({ name: "authLetter" });

    return (
      <SafeAreaView style={styles.page}>
        <StatusBar barStyle="dark-content" backgroundColor={colors.surface} />
        {route.name === "authLetter" ? (
          <AuthLetterScreen profile={agentProfile} demoMode={demoMode} lang={language} onClose={() => setRoute({ name: "tabs" })} />
        ) : route.name === "settings" ? (
          <SettingsScreen
            lang={language}
            demoMode={demoMode}
            deviceId={session.device_id}
            pendingCount={counts.pending}
            errorKey={errorKey}
            busy={busy}
            onSelectLanguage={(l) => void chooseLanguage(l)}
            onLogout={() => void logout()}
            onBack={() => {
              setErrorKey(null);
              setRoute({ name: "tabs" });
            }}
          />
        ) : route.name === "call" && caseDetail ? (
          <CallScreen
            detail={caseDetail}
            tokens={tokens}
            lang={language}
            onBack={() => setRoute({ name: "case", caseId: route.caseId })}
            onEnded={(contactAttemptId, noticeToast) => {
              bumpRevision();
              setToast(noticeToast);
              setRoute({ name: "outcome", caseId: route.caseId, mode: "CALL", contactAttemptId });
            }}
          />
        ) : route.name === "mfiMeeting" && caseDetail ? (
          <MfiMeetingScreen
            detail={caseDetail}
            lang={language}
            onBack={() => setRoute({ name: "case", caseId: route.caseId })}
            onSaved={(msg) => handleFlowSaved(route.caseId, msg)}
          />
        ) : route.name === "checkin" && caseDetail ? (
          <CheckInScreen
            detail={caseDetail}
            online={sync.online}
            lang={language}
            onBack={() => setRoute({ name: "case", caseId: route.caseId })}
            onCheckedIn={(visitId) => {
              bumpRevision();
              setToast(translate(language, "checkInSavedNotice"));
              setRoute({ name: "outcome", caseId: route.caseId, mode: "VISIT", visitId });
            }}
          />
        ) : route.name === "outcome" && caseDetail ? (
          <OutcomeScreen
            detail={caseDetail}
            mode={route.mode}
            visitId={route.visitId}
            contactAttemptId={route.contactAttemptId}
            lang={language}
            onBack={() => setRoute({ name: "case", caseId: route.caseId })}
            onSaved={(res) => handleOutcomeSaved(route.caseId, res)}
          />
        ) : route.name === "promise" && caseDetail ? (
          <PromiseScreen
            detail={caseDetail}
            lang={language}
            onBack={() => setRoute({ name: "case", caseId: route.caseId })}
            onSaved={(msg) => handleFlowSaved(route.caseId, msg)}
          />
        ) : route.name === "dispute" && caseDetail ? (
          <DisputeScreen
            detail={caseDetail}
            initialType={route.initialType}
            lang={language}
            onBack={() => setRoute({ name: "case", caseId: route.caseId })}
            onSaved={(msg) => handleFlowSaved(route.caseId, msg)}
          />
        ) : route.name === "note" && caseDetail ? (
          <NoteScreen
            detail={caseDetail}
            online={sync.online}
            tokens={tokens}
            lang={language}
            onBack={() => setRoute({ name: "case", caseId: route.caseId })}
            onSaved={(msg) => handleFlowSaved(route.caseId, msg)}
            onSync={() => void syncNow()}
          />
        ) : route.name === "collect" && caseDetail ? (
          <CollectScreen
            detail={caseDetail}
            online={sync.online}
            tokens={tokens}
            onSync={() => void syncNow()}
            onRecorded={bumpRevision}  // saving the row starts the sync
            lang={language}
            onBack={() => setRoute({ name: "case", caseId: route.caseId })}
          />
        ) : route.name === "case" && caseDetail ? (
          <CaseScreen
            detail={caseDetail}
            lang={language}
            online={sync.online}
            running={sync.running}
            counts={counts}
            toast={toast}
            onClearToast={() => setToast(null)}
            onBack={() => {
              setToast(null);
              setRoute({ name: "tabs" });
            }}
            onOpenSync={goSyncTab}
            onOpenIdCard={goAuthLetter}
            onOpenCall={() => setRoute({ name: "call", caseId: route.caseId })}
            onOpenCheckIn={() => setRoute({ name: "checkin", caseId: route.caseId })}
            onOpenMfiMeeting={() => setRoute({ name: "mfiMeeting", caseId: route.caseId })}
            onOpenNote={() => setRoute({ name: "note", caseId: route.caseId })}
            onOpenOutcome={(mode) => setRoute({ name: "outcome", caseId: route.caseId, mode })}
            onOpenPromise={() => setRoute({ name: "promise", caseId: route.caseId })}
            onOpenDispute={() => setRoute({ name: "dispute", caseId: route.caseId })}
            onOpenCollect={() => setRoute({ name: "collect", caseId: route.caseId })}
            onRefresh={() => void syncNow()}
            onReminderSaved={(msg) => {
              bumpRevision();
              setToast(msg);
            }}
          />
        ) : (
          <View style={styles.tabHost}>
            <View style={styles.tabBody}>
              {tab === "cases" && (
                <WorklistScreen
                  items={worklist}
                  sortMode={sortMode}
                  onChangeSortMode={setSortMode}
                  onSelectCase={(caseId) => {
                    setToast(null);
                    setRoute({ name: "case", caseId });
                  }}
                  lang={language}
                  online={sync.online}
                  running={sync.running}
                  lastSynced={lastSynced}
                  counts={counts}
                  demoMode={demoMode}
                  storageError={storageError}
                  offlineUnlock={offlineUnlock}
                  onOpenSync={goSyncTab}
                  onRefresh={() => void syncNow()}
                  onRetryConnection={() => void retryConnection()}
                  busy={busy}
                />
              )}
              {tab === "sync" && (
                <SyncScreen
                  lang={language}
                  online={sync.online}
                  running={sync.running}
                  syncError={sync.error}
                  lastSynced={lastSynced}
                  counts={counts}
                  failedRows={failedRows}
                  demoMode={demoMode}
                  onSyncNow={() => void syncNow()}
                  onDismissFailed={(clientUuid) => void dismissFailedRow(clientUuid)}
                />
              )}
              {tab === "progress" && (
                <ProgressScreen
                  lang={language}
                  demoMode={demoMode}
                  tokens={tokens}
                  agentId={session?.user.id ?? agentProfile?.id ?? ""}
                  online={sync.online}
                  syncTick={sync.tick}
                />
              )}
              {tab === "me" && (
                <MeScreen
                  profile={agentProfile}
                  demoMode={demoMode}
                  lang={language}
                  running={sync.running}
                  pendingCount={counts.pending}
                  onOpenAuthLetter={goAuthLetter}
                  onOpenSettings={() => {
                    setErrorKey(null);
                    setRoute({ name: "settings" });
                  }}
                  onRefresh={() => void syncNow()}
                />
              )}
            </View>

            {/* 4-tab bottom navigation (`User Flows` §4, `Wireframes` M02 line 88, 56dp minHeight). */}
            <View style={styles.tabBar}>
              {([
                { id: "cases", sym: "≡", label: t.tabCases },
                { id: "sync", sym: "⟳", label: syncAttention > 0 ? `${t.tabSync} (${syncAttention})` : t.tabSync },
                { id: "progress", sym: "◔", label: t.tabProgress },
                { id: "me", sym: "▪", label: t.tabMe },
              ] as const).map((item) => {
                const active = tab === item.id;
                return (
                  <Pressable
                    key={item.id}
                    onPress={() => setTab(item.id)}
                    accessibilityRole="tab"
                    accessibilityLabel={item.label}
                    accessibilityState={{ selected: active }}
                    style={[styles.tabBtn, active ? styles.tabBtnActive : null]}
                  >
                    <HiddenSymbol symbol={item.sym} color={active ? colors.brand : colors.ink2} sizeStyle={type.body} />
                    <Text style={[styles.tabLabel, active ? styles.tabTextActive : null]} numberOfLines={1}>{item.label}</Text>
                  </Pressable>
                );
              })}
            </View>
          </View>
        )}
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView style={styles.page}>
      <StatusBar barStyle="dark-content" backgroundColor={colors.surface} />
      <View style={styles.authHeader}>
        <Text style={styles.brand}>{t.appName}</Text>
        <HonestyStrip isSynthetic demoMode={false} lang={language} />
      </View>
      <ScrollView contentContainerStyle={styles.authContent} keyboardShouldPersistTaps="handled">
        {screen !== "pinLogin" ? (
          <View style={styles.langWrap}>
            <LanguagePicker language={language} onSelect={(l) => void chooseLanguage(l)} />
          </View>
        ) : null}

        {screen === "welcome" && (
          <View style={styles.card}>
            <Text style={styles.title}>{t.welcome}</Text>
            {errorKey ? <Banner tone="bad" text={translate(language, errorKey)} /> : null}
            <ActionButton label={t.continue} tall onPress={() => setScreen("phone")} disabled={busy} />
          </View>
        )}
        {screen === "phone" && (
          <View style={styles.card}>
            <Text style={styles.title}>{t.phoneTitle}</Text>
            <FormField
              label={t.phoneTitle}
              helper={t.phoneHelper}
              value={phone}
              onChangeText={setPhone}
              placeholder={t.phonePlaceholder}
              keyboardType="phone-pad"
            />
            {errorKey ? <Banner tone="bad" text={translate(language, errorKey)} /> : null}
            <ActionButton label={t.sendOtp} tall loading={busy} onPress={() => void sendOtp()} disabled={busy} />
          </View>
        )}
        {screen === "otp" && (
          <View style={styles.card}>
            <Text style={styles.title}>{t.otpTitle}</Text>
            {noticeKey ? <Banner tone="info" text={translate(language, noticeKey)} /> : null}
            <FormField
              label={t.otpTitle}
              helper={t.otpHelper}
              value={otp}
              onChangeText={setOtp}
              placeholder={t.otpPlaceholder}
              keyboardType="number-pad"
              maxLength={6}
            />
            {errorKey ? <Banner tone="bad" text={translate(language, errorKey)} /> : null}
            <ActionButton label={t.verify} tall loading={busy} onPress={() => void register()} disabled={busy} />
          </View>
        )}
        {screen === "createPin" && (
          <View style={styles.card}>
            <Text style={styles.title}>{t.createPin}</Text>
            <FormField
              label={t.createPin}
              helper={t.pinHelper}
              value={pin}
              onChangeText={setPin}
              placeholder={t.pinPlaceholder}
              secureTextEntry
              keyboardType="number-pad"
              maxLength={6}
            />
            <FormField
              label={t.confirmPin}
              value={confirmPin}
              onChangeText={setConfirmPin}
              placeholder={t.pinPlaceholder}
              secureTextEntry
              keyboardType="number-pad"
              maxLength={6}
            />
            {errorKey ? <Banner tone="bad" text={translate(language, errorKey)} /> : null}
            <ActionButton label={t.continue} tall loading={busy} onPress={() => void savePin()} disabled={busy} />
          </View>
        )}
        {screen === "pinLogin" && (
          <View style={styles.card}>
            <Text style={styles.title}>{t.enterPin}</Text>
            <FormField
              label={t.enterPin}
              value={pin}
              onChangeText={setPin}
              placeholder={t.pinPlaceholder}
              secureTextEntry
              keyboardType="number-pad"
              maxLength={6}
            />
            {errorKey ? <Banner tone="bad" text={translate(language, errorKey)} /> : null}
            <ActionButton label={t.continue} tall loading={busy} onPress={() => void signInWithPin()} disabled={busy} />
          </View>
        )}
        {screen === "revoked" && (
          <View style={styles.card}>
            <Text style={styles.title}>{t.revoked}</Text>
            <Text style={styles.emptyText}>{t.revokedText}</Text>
            {errorKey ? <Banner tone="bad" text={translate(language, errorKey)} /> : null}
            <ActionButton label={t.continue} tall onPress={() => void reregisterAfterRevocation()} />
          </View>
        )}
        {screen === "expired" && (
          <View style={styles.card}>
            <Text style={styles.title}>{t.sessionExpired}</Text>
            <Text style={styles.emptyText}>{t.sessionExpiredText}</Text>
            {errorKey ? <Banner tone="bad" text={translate(language, errorKey)} /> : null}
            <ActionButton label={t.continue} tall onPress={() => setScreen("phone")} />
          </View>
        )}
      </ScrollView>
    </SafeAreaView>
  );
}

function errorKeyFor(error: unknown): TranslationKey {
  if (!(error instanceof AuthError)) return "serverError";
  if (error.code === "NETWORK") return "networkError";
  if (error.code === "API_NOT_CONFIGURED") return "apiNotConfigured";
  if (error.code === "API_URL_INVALID") return "apiUrlInvalid";
  if (error.code === "BAD_CREDENTIALS") return "otpError";
  return "serverError";
}

const styles = StyleSheet.create({
  page: {
    flex: 1,
    backgroundColor: colors.bg,
    paddingTop: Platform.OS === "android" ? StatusBar.currentHeight ?? 0 : 0,
  },
  center: { flex: 1, alignItems: "center", justifyContent: "center", backgroundColor: colors.bg, gap: space.s2 },
  loadingText: { ...type.body, color: colors.ink },
  tabHost: { flex: 1 },
  tabBody: { flex: 1 },
  tabBar: {
    minHeight: 56,
    flexDirection: "row",
    backgroundColor: colors.surface,
    borderTopWidth: 1,
    borderColor: colors.line,
  },
  tabBtn: {
    flex: 1,
    minHeight: 56,
    alignItems: "center",
    justifyContent: "center",
    paddingHorizontal: space.s1,
    paddingVertical: space.s1,
    gap: space.s1,
  },
  tabBtnActive: { backgroundColor: colors.brandSoft },
  tabLabel: { ...type.caption, ...type.tabular, color: colors.ink2, fontWeight: "600" },
  tabTextActive: { color: colors.brand, fontWeight: "700" },
  authHeader: {
    minHeight: 56,
    paddingHorizontal: space.s4,
    paddingVertical: space.s2,
    backgroundColor: colors.surface,
    borderBottomWidth: 1,
    borderColor: colors.line,
  },
  brand: { ...type.title2, color: colors.brand },
  authContent: { padding: space.s4, paddingBottom: space.s6 },
  langWrap: { marginBottom: space.s3 },
  card: {
    backgroundColor: colors.surface,
    borderRadius: radius.card,
    padding: space.s5,
    borderWidth: 1,
    borderColor: colors.line,
    gap: space.s3,
  },
  title: { ...type.title2, color: colors.ink },
  emptyText: { ...type.body, color: colors.ink, textAlign: "center" },
});
