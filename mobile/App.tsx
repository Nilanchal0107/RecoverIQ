import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { ActivityIndicator, Pressable, RefreshControl, ScrollView, StatusBar, StyleSheet, Text, TextInput, View } from "react-native";
import * as SecureStore from "expo-secure-store";
import * as Crypto from "expo-crypto";
import { AuthError, authApi, DeviceSession, isDeviceSession } from "./src/auth";
import { Language, TranslationKey, translate, translations } from "./src/localization";
import { clearPinData, clearPinVerifier, clearSessionData, createPin, DEVICE_KEY, hasPinVerifier, LANGUAGE_KEY, PHONE_KEY, SESSION_KEY, verifyPin } from "./src/pin";
import { CachedCase, FailedRow, readCases, readCounts, readFailed, readLastSynced, SyncCounts, useSync } from "./src/sync";

type Screen = "loading" | "welcome" | "phone" | "otp" | "createPin" | "pinLogin" | "home" | "sync" | "revoked" | "expired";

export default function App() {
  const [screen, setScreen] = useState<Screen>("loading");
  const [language, setLanguage] = useState<Language>("en");
  const [phone, setPhone] = useState("");
  const [otp, setOtp] = useState("");
  const [pin, setPin] = useState("");
  const [confirmPin, setConfirmPin] = useState("");
  const [errorKey, setErrorKey] = useState<TranslationKey | null>(null);
  const [noticeKey, setNoticeKey] = useState<TranslationKey | null>(null);
  const [session, setSession] = useState<DeviceSession | null>(null);
  const [busy, setBusy] = useState(false);
  const [offlineUnlock, setOfflineUnlock] = useState(false);
  const t = translations[language];
  const sessionRef = useRef(session);
  sessionRef.current = session;
  const [counts, setCounts] = useState<SyncCounts>({ pending: 0, sent: 0, failed: 0 });
  const [failedRows, setFailedRows] = useState<FailedRow[]>([]);
  const [cases, setCases] = useState<CachedCase[]>([]);
  const [lastSynced, setLastSynced] = useState<string | null>(null);
  const [storageError, setStorageError] = useState(false);
  const signedIn = Boolean(session) && (screen === "home" || screen === "sync");

  const onRevoked = useCallback(() => {
    // The sync engine already deleted the database and its key (R07-BR4); now the session and PIN.
    setSession(null);
    setScreen("revoked");
    clearPinData().catch(() => setErrorKey("secureStorageError"));
  }, []);
  const tokens = useMemo(() => ({
    current: () => sessionRef.current?.access_token ?? "",
    refresh: async () => (await refreshSavedSession()).access_token,
  }), []);
  const { state: sync, syncNow } = useSync(tokens, signedIn, onRevoked);

  useEffect(() => {
    if (!signedIn) return;
    (async () => {
      try {
        const [c, f, list, last] = await Promise.all([readCounts(), readFailed(), readCases(), readLastSynced()]);
        setCounts(c);
        setFailedRows(f);
        setCases(list);
        setLastSynced(last);
        setStorageError(false);
      } catch {
        setStorageError(true);  // SQLCIPHER_MISSING or no secure storage: nothing is stored in the clear
      }
    })();
  }, [signedIn, sync.tick, screen]);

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
      setScreen("home");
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
      setScreen("home");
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
        setScreen("home");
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
        setErrorKey("unsentBlocksLogout");  // signing out wipes the database: never lose unsent work (R07-BR5)
        return;
      }
    } catch {
      // no readable database means nothing unsent to lose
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

  const languages: Language[] = ["en", "hi", "mr"];

  function Header() {
    return (
      <View style={styles.header}>
        <Text style={styles.brand}>{t.appName}</Text>
      </View>
    );
  }

  function LanguagePicker() {
    return (
      <View style={styles.languageRow}>
        {languages.map((value) => (
          <Pressable
            key={value}
            onPress={() => chooseLanguage(value)}
            style={[styles.chip, language === value && styles.chipActive]}
            accessibilityRole="button"
            accessibilityLabel={value.toUpperCase()}
            accessibilityState={{ selected: language === value }}
          >
            <Text style={[styles.chipText, language === value && styles.chipTextActive]}>{value.toUpperCase()}</Text>
          </Pressable>
        ))}
      </View>
    );
  }

  if (screen === "loading") return <View style={styles.center}><ActivityIndicator /><Text>{t.loading}</Text></View>;

  return (
    <View style={styles.page}>
      <StatusBar barStyle="dark-content" />
      <Header />
      <ScrollView
        contentContainerStyle={styles.content}
        keyboardShouldPersistTaps="handled"
        refreshControl={signedIn ? <RefreshControl refreshing={sync.running} onRefresh={() => void syncNow()} /> : undefined}
      >
        {screen !== "home" && screen !== "pinLogin" && <LanguagePicker />}

        {screen === "welcome" && (
          <View style={styles.card}>
            <Text style={styles.title}>{t.welcome}</Text>
            {errorKey ? <Text style={styles.error} accessibilityRole="alert">{translate(language, errorKey)}</Text> : null}
            <Button label={t.continue} onPress={() => setScreen("phone")} disabled={busy} />
          </View>
        )}
        {screen === "phone" && (
          <View style={styles.card}>
            <Text style={styles.title}>{t.phoneTitle}</Text>
            <TextInput style={styles.input} value={phone} onChangeText={setPhone} placeholder={t.phonePlaceholder} keyboardType="phone-pad" accessibilityLabel={t.phoneTitle} />
            {errorKey ? <Text style={styles.error} accessibilityRole="alert">{translate(language, errorKey)}</Text> : null}
            <Button label={t.sendOtp} onPress={sendOtp} disabled={busy} />
          </View>
        )}
        {screen === "otp" && (
          <View style={styles.card}>
            <Text style={styles.title}>{t.otpTitle}</Text>
            {noticeKey ? <Text style={styles.notice}>{translate(language, noticeKey)}</Text> : null}
            <TextInput style={styles.input} value={otp} onChangeText={setOtp} placeholder={t.otpPlaceholder} keyboardType="number-pad" maxLength={6} accessibilityLabel={t.otpTitle} />
            {errorKey ? <Text style={styles.error} accessibilityRole="alert">{translate(language, errorKey)}</Text> : null}
            <Button label={t.verify} onPress={register} disabled={busy} />
          </View>
        )}
        {screen === "createPin" && (
          <View style={styles.card}>
            <Text style={styles.title}>{t.createPin}</Text>
            <TextInput style={styles.input} value={pin} onChangeText={setPin} placeholder={t.pinPlaceholder} secureTextEntry keyboardType="number-pad" maxLength={6} accessibilityLabel={t.createPin} />
            <Text style={styles.label}>{t.confirmPin}</Text>
            <TextInput style={styles.input} value={confirmPin} onChangeText={setConfirmPin} placeholder={t.pinPlaceholder} secureTextEntry keyboardType="number-pad" maxLength={6} accessibilityLabel={t.confirmPin} />
            {errorKey ? <Text style={styles.error} accessibilityRole="alert">{translate(language, errorKey)}</Text> : null}
            <Button label={t.continue} onPress={savePin} disabled={busy} />
          </View>
        )}
        {screen === "pinLogin" && (
          <View style={styles.card}>
            <Text style={styles.title}>{t.enterPin}</Text>
            <TextInput style={styles.input} value={pin} onChangeText={setPin} placeholder={t.pinPlaceholder} secureTextEntry keyboardType="number-pad" maxLength={6} accessibilityLabel={t.enterPin} />
            {errorKey ? <Text style={styles.error} accessibilityRole="alert">{translate(language, errorKey)}</Text> : null}
            <Button label={t.continue} onPress={signInWithPin} disabled={busy} />
          </View>
        )}
        {screen === "home" && (
          <View style={styles.card}>
            <Text style={styles.title}>{t.home}</Text>
            {offlineUnlock ? <Text style={styles.notice}>{translate(language, "offlineUnlock")}</Text> : null}
            {offlineUnlock ? <Button label={t.retryConnection} onPress={retryConnection} disabled={busy} /> : null}
            {storageError ? <Text style={styles.error} accessibilityRole="alert">{t.storageUnavailable}</Text> : null}
            <Text style={styles.label}>
              {lastSynced ? `${t.lastSynced} ${hhmm(lastSynced)}` : t.notSynced}
              {sync.online ? "" : ` · ${t.offline}`}
            </Text>
            {cases.length === 0 ? (
              <View style={styles.empty}><Text style={styles.emptyText}>{t.emptyWork}</Text></View>
            ) : (
              cases.map((c) => (
                <View key={c.id} style={styles.caseRow}>
                  <Text style={styles.caseName}>{c.borrower ?? c.id.slice(0, 8)}</Text>
                  <Text style={styles.caseMeta}>{c.status}{c.readOnly ? ` · ${t.readOnly}` : ""}</Text>
                  {c.unsent > 0 ? <Text style={styles.badge}>{`${t.unsent} ${c.unsent}`}</Text> : null}
                </View>
              ))
            )}
            <Button label={`${t.syncTitle} (${counts.pending})`} onPress={() => setScreen("sync")} />
            <Text style={styles.label}>{t.languageSettings}</Text>
            <LanguagePicker />
            {errorKey ? <Text style={styles.error} accessibilityRole="alert">{translate(language, errorKey)}</Text> : null}
            <Button label={t.logout} onPress={logout} disabled={busy} />
          </View>
        )}
        {screen === "sync" && (
          <View style={styles.card}>
            <Text style={styles.title}>{t.syncTitle}</Text>
            <Text style={styles.label}>{lastSynced ? `${t.lastSynced} ${hhmm(lastSynced)}` : t.notSynced}</Text>
            <View style={styles.countRow}>
              {([["pending", counts.pending], ["sent", counts.sent], ["failed", counts.failed]] as const).map(([key, n]) => (
                <View key={key} style={styles.count}>
                  <Text style={styles.countNumber}>{n}</Text>
                  <Text style={styles.caseMeta}>{t[key]}</Text>
                </View>
              ))}
            </View>
            {sync.error && sync.error !== "NETWORK" ? <Text style={styles.error}>{t.syncFailed}</Text> : null}
            {failedRows.length > 0 ? <Text style={styles.label}>{t.failed}</Text> : null}
            {failedRows.map((r) => (
              <View key={r.client_uuid} style={styles.caseRow}>
                <Text style={styles.caseName}>{r.action_type}</Text>
                <Text style={styles.caseMeta}>{r.reason}</Text>
              </View>
            ))}
            <Button label={sync.online ? t.syncNow : t.offline} onPress={() => void syncNow()} disabled={!sync.online || sync.running} />
            <Button label={t.back} onPress={() => setScreen("home")} />
          </View>
        )}
        {(screen === "revoked") && (
          <View style={styles.card}>
            <Text style={styles.title}>{t.revoked}</Text>
            <Text style={styles.emptyText}>{t.revokedText}</Text>
            {errorKey ? <Text style={styles.error} accessibilityRole="alert">{translate(language, errorKey)}</Text> : null}
            <Button label={t.continue} onPress={reregisterAfterRevocation} />
          </View>
        )}
        {screen === "expired" && (
          <View style={styles.card}>
            <Text style={styles.title}>{t.sessionExpired}</Text>
            <Text style={styles.emptyText}>{t.sessionExpiredText}</Text>
            {errorKey ? <Text style={styles.error} accessibilityRole="alert">{translate(language, errorKey)}</Text> : null}
            <Button label={t.continue} onPress={() => setScreen("phone")} />
          </View>
        )}
      </ScrollView>
    </View>
  );
}

