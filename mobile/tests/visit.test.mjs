import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  CHECKIN_COOLDOWN_MS,
  FRESH_FIX_TIMEOUT_MS,
  LAST_KNOWN_MAX_AGE_MS,
  accuracyBandOf,
  captureVisitFix,
  haversineDistanceMeters,
  previewVisitFlags,
  recentCheckInWithinCooldown,
} from "../src/visit.ts";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const APP_JSON_PATH = path.resolve(__dirname, "../app.json");

test("CR-20 & R06-AC1: Android manifest allows foreground location only and blocks background/contacts/call-logs", () => {
  const cfg = JSON.parse(fs.readFileSync(APP_JSON_PATH, "utf8"));
  const android = cfg.expo.android;
  assert.deepEqual(
    android.permissions.sort(),
    ["android.permission.ACCESS_COARSE_LOCATION", "android.permission.ACCESS_FINE_LOCATION"],
  );
  assert.ok(!android.permissions.includes("android.permission.ACCESS_BACKGROUND_LOCATION"));
  assert.ok(android.blockedPermissions.includes("android.permission.ACCESS_BACKGROUND_LOCATION"));
  assert.ok(android.blockedPermissions.includes("android.permission.READ_CONTACTS"));
  assert.ok(android.blockedPermissions.includes("android.permission.READ_CALL_LOG"));

  const locPlugin = cfg.expo.plugins.find((p) => Array.isArray(p) && p[0] === "expo-location");
  assert.ok(locPlugin, "expo-location plugin must be configured");
  assert.equal(locPlugin[1].isAndroidBackgroundLocationEnabled, false);
  assert.equal(locPlugin[1].isAndroidForegroundServiceEnabled, false);
});

test("R06-BR1/BR2/BR3: fresh fix captures fields and falls back to LAST_KNOWN or NONE on timeout/denial without blocking", async () => {
  assert.equal(FRESH_FIX_TIMEOUT_MS, 20_000);
  assert.equal(LAST_KNOWN_MAX_AGE_MS, 600_000);
  assert.equal(CHECKIN_COOLDOWN_MS, 900_000);

  const t0 = Date.parse("2026-12-16T05:30:00.000Z");
  const fresh = await captureVisitFix({
    requestForegroundPermissionsAsync: async () => ({ status: "granted" }),
    getCurrentPositionAsync: async () => ({
      coords: { latitude: 18.5204, longitude: 73.8567, accuracy: 18.4 },
      timestamp: t0 - 1000,
      mocked: false,
    }),
    getLastKnownPositionAsync: async () => null,
    getUptimeMs: async () => 123456.7,
    nowMs: () => t0,
  });
  assert.equal(fresh.fixSource, "FRESH");
  assert.equal(fresh.accuracyBand, "GOOD");
  assert.equal(fresh.uptimeMs, 123457);
  assert.equal(fresh.mocked, false);

  // Fresh times out after configured timeout -> falls back to <= 10 min LAST_KNOWN fix.
  const lastKnown = await captureVisitFix({
    freshTimeoutMs: 15,
    requestForegroundPermissionsAsync: async () => ({ status: "granted" }),
    getCurrentPositionAsync: () => new Promise(() => {}),
    getLastKnownPositionAsync: async (maxAge) => {
      assert.equal(maxAge, LAST_KNOWN_MAX_AGE_MS);
      return {
        coords: { latitude: 18.5204, longitude: 73.8567, accuracy: 120 },
        timestamp: t0 - 180_000,
        mocked: true,
      };
    },
    getUptimeMs: async () => 55000,
    nowMs: () => t0,
  });
  assert.equal(lastKnown.fixSource, "LAST_KNOWN");
  assert.equal(lastKnown.accuracyBand, "WEAK");
  assert.equal(lastKnown.mocked, true);

  // Denied permission or no last-known fix -> saves NONE without blocking.
  const denied = await captureVisitFix({
    requestForegroundPermissionsAsync: async () => ({ status: "denied" }),
    getCurrentPositionAsync: async () => {
      throw new Error("should not call");
    },
    getLastKnownPositionAsync: async () => null,
    getUptimeMs: async () => 1000,
    nowMs: () => t0,
  });
  assert.deepEqual(
    { fixSource: denied.fixSource, accuracyBand: denied.accuracyBand, lat: denied.lat, lng: denied.lng, gpsTimeIso: denied.gpsTimeIso },
    { fixSource: "NONE", accuracyBand: "NONE", lat: null, lng: null, gpsTimeIso: null },
  );
});

test("R06-BR2/BR4/BR5/BR6: accuracy bands, distance subtraction, mock, clock mismatch, and 15-min cooldown", () => {
  assert.equal(accuracyBandOf("FRESH", 50), "GOOD");
  assert.equal(accuracyBandOf("FRESH", 51), "WEAK");
  assert.equal(accuracyBandOf("FRESH", 200), "WEAK");
  assert.equal(accuracyBandOf("FRESH", 201), "POOR");
  assert.equal(accuracyBandOf("NONE", null), "NONE");

  const dist = haversineDistanceMeters(18.5204, 73.8567, 18.5204, 74.15);
  assert.ok(dist > 30_000 && dist < 32_000);

  // Fuzzy accuracy keeps 6 km visit unflagged; sharp accuracy at 31 km flags FAR.
  assert.deepEqual(
    previewVisitFlags({
      fixSource: "FRESH",
      accuracyM: 1500,
      gpsTimeIso: "2026-12-16T05:30:00Z",
      deviceTimeIso: "2026-12-16T05:34:59Z",
      mocked: false,
      distanceM: 6000,
      farVisitKm: 5,
    }),
    [],
  );
  assert.deepEqual(
    previewVisitFlags({
      fixSource: "FRESH",
      accuracyM: 20,
      gpsTimeIso: "2026-12-16T05:30:00Z",
      deviceTimeIso: "2026-12-16T05:35:01Z",
      mocked: true,
      distanceM: dist,
      farVisitKm: 5,
    }).sort(),
    ["CLOCK_MISMATCH", "FAR", "MOCK_LOCATION"],
  );

  const now = Date.parse("2026-12-16T06:00:00Z");
  assert.equal(
    recentCheckInWithinCooldown([{ is_mine: true, gps_time: "2026-12-16T05:50:00Z" }], now),
    "2026-12-16T05:50:00Z",
  );
  assert.equal(
    recentCheckInWithinCooldown([{ is_mine: true, gps_time: "2026-12-16T05:44:59Z" }], now),
    null,
  );
  assert.equal(
    recentCheckInWithinCooldown([{ is_mine: false, gps_time: "2026-12-16T05:55:00Z" }], now),
    null,
  );
});
