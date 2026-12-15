# RecoverIQ Agent App

The Android agent shell is a React Native Expo development build. It implements the onboarding shell,
OTP device registration, device PIN verification, language persistence, and the authenticated empty
state, and offline sync (TK-14): an encrypted local database, the outbox, push/pull and the sync screen (M12).
The full worklist and the action screens belong to later TK tickets.

## Architecture

- `App.tsx`: screen navigation and session restoration.
- `src/auth.ts`: documented HTTP adapter for OTP, device registration, refresh and logout.
- `src/pin.ts`: Android Keystore-backed secure storage and PBKDF2 PIN verification.
- `src/localization.ts`: English, Hindi and Marathi dictionaries.
- `src/db.ts`: the SQLCipher database (`expo-sqlite` with `useSQLCipher`); its random key lives in
  `expo-secure-store`. If `PRAGMA cipher_version` is empty the app refuses to store case data (R07-BR4).
- `src/sync.ts`: `enqueue` (local record and outbox row in one transaction), push in capture order in
  batches of 50 with backoff 5 s, 30 s, 2 min, then 5 min; pull by cursor; `410` → push then full resync;
  `DEVICE_REVOKED` deletes the database and its key. Sync runs on open, reconnect, a new row, every 60 s,
  "Sync now" and pull-to-refresh (R21-BR8). Background sync is not wired.

No OTP or PIN is sent to the backend. The backend owns OTP/device challenges and can revoke a device.
The web refresh policy (12 hours) is separate from the agent device policy (30 days).

## Prerequisites

- Node.js 22 or newer and npm
- Java/JDK 17
- Android SDK and `ANDROID_HOME`
- Android emulator or a USB-debuggable Android device

`npm run build:apk` runs on Windows, Linux and macOS (it picks `gradlew.bat` or `./gradlew`).
Set `ANDROID_HOME` and ensure `%ANDROID_HOME%\platform-tools` and `%ANDROID_HOME%\emulator` are on `PATH`.

## Install

```powershell
cd mobile
npm install
$env:EXPO_PUBLIC_API_URL="http://10.0.2.2:8000"
npm run android
```

For a physical phone, set `EXPO_PUBLIC_API_URL` to the API's reachable HTTPS URL. Android cleartext HTTP
is permitted only for local emulator testing.

## Local release APK

```powershell
cd mobile
$env:EXPO_PUBLIC_API_URL="https://<recoveriq-api-host>"
npm install
npm run build:apk
```

APK output:

`mobile/android/app/build/outputs/apk/release/app-release.apk`

Before sharing a release APK, configure the generated Android project's release signing in
`mobile/android/app/build.gradle` and provide the keystore and passwords through an untracked local
Gradle properties file or CI secrets. The build script does not add signing credentials or configure
release signing. Do not publish a debug-signed artifact and never commit keystores or passwords.

## GitHub Release

1. Build and install the release APK locally.
2. Compute a SHA-256 digest and verify the APK package:
   ```powershell
   Get-FileHash .\android\app\build\outputs\apk\release\app-release.apk -Algorithm SHA256
   adb install -r .\android\app\build\outputs\apk\release\app-release.apk
   ```
3. Create an appropriate version tag and GitHub Release only after team authorization.
4. Attach `app-release.apk` and the SHA-256 digest to the release. Do not attach signing keys or passwords.

## Backend OTP dependency

`POST /api/auth/device/otp` creates a 10-minute server-side OTP challenge and is account-presence safe.
It always returns the same generic `202 { "accepted": true }`; OTP requests for an eligible agent are
limited to three per 10 minutes. Set `SMS_OTP_WEBHOOK_URL` to an adapter that accepts
`{ "phone", "otp" }`. If the adapter is missing or delivery fails, the challenge is invalidated and
the generic response is retained. The demo inbox/provider and Android SMS delivery remain external
dependencies; the app does not claim delivery or fake successful registration.

`POST /api/auth/device/register` accepts `{ phone, otp, device_uid }` and returns the access token,
refresh token, 30-day expiry and device ID. A successful registration revokes the previous device.
`POST /api/auth/refresh` validates and rotates the refresh token and distinguishes `DEVICE_REVOKED`
from `SESSION_EXPIRED`. `POST /api/auth/logout` revokes the active agent or web session.

## Security behavior

- OTP values are hashed with a random salt and expire after 10 minutes.
- PINs are never sent to or stored by the backend.
- PIN verification uses PBKDF2-HMAC-SHA256 (600,000 iterations) in Android Keystore-backed secure storage.
- Existing salted SHA-256 PIN verifiers are upgraded after the next successful PIN verification.
- A second registered device revokes the previous device.
- Agent refresh sessions expire after 30 days.
- Agent access tokens expire after 15 minutes.
- Expo CLI's `tar` dependency is overridden to 8.1.6 for archive-extraction security fixes. It is
  build-time tooling; SDK 52 CLI compatibility still needs validation before release.
- Five consecutive incorrect PIN attempts trigger a 30-second local lockout.
- Revoked sessions return `401 DEVICE_REVOKED`; expired sessions return `401 SESSION_EXPIRED`.
- The app restores the PIN screen after restart, validates the PIN locally, then refreshes the device
  session through the backend. A network failure permits only local PIN unlock with an existing local
  session; backend-authoritative API calls still decide whether access is valid.
- Logout refreshes the device session before asking the backend to revoke it. If refresh fails due
  to a network/rotation ambiguity, it makes one logout attempt with the existing access token. Local
  session data is cleared only after server revocation is confirmed; otherwise the app reports failure.
- After offline PIN unlock, the shell offers an explicit server reconnect/refresh action. Until it
  succeeds, backend-authoritative operations remain unavailable.

## Known limitations

- A real SMS/webhook provider is not configured in this repository.
- No agent account creation flow exists yet (`OQ-20`, TK-13/TK-12 dependency).
- PIN derivation runs in JavaScript and should be profiled on supported Android devices before
  production; use a native KDF if its unlock latency is unacceptable.
- If the server rotates a refresh token but the response is lost or SecureStore cannot persist it,
  the old token may no longer work and the agent may need OTP re-registration. Graceful recovery
  would require a separate refresh-protocol decision.
- SQLCipher needs a development or release build (`expo prebuild`); Expo Go cannot open the database.
- Sign-out is refused while rows are unsent, because it deletes the database.
- `uptime_ms` is sent empty until a native uptime source lands with the clock check (TK-17).
