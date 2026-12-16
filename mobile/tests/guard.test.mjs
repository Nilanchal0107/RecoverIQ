import test from "node:test";
import assert from "node:assert/strict";

import {
  collectPhoneWarnings,
  countConsecutiveMissedMeetings,
  evaluateVisitGates,
  graceDaysRemainingWithin30d,
  istHhmm,
} from "../src/visit.ts";

test("R06-AC6 & R15-AC2: phone contact-window gate evaluates gps_time in IST even when phone clock is rolled back", () => {
  // Phone clock thinks it is 16:30 IST, but real GPS fix says 19:30 IST (outside 08:00-19:00 window).
  const gpsOutsideMs = Date.parse("2026-12-16T14:00:00Z"); // 19:30 IST
  assert.equal(istHhmm(gpsOutsideMs), "19:30");
  const blocked = evaluateVisitGates({
    checkAtMs: gpsOutsideMs,
    contactWindow: { start: "08:00", end: "19:00" },
    visitableFromIso: "2026-12-10T05:30:00Z",
    awaitingPostDate: false,
    conductDisputeOpen: false,
    isMfiPortfolio: false,
    missedMfiStreak: 0,
    isTerminal: false,
    readOnly: false,
  });
  assert.equal(blocked.allowed, false);
  assert.deepEqual(blocked.blocks, ["OUTSIDE_WINDOW"]);
  assert.deepEqual(blocked.ruleIds, ["CR-01"]);

  // Edge 07:59 refused, 08:00 allowed, 18:59 allowed, 19:00 refused
  for (const [iso, ok] of [
    ["2026-12-16T02:29:00Z", false],
    ["2026-12-16T02:30:00Z", true],
    ["2026-12-16T13:29:00Z", true],
    ["2026-12-16T13:30:00Z", false],
  ]) {
    const res = evaluateVisitGates({
      checkAtMs: Date.parse(iso),
      contactWindow: { start: "08:00", end: "19:00" },
      visitableFromIso: null,
      awaitingPostDate: false,
      conductDisputeOpen: false,
      isMfiPortfolio: false,
      missedMfiStreak: 0,
      isTerminal: false,
      readOnly: false,
    });
    assert.equal(res.allowed, ok, iso);
  }
});

test("R04-AC5: phone refuses check-in before visitable_from and while awaiting postal notice date", () => {
  const before = evaluateVisitGates({
    checkAtMs: Date.parse("2026-12-16T06:00:00Z"), // 11:30 IST
    contactWindow: { start: "08:00", end: "19:00" },
    visitableFromIso: "2026-12-17T06:00:00Z",
    awaitingPostDate: false,
    conductDisputeOpen: false,
    isMfiPortfolio: false,
    missedMfiStreak: 0,
    isTerminal: false,
    readOnly: false,
  });
  assert.equal(before.allowed, false);
  assert.deepEqual(before.blocks, ["BEFORE_VISITABLE"]);
  assert.ok(before.ruleIds.includes("CR-03"));

  const post = evaluateVisitGates({
    checkAtMs: Date.parse("2026-12-16T06:00:00Z"),
    contactWindow: { start: "08:00", end: "19:00" },
    visitableFromIso: null,
    awaitingPostDate: true,
    conductDisputeOpen: false,
    isMfiPortfolio: false,
    missedMfiStreak: 0,
    isTerminal: false,
    readOnly: false,
  });
  assert.equal(post.allowed, false);
  assert.deepEqual(post.blocks, ["AWAITING_POST"]);
  assert.ok(post.ruleIds.includes("CR-03"));
});

test("R15-AC7 & CR-14: MFI home-visit gate unlocks only after 2 consecutive recent missed meetings", () => {
  assert.equal(countConsecutiveMissedMeetings([]), 0);
  assert.equal(
    countConsecutiveMissedMeetings([{ meeting_date: "2026-12-09", attended: false }]),
    1,
  );
  // SC-11: 2 consecutive missed meetings -> allowed
  const sc11Streak = countConsecutiveMissedMeetings([
    { meeting_date: "2026-12-02", attended: false },
    { meeting_date: "2026-12-09", attended: false },
  ]);
  assert.equal(sc11Streak, 2);

  // Attending the latest meeting resets consecutive misses to 0
  assert.equal(
    countConsecutiveMissedMeetings([
      { meeting_date: "2026-12-01", attended: false },
      { meeting_date: "2026-12-05", attended: false },
      { meeting_date: "2026-12-12", attended: true },
    ]),
    0,
  );

  const blocked = evaluateVisitGates({
    checkAtMs: Date.parse("2026-12-16T06:00:00Z"),
    contactWindow: { start: "09:00", end: "18:00" },
    visitableFromIso: "2026-12-10T06:00:00Z",
    awaitingPostDate: false,
    conductDisputeOpen: false,
    isMfiPortfolio: true,
    missedMfiStreak: 1,
    isTerminal: false,
    readOnly: false,
  });
  assert.equal(blocked.allowed, false);
  assert.deepEqual(blocked.blocks, ["MFI_MEETING_GATE"]);
  assert.ok(blocked.ruleIds.includes("R15-BR6"));
  assert.ok(blocked.ruleIds.includes("CR-14"));

  const allowed = evaluateVisitGates({
    checkAtMs: Date.parse("2026-12-16T06:00:00Z"),
    contactWindow: { start: "09:00", end: "18:00" },
    visitableFromIso: "2026-12-10T06:00:00Z",
    awaitingPostDate: false,
    conductDisputeOpen: false,
    isMfiPortfolio: true,
    missedMfiStreak: sc11Streak,
    isTerminal: false,
    readOnly: false,
  });
  assert.equal(allowed.allowed, true);
});

test("R15-BR7 & CR-18: grace countdown, Tamil Nadu warning, and GPS warnings are collected without blocking", () => {
  const days = graceDaysRemainingWithin30d(
    { engaged_before_effective_date: true, iibf_cert_no: null, iibf_valid_until: null },
    Date.parse("2027-12-15T06:00:00Z"),
  );
  assert.equal(days, 17);

  // Certified agent gets no grace warning
  assert.equal(
    graceDaysRemainingWithin30d(
      { engaged_before_effective_date: true, iibf_cert_no: "IIBF-1", iibf_valid_until: "2028-12-31" },
      Date.parse("2027-12-15T06:00:00Z"),
    ),
    null,
  );

  const warnings = collectPhoneWarnings({
    borrowerState: "Tamil Nadu",
    graceDaysLeft: days,
    flags: ["FAR", "CLOCK_MISMATCH"],
    accuracyBand: "POOR",
  });
  assert.deepEqual(
    warnings.map((w) => w.ruleId),
    ["CR-18", "CR-04", "R06-BR5", "R06-BR6", "R06-BR4"],
  );
});
