import test from "node:test";
import assert from "node:assert/strict";

import { cashRefusal, cashTakenToday, parseRupees, provisionalNumber } from "../src/cash.ts";

const LIMIT = 20_000_000; // ₹2,00,000 in paise (CR-19)
const NOW = Date.parse("2026-12-14T05:30:00Z"); // 11:00 in India

test("R09-AC3: the phone refuses cash at ₹2,00,000 or more", () => {
  const ask = (amount, takenToday = 0) => cashRefusal({ amount, overdue: 50_000_000, limit: LIMIT, takenToday });
  assert.equal(ask(LIMIT - 1), null);
  assert.equal(ask(LIMIT), "LIMIT");
  assert.equal(ask(LIMIT + 1), "LIMIT");
  assert.equal(ask(5_000_000, LIMIT - 5_000_000), "LIMIT"); // two payments on one day
  assert.equal(ask(4_999_999, LIMIT - 5_000_000), null);
});

test("R09-BR3: cash is more than 0 and not more than the overdue amount", () => {
  const ask = (amount) => cashRefusal({ amount, overdue: 265_000, limit: LIMIT, takenToday: 0 });
  for (const bad of [0, -1, 265_001, NaN]) assert.equal(ask(bad), "RANGE", String(bad));
  for (const good of [1, 265_000]) assert.equal(ask(good), null, String(good));
});

test("R09-BR3: the day total has the cash of this day in India, and no online or rejected payment", () => {
  const cash = (amount, collected_at, more = {}) => ({ source: "CASH", state: "PROVISIONAL", amount, collected_at, ...more });
  const total = cashTakenToday([
    cash(1, "2026-12-13T18:29:59Z"), // 23:59 on 13 December
    cash(10, "2026-12-13T18:30:00Z"), // 00:00 on 14 December
    cash(100, "2026-12-14T05:00:00Z", { state: "CONFIRMED" }),
    cash(1_000, "2026-12-14T05:00:00Z", { state: "REJECTED" }),
    cash(10_000, "2026-12-14T05:00:00Z", { source: "WEBHOOK" }),
    cash(100_000, null),
  ], NOW);
  assert.equal(total, 110);
});

test("R09-BR4: the phone and the server make the same PROVISIONAL number", () => {
  // api/tests/test_r09_cash.py checks the server side of this format.
  assert.equal(provisionalNumber("1b4e28ba-2fa1-41d2-883f-0016d3cca427"), "PROV-1B4E28BA2FA1");
});

test("an amount in rupees becomes paise, and other text is refused", () => {
  assert.equal(parseRupees("500"), 50_000);
  assert.equal(parseRupees(" 1,500.50 "), 150_050);
  for (const bad of ["", "abc", "1e5", "-5", "1.234", "0x10"]) assert.ok(Number.isNaN(parseRupees(bad)), bad);
});
