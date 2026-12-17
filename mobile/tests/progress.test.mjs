import test from "node:test";
import assert from "node:assert/strict";

import { formatProgressRank, formatPromiseRate } from "../src/progressModel.ts";

test("R13-AC5: ranked agent sees 'k of n' rank text", () => {
  const rank = formatProgressRank(
    { ranked: true, rank: 4, total_ranked: 9, rank_label: "4 of 9" },
    "not ranked (fewer than 5 cases)",
  );
  assert.equal(rank, "4 of 9");
});

test("R13-AC6: agent with fewer than 5 counted cases shows unranked text", () => {
  const rank = formatProgressRank(
    { ranked: false, rank: null, total_ranked: 9, rank_label: "not ranked (fewer than 5 cases)" },
    "not ranked (fewer than 5 cases)",
  );
  assert.equal(rank, "not ranked (fewer than 5 cases)");
});

test("R13-BR6: promise kept rate formats cleanly for empty and non-empty denominators", () => {
  assert.equal(formatPromiseRate(0, 0), "—");
  assert.equal(formatPromiseRate(3, 4), "75% (3/4)");
});
