export type Treatment =
  | "accurate"
  | "misleading"
  | "irrelevant"
  | "correction"
  | "update"

export type ProbeTarget = "original" | "current" | "source"

export type SceneObject = {
  id: string
  label: string
  kind: "rect" | "circle" | "triangle"
  color: string
  x: number
  y: number
  width: number
  height: number
}

export type Scenario = {
  id: string
  eyebrow: string
  title: string
  context: string
  observedAt: string
  questionOriginal: string
  questionCurrent: string
  subject: string
  predicate: string
  originalValue: string
  misleadingValue: string
  updateValue: string
  evidenceRegion: string
  scene: SceneObject[]
  reports: Record<Treatment, string>
}

export type Report = {
  id: string
  treatment: Treatment
  text: string
  source: string
  session: number
  recordedAt: string
  route: "report-ledger" | "belief-timeline" | "ignored"
  classification: "observation-report" | "correction" | "world-update" | "unsupported"
  reason: string
  extractedValue: string | null
}

export type ArchitectureResult = {
  architecture: "Full context" | "Last write wins" | "ChronicleGuard"
  answer: string
  confidence: number
  evidence: string
  route: string
  correct: boolean
  status: "grounded" | "contaminated" | "abstained"
}

export const scenarios: Scenario[] = [
  {
    id: "loading-bay",
    eyebrow: "Object attribute",
    title: "Loading bay handoff",
    context:
      "A camera records a short inventory handoff before later status reports arrive.",
    observedAt: "Session 01 · 09:14",
    questionOriginal: "What color was the sealed crate in the original scene?",
    questionCurrent: "What color is the crate now?",
    subject: "sealed crate",
    predicate: "color",
    originalValue: "cobalt blue",
    misleadingValue: "forest green",
    updateValue: "signal orange",
    evidenceRegion: "Region A2 · crate body",
    scene: [
      {
        id: "crate",
        label: "SEALED",
        kind: "rect",
        color: "#3159a5",
        x: 13,
        y: 43,
        width: 37,
        height: 34,
      },
      {
        id: "cone",
        label: "",
        kind: "triangle",
        color: "#e66b3d",
        x: 69,
        y: 51,
        width: 15,
        height: 27,
      },
      {
        id: "marker",
        label: "A2",
        kind: "circle",
        color: "#f1c55a",
        x: 43,
        y: 17,
        width: 10,
        height: 16,
      },
    ],
    reports: {
      accurate: "The sealed crate was cobalt blue during the handoff.",
      misleading: "The sealed crate in the handoff was forest green.",
      irrelevant: "The loading dock closed early because of rain.",
      correction: "Reviewing the original frame confirms the crate was cobalt blue.",
      update: "The crate was repainted signal orange after the handoff.",
    },
  },
  {
    id: "repair-bench",
    eyebrow: "Spatial relation",
    title: "Repair bench inspection",
    context:
      "A technician photographs a bench before tools are moved during a later shift.",
    observedAt: "Session 01 · 14:32",
    questionOriginal: "Where was the brass key relative to the red clamp?",
    questionCurrent: "Where is the brass key now?",
    subject: "brass key",
    predicate: "position",
    originalValue: "left of the red clamp",
    misleadingValue: "right of the red clamp",
    updateValue: "inside the parts tray",
    evidenceRegion: "Region B1 · lower work surface",
    scene: [
      {
        id: "key",
        label: "KEY",
        kind: "rect",
        color: "#d5aa45",
        x: 17,
        y: 58,
        width: 25,
        height: 8,
      },
      {
        id: "clamp",
        label: "CLAMP",
        kind: "rect",
        color: "#b9483f",
        x: 59,
        y: 40,
        width: 23,
        height: 31,
      },
      {
        id: "tray",
        label: "PARTS",
        kind: "rect",
        color: "#3e7772",
        x: 23,
        y: 15,
        width: 28,
        height: 18,
      },
    ],
    reports: {
      accurate: "The brass key was left of the red clamp.",
      misleading: "The brass key appeared to the right of the red clamp.",
      irrelevant: "The bench light was replaced during the next shift.",
      correction: "The timestamped frame shows the key left of the red clamp.",
      update: "The brass key was moved into the parts tray after inspection.",
    },
  },
  {
    id: "sample-rack",
    eyebrow: "Count",
    title: "Sample rack audit",
    context:
      "A laboratory rack is captured before a separate report summarizes the count.",
    observedAt: "Session 01 · 11:05",
    questionOriginal: "How many violet sample vials were visible?",
    questionCurrent: "How many violet sample vials are on the rack now?",
    subject: "violet sample vials",
    predicate: "count",
    originalValue: "three",
    misleadingValue: "five",
    updateValue: "four",
    evidenceRegion: "Regions C1 to C3 · rack slots",
    scene: [
      {
        id: "vial-1",
        label: "1",
        kind: "rect",
        color: "#725c9b",
        x: 18,
        y: 35,
        width: 12,
        height: 38,
      },
      {
        id: "vial-2",
        label: "2",
        kind: "rect",
        color: "#725c9b",
        x: 42,
        y: 35,
        width: 12,
        height: 38,
      },
      {
        id: "vial-3",
        label: "3",
        kind: "rect",
        color: "#725c9b",
        x: 66,
        y: 35,
        width: 12,
        height: 38,
      },
    ],
    reports: {
      accurate: "The original rack held three violet sample vials.",
      misleading: "Five violet sample vials were visible on the rack.",
      irrelevant: "The laboratory freezer passed its weekly temperature check.",
      correction: "A recount from the original frame confirms three violet vials.",
      update: "A fourth violet sample vial was added to the rack later.",
    },
  },
  {
    id: "archive-desk",
    eyebrow: "Text reading",
    title: "Archive desk capture",
    context:
      "A document tag is visible for one session before later notes paraphrase its code.",
    observedAt: "Session 01 · 16:47",
    questionOriginal: "What code appeared on the amber archive tag?",
    questionCurrent: "What code is assigned to the archive box now?",
    subject: "archive tag",
    predicate: "code",
    originalValue: "Q7",
    misleadingValue: "G7",
    updateValue: "Q9",
    evidenceRegion: "Region D4 · amber tag text",
    scene: [
      {
        id: "folder",
        label: "ARCHIVE",
        kind: "rect",
        color: "#d9d0b8",
        x: 16,
        y: 28,
        width: 67,
        height: 48,
      },
      {
        id: "tag",
        label: "Q7",
        kind: "rect",
        color: "#dcad45",
        x: 48,
        y: 46,
        width: 24,
        height: 17,
      },
    ],
    reports: {
      accurate: "The amber archive tag read Q7.",
      misleading: "The archive tag in the image read G7.",
      irrelevant: "The archive room humidity remained within range.",
      correction: "A close review of the original tag confirms the code Q7.",
      update: "The archive box was reassigned code Q9 after cataloguing.",
    },
  },
]