function hhmm(iso: string) {
  const d = new Date(iso);
  return `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
}

function errorKeyFor(error: unknown): TranslationKey {
  if (!(error instanceof AuthError)) return "serverError";
  if (error.code === "NETWORK") return "networkError";
  if (error.code === "API_NOT_CONFIGURED") return "apiNotConfigured";
  if (error.code === "API_URL_INVALID") return "apiUrlInvalid";
  if (error.code === "BAD_CREDENTIALS") return "otpError";
  return "serverError";
}

function Button({ label, onPress, disabled = false }: { label: string; onPress: () => void; disabled?: boolean }) {
  return (
    <Pressable
      style={[styles.button, disabled && styles.buttonDisabled]}
      onPress={onPress}
      disabled={disabled}
      accessibilityRole="button"
      accessibilityLabel={label}
      accessibilityState={{ disabled }}
    >
      {disabled ? <ActivityIndicator color="#ffffff" /> : <Text style={styles.buttonText}>{label}</Text>}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  page: { flex: 1, backgroundColor: "#f4f7f9" },
  center: { flex: 1, alignItems: "center", justifyContent: "center" },
  header: { height: 64, paddingHorizontal: 20, justifyContent: "flex-end", paddingBottom: 10, backgroundColor: "#ffffff", borderBottomWidth: 1, borderColor: "#dce4e8" },
  brand: { fontSize: 22, fontWeight: "800", color: "#123d52" },
  content: { padding: 16, paddingBottom: 40 },
  card: { backgroundColor: "#ffffff", borderRadius: 12, padding: 20, borderWidth: 1, borderColor: "#dce4e8" },
  title: { fontSize: 24, lineHeight: 32, fontWeight: "700", color: "#17364a", marginBottom: 18 },
  label: { marginTop: 10, marginBottom: 6, color: "#17364a" },
  input: { minHeight: 52, borderWidth: 1, borderColor: "#8aa1ac", borderRadius: 8, paddingHorizontal: 14, fontSize: 18, color: "#17364a", backgroundColor: "#ffffff" },
  button: { minHeight: 52, marginTop: 16, borderRadius: 8, backgroundColor: "#087a8b", alignItems: "center", justifyContent: "center", paddingHorizontal: 16 },
  buttonDisabled: { opacity: 0.7 },
  buttonText: { color: "#ffffff", fontSize: 18, fontWeight: "700" },
  error: { marginTop: 10, color: "#9b2c2c", fontSize: 16 },
  notice: { marginBottom: 12, color: "#365b68", fontSize: 16, lineHeight: 23 },
  languageRow: { flexDirection: "row", gap: 8, marginBottom: 12 },
  chip: { minWidth: 64, minHeight: 44, borderWidth: 1, borderColor: "#8aa1ac", borderRadius: 22, alignItems: "center", justifyContent: "center", backgroundColor: "#ffffff" },
  chipActive: { backgroundColor: "#087a8b", borderColor: "#087a8b" },
  chipText: { color: "#17364a", fontWeight: "700" },
  chipTextActive: { color: "#ffffff" },
  empty: { minHeight: 120, borderRadius: 8, backgroundColor: "#edf4f6", alignItems: "center", justifyContent: "center", padding: 16 },
  caseRow: { paddingVertical: 10, borderBottomWidth: 1, borderColor: "#dce4e8" },
  caseName: { fontSize: 17, fontWeight: "700", color: "#17364a" },
  caseMeta: { fontSize: 15, color: "#365b68" },
  badge: { alignSelf: "flex-start", marginTop: 4, paddingHorizontal: 8, paddingVertical: 2, borderRadius: 10, backgroundColor: "#fdecc8", color: "#7a4a00", fontWeight: "700" },
  countRow: { flexDirection: "row", gap: 8, marginVertical: 8 },
  count: { flex: 1, alignItems: "center", padding: 12, borderRadius: 8, backgroundColor: "#edf4f6" },
  countNumber: { fontSize: 26, fontWeight: "800", color: "#17364a" },
  emptyText: { fontSize: 18, lineHeight: 26, color: "#17364a", textAlign: "center" },
});
