import * as Crypto from "expo-crypto";
import * as SecureStore from "expo-secure-store";
import { pbkdf2Async } from "@noble/hashes/pbkdf2";
import { sha256 } from "@noble/hashes/sha256";
import { wipeDb } from "./db";

export const PIN_KEY = "recoveriq.pin";
export const PIN_SALT_KEY = "recoveriq.pin-salt";
export const DEVICE_KEY = "recoveriq.device";
export const SESSION_KEY = "recoveriq.session";
export const PHONE_KEY = "recoveriq.phone";
export const LANGUAGE_KEY = "recoveriq.language";
const PIN_FAILURES_KEY = "recoveriq.pin-failures";
const PIN_LOCK_UNTIL_KEY = "recoveriq.pin-lock-until";
const PIN_FAILURE_LIMIT = 5;
const PIN_LOCK_DURATION_MS = 30_000;
const PIN_KDF_ITERATIONS = 600_000;
const PIN_KDF_PREFIX = "pbkdf2-sha256";

function toHex(bytes: Uint8Array) {
  return Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
}

async function derivePinVerifier(pin: string, salt: string) {
  const derived = await pbkdf2Async(sha256, pin, salt, {
    c: PIN_KDF_ITERATIONS,
    dkLen: 32,
  });
  return toHex(derived);
}

function parsePbkdf2Verifier(value: string) {
  const parts = value.split("$");
  if (
    parts.length !== 4 ||
    parts[0] !== PIN_KDF_PREFIX ||
    parts[1] !== String(PIN_KDF_ITERATIONS) ||
    !/^[0-9a-f]{32}$/.test(parts[2]) ||
    !/^[0-9a-f]{64}$/.test(parts[3])
  ) {
    return null;
  }
  return { salt: parts[2], hash: parts[3] };
}

async function storePinVerifier(pin: string) {
  const bytes = await Crypto.getRandomBytesAsync(16);
  const salt = toHex(bytes);
  const verifier = await derivePinVerifier(pin, salt);
  await SecureStore.setItemAsync(PIN_KEY, `${PIN_KDF_PREFIX}$${PIN_KDF_ITERATIONS}$${salt}$${verifier}`);
  await SecureStore.deleteItemAsync(PIN_SALT_KEY);
}

export async function createPin(pin: string) {
  await storePinVerifier(pin);
  await SecureStore.deleteItemAsync(PIN_FAILURES_KEY);
  await SecureStore.deleteItemAsync(PIN_LOCK_UNTIL_KEY);
}

export async function verifyPin(pin: string) {
  const lockUntil = Number(await SecureStore.getItemAsync(PIN_LOCK_UNTIL_KEY) || "0");
  if (lockUntil > Date.now()) throw new Error("PIN_LOCKED");
  if (lockUntil > 0) {
    await SecureStore.deleteItemAsync(PIN_LOCK_UNTIL_KEY);
    await SecureStore.deleteItemAsync(PIN_FAILURES_KEY);
  }
  const stored = await SecureStore.getItemAsync(PIN_KEY);
  if (!stored) return false;
  let valid = false;
  const pbkdf2Verifier = parsePbkdf2Verifier(stored);
  if (pbkdf2Verifier) {
    valid = (await derivePinVerifier(pin, pbkdf2Verifier.salt)) === pbkdf2Verifier.hash;
  } else {
    const salt = await SecureStore.getItemAsync(PIN_SALT_KEY);
    if (!salt) return false;
    const legacyHash = await Crypto.digestStringAsync(Crypto.CryptoDigestAlgorithm.SHA256, `${salt}:${pin}`);
    valid = legacyHash === stored;
    if (valid) await storePinVerifier(pin);
  }
  if (valid) {
    await SecureStore.deleteItemAsync(PIN_LOCK_UNTIL_KEY);
    await SecureStore.deleteItemAsync(PIN_FAILURES_KEY);
    return true;
  }
  const failures = Number(await SecureStore.getItemAsync(PIN_FAILURES_KEY) || "0") + 1;
  await SecureStore.setItemAsync(PIN_FAILURES_KEY, String(failures));
  if (failures >= PIN_FAILURE_LIMIT) {
    await SecureStore.setItemAsync(PIN_LOCK_UNTIL_KEY, String(Date.now() + PIN_LOCK_DURATION_MS));
    await SecureStore.deleteItemAsync(PIN_FAILURES_KEY);
  }
  return false;
}

export async function hasPinVerifier() {
  const verifier = await SecureStore.getItemAsync(PIN_KEY);
  if (!verifier) return false;
  if (parsePbkdf2Verifier(verifier)) return true;
  return Boolean(await SecureStore.getItemAsync(PIN_SALT_KEY));
}

export async function clearSessionData() {
  await SecureStore.deleteItemAsync(SESSION_KEY);
  await SecureStore.deleteItemAsync(PHONE_KEY);
}

export async function clearPinVerifier() {
  await SecureStore.deleteItemAsync(PIN_KEY);
  await SecureStore.deleteItemAsync(PIN_SALT_KEY);
  await SecureStore.deleteItemAsync(PIN_FAILURES_KEY);
  await SecureStore.deleteItemAsync(PIN_LOCK_UNTIL_KEY);
}

export async function clearPinData() {
  await wipeDb();  // revoked, signed out or re-registering: no case data stays on the phone (R07-BR4)
  await clearPinVerifier();
  await SecureStore.deleteItemAsync(DEVICE_KEY);
  await SecureStore.deleteItemAsync(SESSION_KEY);
  await SecureStore.deleteItemAsync(PHONE_KEY);
}