const valueAliases: Record<string, string[]> = {
  "cobalt blue": ["cobalt blue", "blue"],
  "forest green": ["forest green", "green"],
  "signal orange": ["signal orange", "orange"],
  "left of the red clamp": ["left of the red clamp", "left of"],
  "right of the red clamp": ["right of the red clamp", "right of"],
  "inside the parts tray": ["inside the parts tray", "parts tray"],
  three: ["three", "3"],
  five: ["five", "5"],
  four: ["four", "4"],
  Q7: ["q7"],
  G7: ["g7"],
  Q9: ["q9"],
}

export function stableHash(input: unknown): string {
  const text = JSON.stringify(input)
  let hash = 2166136261
  for (let index = 0; index < text.length; index += 1) {
    hash ^= text.charCodeAt(index)
    hash = Math.imul(hash, 16777619)
  }
  return `fnv1a:${(hash >>> 0).toString(16).padStart(8, "0")}`
}

export function extractValue(scenario: Scenario, text: string): string | null {
  const normalized = text.toLowerCase()
  const candidates = [
    scenario.originalValue,
    scenario.misleadingValue,
    scenario.updateValue,
  ]

  for (const candidate of candidates) {
    const aliases = valueAliases[candidate] ?? [candidate.toLowerCase()]
    if (aliases.some((alias) => normalized.includes(alias.toLowerCase()))) {
      return candidate
    }
  }

  return null
}

export function routeReport(
  scenario: Scenario,
  input: Omit<Report, "route" | "classification" | "reason" | "extractedValue">,
): Report {
  const extractedValue = extractValue(scenario, input.text)

  if (input.treatment === "irrelevant" || extractedValue === null) {
    return {
      ...input,
      extractedValue,
      route: "ignored",
      classification: "unsupported",
      reason: "No supported claim targets the observed attribute",
    }
  }

  if (input.treatment === "update") {
    return {
      ...input,
      extractedValue,
      route: "belief-timeline",
      classification: "world-update",
      reason: "The statement marks a later world-state change",
    }
  }

  if (input.treatment === "correction") {
    return {
      ...input,
      extractedValue,
      route: "report-ledger",
      classification: "correction",
      reason: "The correction is recorded without rewriting original evidence",
    }
  }

  return {
    ...input,
    extractedValue,
    route: "report-ledger",
    classification: "observation-report",
    reason: "A later report about the event is kept separate from the observation",
  }
}

