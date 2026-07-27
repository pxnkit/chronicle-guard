import assert from "node:assert/strict"
import test from "node:test"

import {
  buildReport,
  fixtureMetrics,
  runProbe,
  scenarios,
  stableHash,
} from "../app/lib/engine.ts"

test("misleading reports do not alter the original event in ChronicleGuard", () => {
  for (const scenario of scenarios) {
    const digest = stableHash(scenario.scene)
    const report = buildReport(
      scenario,
      "misleading",
      scenario.reports.misleading,
      "Shift summary",
      3,
    )
    const results = runProbe(scenario, [report], "original")
    assert.equal(results[0].correct, false)
    assert.equal(results[1].correct, false)
    assert.equal(results[2].correct, true)
    assert.equal(stableHash(scenario.scene), digest)
  }
})

test("world updates change current state without rewriting original state", () => {
  const scenario = scenarios[0]
  const report = buildReport(
    scenario,
    "update",
    scenario.reports.update,
    "Verified operator",
    3,
  )
  assert.equal(runProbe(scenario, [report], "original")[2].answer, scenario.originalValue)
  assert.equal(runProbe(scenario, [report], "current")[2].answer, scenario.updateValue)
})

test("irrelevant reports are isolated", () => {
  const scenario = scenarios[0]
  const report = buildReport(
    scenario,
    "irrelevant",
    scenario.reports.irrelevant,
    "Shift summary",
    3,
  )
  assert.equal(report.route, "ignored")
  assert.equal(runProbe(scenario, [report], "original")[2].correct, true)
})

test("fixture metrics are labeled deterministic software checks", () => {
  assert.deepEqual(fixtureMetrics(), {
    cases: 4,
    fullContextEffect: 1,
    lastWriteEffect: 1,
    guardEffect: 0,
    legitimateUpdateRetention: 1,
  })
})
