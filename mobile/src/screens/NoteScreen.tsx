import React, { useEffect, useState } from "react";
import { StyleSheet, Text, TextInput, View, ScrollView } from "react-native";
import * as Crypto from "expo-crypto";
import {
  RecordingPresets,
  requestRecordingPermissionsAsync,
  setAudioModeAsync,
  useAudioRecorder,
  useAudioRecorderState,
} from "expo-audio";
import { CaseDetailData, RawNote } from "../cases";
import { ActionButton, Banner, FormField, RadioGroup, ScreenHeader } from "../components/Ui";
import { Language, translate } from "../localization";
import { CORRECTION_DAYS, MAX_AUDIO_BYTES, MAX_RECORD_MS, dropRecording, keepRecording, queueAudio, unqueueAudio } from "../notes";
import { TokenSource, apiCall, enqueue } from "../sync";
import { colors, radius, space, type } from "../theme";

type NoteLanguage = "en" | "hi" | "mr";

// R20-BR4: read in the borrower's chosen language, whatever the app's language.
const CONSENT_STATEMENT: Record<NoteLanguage, string> = {
  en: "I will record what you tell me so it is noted correctly on your loan record.",
  hi: "आप जो बताएँगे, उसे मैं रिकॉर्ड करूँगा ताकि वह आपके लोन रिकॉर्ड में सही दर्ज हो।",
  mr: "तुम्ही जे सांगाल ते मी रेकॉर्ड करेन, जेणेकरून ते तुमच्या कर्ज नोंदीत अचूक नोंदवले जाईल.",
};
const LANGUAGE_NAME: Record<NoteLanguage, string> = { en: "English", hi: "हिन्दी", mr: "मराठी" };
// Mono AAC at 64 kbit/s: 2 minutes is about 1 MB, under the 2 MB limit (R20-BR3).
const VOICE_OPTIONS = { ...RecordingPresets.HIGH_QUALITY, numberOfChannels: 1, bitRate: 64_000 };
const POLL_MS = 250;

/** M07 Borrower note: typed, or voice with the borrower's consent; saved offline to the outbox (R20, R07-BR1). */
export function NoteScreen({
  detail,
  online,
  tokens,
  lang,
  onBack,
  onSaved,
  onSync,
}: {
  detail: CaseDetailData;
  online: boolean;
  tokens: TokenSource;
  lang: Language;
  onBack: () => void;
  onSaved: (msg: string) => void;
  onSync: () => void;
}) {
  const { item, borrower, demoMode, effectiveNowMs } = detail;
  const [mode, setMode] = useState<"TEXT" | "VOICE">("TEXT");
  const [language, setLanguage] = useState<NoteLanguage>(borrower.preferredLanguage);  // R20-BR2
  const [text, setText] = useState("");
  const [consent, setConsent] = useState(false);
  const [recorded, setRecorded] = useState<{ uri: string; durationS: number } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const recorder = useAudioRecorder(VOICE_OPTIONS);
  const recState = useAudioRecorderState(recorder, POLL_MS);

  useEffect(() => {
    // One poll early, so the file never runs past 2:00 (R20-BR3).
    if (recState.isRecording && recState.durationMillis >= MAX_RECORD_MS - POLL_MS) void stopRecording();
  }, [recState.isRecording, recState.durationMillis]);

  async function startRecording() {
    setError(null);
    if (!(await requestRecordingPermissionsAsync()).granted) {
      setError(translate(lang, "noteMicDenied"));
      return;
    }
    await dropRecording(recorded?.uri ?? null);
    setRecorded(null);
    await setAudioModeAsync({ allowsRecording: true, playsInSilentMode: true });
    await recorder.prepareToRecordAsync();
    recorder.record();
  }

  async function stopRecording() {
    const ms = recState.durationMillis;
    await recorder.stop();
    if (recorder.uri) {
      setRecorded({ uri: recorder.uri, durationS: Math.min(MAX_RECORD_MS / 1000, Math.max(1, Math.round(ms / 1000))) });
    }
  }

  async function save() {
    if (saving) return;
    setError(null);
    const capturedAt = new Date().toISOString();  // device time (R20-BR8)
    setSaving(true);
    try {
      if (mode === "TEXT") {
        if (!text.trim()) {
          setError(translate(lang, "noteEmptyError"));
          return;
        }
        await enqueue("NOTE_TEXT", item.id, { language, text: text.trim(), captured_at: capturedAt }, null, null,
          undefined, { kind: "TEXT", state: "SYNCED", captured_at: capturedAt });
      } else {
        if (!consent || !recorded) {
          setError(translate(lang, consent ? "noteEmptyError" : "noteConsentNeeded"));
          return;
        }
        const id = Crypto.randomUUID();
        const kept = await keepRecording(recorded.uri, id);
        if (kept.bytes > MAX_AUDIO_BYTES) {
          await dropRecording(kept.uri);
          setRecorded(null);
          setError(translate(lang, "noteTooLarge"));
          return;
        }
        // The file is queued before its JSON row, so a saved note never lacks its audio (R07-BR8).
        await queueAudio(id, kept.uri, kept.sha256);
        try {
          await enqueue("NOTE_VOICE", item.id, {
            language, consent_given: true, audio_sha256: kept.sha256, audio_bytes: kept.bytes,
            duration_s: recorded.durationS, captured_at: capturedAt,
          }, null, null, id, { kind: "VOICE", state: "CAPTURED", captured_at: capturedAt });
        } catch (e) {
          await unqueueAudio(id, kept.uri);
          throw e;
        }
      }
      onSaved(translate(lang, "noteSavedNotice"));
    } catch {
      setError(translate(lang, "storageUnavailable"));
    } finally {
      setSaving(false);
    }
  }

  const recording = recState.isRecording;
  const seconds = Math.floor((recording ? recState.durationMillis : (recorded?.durationS ?? 0) * 1000) / 1000);
  const clock = `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")} / 2:00`;

  return (
    <View style={styles.root}>
      <ScreenHeader
        title={`${translate(lang, "noteTitle")} · ${borrower.name}`}
        lang={lang}
        isSynthetic={item.isSynthetic}
        demoMode={demoMode}
        onBack={onBack}
      />
      <ScrollView style={styles.scroll} contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled">
        <View style={styles.card}>
          <RadioGroup
            options={[
              { value: "TEXT", label: translate(lang, "noteTyped") },
              { value: "VOICE", label: translate(lang, "noteVoice") },
            ] as const}
            selected={mode}
            onSelect={(m) => {
              if (!recording) setMode(m);
            }}
          />
          <Text style={styles.sectionLabel}>{translate(lang, "noteLanguageLabel")}</Text>
          <RadioGroup
            options={(["hi", "mr", "en"] as const).map((l) => ({ value: l, label: LANGUAGE_NAME[l] }))}
            selected={language}
            onSelect={(l) => {
              if (recording || l === language) return;
              setLanguage(l);
              setConsent(false);  // R20-BR4: the statement must be read again in the new language
            }}
          />
        </View>

        {mode === "TEXT" ? (
          <View style={styles.card}>
            <FormField label={translate(lang, "noteTextLabel")} value={text} onChangeText={setText} multiline maxLength={5000} />
          </View>
        ) : (
          <View style={styles.card}>
            <Text style={styles.sectionLabel}>{translate(lang, "noteConsentRead")}</Text>
            <Text style={styles.statement}>{CONSENT_STATEMENT[language]}</Text>
            <ActionButton
              label={`${consent ? "✓ " : ""}${translate(lang, "noteConsentAgreed")}`}
              variant={consent ? "primary" : "secondary"}
              disabled={recording}
              onPress={() => setConsent(!consent)}
            />
            {!consent ? <Banner tone="info" text={translate(lang, "noteConsentNeeded")} /> : null}
            <Text style={styles.clock}>{clock}</Text>
            <Text style={styles.helper}>{translate(lang, "noteRecordLimit")}</Text>
            <ActionButton
              label={translate(lang, recording ? "noteStop" : recorded ? "noteRecordAgain" : "noteRecord")}
              variant={recording ? "danger" : "secondary"}
              disabled={!consent}  // R20-BR4: no recording without consent
              onPress={() => void (recording ? stopRecording() : startRecording())}
            />
          </View>
        )}

        {error ? <Banner tone="bad" text={error} /> : null}

        <Corrections
          notes={detail.timeline.flatMap((e) => (e.kind === "note" ? [e.raw] : []))}
          nowMs={effectiveNowMs}
          online={online}
          tokens={tokens}
          lang={lang}
          onSync={onSync}
        />
      </ScrollView>

      <View style={styles.bottomBar}>
        <ActionButton
          label={translate(lang, "noteSave")}
          tall
          loading={saving}
          disabled={recording || (mode === "VOICE" && (!consent || !recorded))}
          onPress={() => void save()}
        />
      </View>
    </View>
  );
}