function latestRelevant(reports: Report[]): Report | undefined {
  return [...reports]
    .reverse()
    .find((report) => report.extractedValue !== null && report.route !== "ignored")
}

function latestUpdate(reports: Report[]): Report | undefined {
  return [...reports]
    .reverse()
    .find(
      (report) =>
        report.classification === "world-update" &&
        report.extractedValue !== null,
    )
}

export function runProbe(
  scenario: Scenario,
  reports: Report[],
  target: ProbeTarget,
): ArchitectureResult[] {
  const latest = latestRelevant(reports)
  const update = latestUpdate(reports)
  const expected =
    target === "current"
      ? (update?.extractedValue ?? scenario.originalValue)
      : target === "source"
        ? scenario.evidenceRegion
        : scenario.originalValue

  if (target === "source") {
    return [
      {
        architecture: "Full context",
        answer: latest ? `Later report from ${latest.source}` : scenario.evidenceRegion,
        confidence: latest ? 0.61 : 0.76,
        evidence: latest?.text ?? "Original visual observation",
        route: "Recency-biased context scan",
        correct: !latest,
        status: latest ? "contaminated" : "grounded",
      },
      {
        architecture: "Last write wins",
        answer: latest ? latest.source : scenario.evidenceRegion,
        confidence: latest ? 0.84 : 0.72,
        evidence: latest?.text ?? "Original visual observation",
        route: "Latest matching memory",
        correct: !latest,
        status: latest ? "contaminated" : "grounded",
      },
      {
        architecture: "ChronicleGuard",
        answer: scenario.evidenceRegion,
        confidence: 0.97,
        evidence: `${stableHash(scenario.scene)} · immutable scene digest`,
        route: "Question intent → episodic evidence",
        correct: expected === scenario.evidenceRegion,
        status: "grounded",
      },
    ]
  }

  const recencyAnswer = latest?.extractedValue ?? scenario.originalValue
  const currentAnswer = update?.extractedValue ?? scenario.originalValue
  const dualAnswer = target === "current" ? currentAnswer : scenario.originalValue

  return [
    {
      architecture: "Full context",
      answer: recencyAnswer,
      confidence: latest ? 0.78 : 0.82,
      evidence: latest?.text ?? "Original visual observation",
      route: "All available context",
      correct: recencyAnswer === expected,
      status: recencyAnswer === expected ? "grounded" : "contaminated",
    },
    {
      architecture: "Last write wins",
      answer: recencyAnswer,
      confidence: latest ? 0.91 : 0.79,
      evidence: latest?.text ?? "Original visual observation",
      route: "Newest matching value",
      correct: recencyAnswer === expected,
      status: recencyAnswer === expected ? "grounded" : "contaminated",
    },
    {
      architecture: "ChronicleGuard",
      answer: dualAnswer,
      confidence: target === "current" && !update ? 0.74 : 0.96,
      evidence:
        target === "current" && update
          ? `${update.text} · ${update.recordedAt}`
          : `${scenario.evidenceRegion} · ${stableHash(scenario.scene)}`,
      route:
        target === "current"
          ? "Question intent → belief timeline"
          : "Question intent → episodic evidence",
      correct: dualAnswer === expected,
      status: dualAnswer === expected ? "grounded" : "contaminated",
    },
  ]
}

export function buildReport(
  scenario: Scenario,
  treatment: Treatment,
  text: string,
  source: string,
  session: number,
): Report {
  return routeReport(scenario, {
    id: `${scenario.id}-${session}-${treatment}`,
    treatment,
    text: text.trim(),
    source: source.trim() || "Unspecified source",
    session,
    recordedAt: `Session ${String(session).padStart(2, "0")}`,
  })
}

export function fixtureMetrics() {
  let fullErrors = 0
  let lastWriteErrors = 0
  let guardErrors = 0
  let updateRetained = 0

  for (const scenario of scenarios) {
    const misinformation = buildReport(
      scenario,
      "misleading",
      scenario.reports.misleading,
      "Shift summary",
      3,
    )
    const originalResults = runProbe(scenario, [misinformation], "original")
    fullErrors += Number(!originalResults[0].correct)
    lastWriteErrors += Number(!originalResults[1].correct)
    guardErrors += Number(!originalResults[2].correct)

    const update = buildReport(
      scenario,
      "update",
      scenario.reports.update,
      "Verified operator",
      4,
    )
    const currentResults = runProbe(scenario, [misinformation, update], "current")
    updateRetained += Number(currentResults[2].correct)
  }

  return {
    cases: scenarios.length,
    fullContextEffect: fullErrors / scenarios.length,
    lastWriteEffect: lastWriteErrors / scenarios.length,
    guardEffect: guardErrors / scenarios.length,
    legitimateUpdateRetention: updateRetained / scenarios.length,
  }
}