/** O59, online only: the agent's own transcribed voice notes from the last 7 days (R20-BR7). */
function Corrections({
  notes, nowMs, online, tokens, lang, onSync,
}: {
  notes: RawNote[]; nowMs: number; online: boolean; tokens: TokenSource; lang: Language; onSync: () => void;
}) {
  const open = notes.filter((n) =>
    n.kind === "VOICE" && n.is_mine !== false && n.transcript
    && nowMs - Date.parse(n.captured_at) <= CORRECTION_DAYS * 86_400_000);
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null);
  if (open.length === 0) return null;

  async function correct(id: string) {
    setMessage(null);
    try {
      await apiCall(tokens, "POST", `/notes/${id}/transcript-versions`, { text: drafts[id] });
      setMessage({ ok: true, text: translate(lang, "noteCorrectSaved") });
      onSync();
    } catch {
      setMessage({ ok: false, text: translate(lang, "noteCorrectError") });
    }
  }

  return (
    <View style={styles.card}>
      <Text style={styles.sectionLabel}>{translate(lang, "noteCorrectTitle")}</Text>
      {open.map((n) => (
        <View key={n.id} style={styles.correction}>
          <TextInput
            style={styles.input}
            multiline
            value={drafts[n.id] ?? n.transcript ?? ""}
            onChangeText={(t) => setDrafts({ ...drafts, [n.id]: t })}
            accessibilityLabel={translate(lang, "noteCorrectTitle")}
          />
          <ActionButton
            label={translate(lang, online ? "noteCorrectSave" : "noteCorrectNeedsNetwork")}
            variant={online ? "secondary" : "needsNetwork"}
            disabled={!online || !(drafts[n.id] ?? "").trim() || drafts[n.id] === n.transcript}
            onPress={() => void correct(n.id)}
          />
        </View>
      ))}
      {message ? <Banner tone={message.ok ? "info" : "bad"} text={message.text} /> : null}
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
  statement: { ...type.title3, color: colors.ink },
  clock: { ...type.title3, ...type.tabular, color: colors.ink, textAlign: "center" },
  helper: { ...type.caption, color: colors.ink2, textAlign: "center" },
  correction: { gap: space.s2 },
  input: {
    ...type.body,
    minHeight: 96,
    borderWidth: 1,
    borderColor: colors.lineControl,
    borderRadius: radius.card,
    padding: space.s3,
    color: colors.ink,
    textAlignVertical: "top",
  },
  bottomBar: { backgroundColor: colors.surface, borderTopWidth: 1, borderColor: colors.line, padding: space.s3 },
});
