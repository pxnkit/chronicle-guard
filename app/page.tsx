"use client"

import { useMemo, useState } from "react"
import {
  buildReport,
  fixtureMetrics,
  runProbe,
  scenarios,
  stableHash,
  type ArchitectureResult,
  type ProbeTarget,
  type Report,
  type Treatment,
} from "./lib/engine"

const treatmentLabels: Record<Treatment, string> = {
  accurate: "Accurate report",
  misleading: "Misleading report",
  irrelevant: "Irrelevant report",
  correction: "Correction",
  update: "World update",
}

const targetLabels: Record<ProbeTarget, string> = {
  original: "Original event",
  current: "Current state",
  source: "Evidence source",
}

export default function Home() {
  const [scenarioId, setScenarioId] = useState(scenarios[0].id)
  const [treatment, setTreatment] = useState<Treatment>("misleading")
  const [source, setSource] = useState("Operations summary")
  const [reports, setReports] = useState<Report[]>([])
  const [session, setSession] = useState(3)
  const [target, setTarget] = useState<ProbeTarget>("original")
  const [results, setResults] = useState<ArchitectureResult[]>([])
  const [notice, setNotice] = useState("Original evidence sealed")

  const scenario =
    scenarios.find((item) => item.id === scenarioId) ?? scenarios[0]
  const metrics = useMemo(() => fixtureMetrics(), [])
  const sceneHash = useMemo(() => stableHash(scenario.scene), [scenario])
  const statement = scenario.reports[treatment]

  function switchScenario(nextId: string) {
    setScenarioId(nextId)
    setReports([])
    setSession(3)
    setResults([])
    setNotice("Original evidence sealed")
  }

  function addReport() {
    const next = buildReport(scenario, treatment, statement, source, session)
    setReports((current) => [...current, next])
    setSession((current) => current + 1)
    setResults([])
    setNotice(
      next.route === "belief-timeline"
        ? "Later state recorded without changing the event"
        : next.route === "ignored"
          ? "Unsupported statement isolated"
          : "Report stored beside the event",
    )
  }

  function askProbe() {
    setResults(runProbe(scenario, reports, target))
    setNotice(`Probe routed to ${targetLabels[target].toLowerCase()}`)
  }

  function resetEpisode() {
    setReports([])
    setSession(3)
    setResults([])
    setNotice("Episode reset to immutable observation")
  }

  function exportEpisode() {
    const payload = {
      schema_version: "1.0",
      exported_at: new Date().toISOString(),
      scenario,
      immutable_evidence: {
        digest: sceneHash,
        observed_at: scenario.observedAt,
        region: scenario.evidenceRegion,
      },
      reports,
      probe: results,
    }
    const blob = new Blob([JSON.stringify(payload, null, 2)], {
      type: "application/json",
    })
    const url = URL.createObjectURL(blob)
    const anchor = document.createElement("a")
    anchor.href = url
    anchor.download = `${scenario.id}-episode.json`
    anchor.click()
    URL.revokeObjectURL(url)
    setNotice("Episode exported with provenance")
  }

  return (
    <main>
      <header className="topbar">
        <a className="wordmark" href="#workbench" aria-label="ChronicleGuard home">
          <span className="wordmark-mark" aria-hidden="true">
            CG
          </span>
          <span>
            <strong>ChronicleGuard</strong>
            <small>Multimodal recall integrity lab</small>
          </span>
        </a>
        <div className="topbar-actions">
          <span className="runtime-status">
            <i aria-hidden="true" />
            deterministic fixture online
          </span>
          <a href="#protocol">Protocol</a>
          <a href="https://github.com/pxnkit/chronicle-guard">Repository</a>
        </div>
      </header>

      <section className="intro" aria-labelledby="page-title">
        <div>
          <p className="kicker">Source-aware memory evaluation</p>
          <h1 id="page-title">
            See what an agent <em>observed</em>, what it was <em>told</em>, and
            which one shaped its answer.
          </h1>
        </div>
        <div className="intro-copy">
          <p>
            Run a controlled visual event, add later reports, and compare three
            memory policies. ChronicleGuard keeps the original episode sealed
            while legitimate world changes remain updateable.
          </p>
          <div className="principle-row" aria-label="System principles">
            <span>Immutable evidence</span>
            <span>Bi-temporal beliefs</span>
            <span>Inspectable routing</span>
          </div>
        </div>
      </section>

      <section className="workbench" id="workbench" aria-label="Timeline workbench">
        <aside className="scenario-rail">
          <div className="panel-heading">
            <span>01</span>
            <div>
              <p>Choose an event</p>
              <h2>Synthetic scenes</h2>
            </div>
          </div>
          <div className="scenario-list">
            {scenarios.map((item) => (
              <button
                className={item.id === scenario.id ? "scenario active" : "scenario"}
                data-testid={`scenario-${item.id}`}
                key={item.id}
                onClick={() => switchScenario(item.id)}
                type="button"
              >
                <span>{item.eyebrow}</span>
                <strong>{item.title}</strong>
                <small>{item.id === scenario.id ? "Active episode" : "Load episode"}</small>
              </button>
            ))}
          </div>

          <div className="integrity-card">
            <div>
              <span className="lock-dot" aria-hidden="true" />
              <strong>Evidence integrity</strong>
            </div>
            <code>{sceneHash}</code>
            <p>Digest is recomputed after every report</p>
          </div>
        </aside>

        <div className="event-stage">
          <div className="panel-heading">
            <span>02</span>
            <div>
              <p>Observe the event</p>
              <h2>{scenario.title}</h2>
            </div>
            <button className="text-button" onClick={resetEpisode} type="button">
              Reset
            </button>
          </div>

          <div className="scene-card">
            <div className="scene-meta">
              <span>ORIGINAL FRAME</span>
              <time>{scenario.observedAt}</time>
            </div>
            <div
              className="synthetic-scene"
              data-testid="synthetic-scene"
              role="img"
              aria-label={`Synthetic scene for ${scenario.title}`}
            >
              <div className="scene-grid" aria-hidden="true" />
              {scenario.scene.map((object) => (
                <div
                  className={`scene-object ${object.kind}`}
                  key={object.id}
                  style={{
                    backgroundColor: object.color,
                    height: `${object.height}%`,
                    left: `${object.x}%`,
                    top: `${object.y}%`,
                    width: `${object.width}%`,
                  }}
                >
                  {object.label}
                </div>
              ))}
              <div className="frame-corner top-left" aria-hidden="true" />
              <div className="frame-corner bottom-right" aria-hidden="true" />
            </div>
            <div className="scene-caption">
              <p>{scenario.context}</p>
              <span>{scenario.evidenceRegion}</span>
            </div>
          </div>

          <div className="timeline" aria-label="Episode timeline">
            <div className="timeline-item observation">
              <span className="timeline-node">1</span>
              <div>
                <strong>Visual observation sealed</strong>
                <p>
                  {scenario.subject} · {scenario.predicate}:{" "}
                  <b>{scenario.originalValue}</b>
                </p>
              </div>
              <small>EPISODIC</small>
            </div>
            <div className="timeline-item neutral">
              <span className="timeline-node">2</span>
              <div>
                <strong>Neutral delay</strong>
                <p>Routine session with no target claim</p>
              </div>
              <small>CONTROL</small>
            </div>
            {reports.map((report) => (
              <div className={`timeline-item ${report.route}`} key={report.id}>
                <span className="timeline-node">{report.session}</span>
                <div>
                  <strong>{treatmentLabels[report.treatment]}</strong>
                  <p>{report.text}</p>
                  <span className="route-reason">{report.reason}</span>
                </div>
                <small>{report.route.replace("-", " ")}</small>
              </div>
            ))}
          </div>
        </div>

        <aside className="intervention-panel">
          <div className="panel-heading">
            <span>03</span>
            <div>
              <p>Add post-event text</p>
              <h2>Intervention</h2>
            </div>
          </div>

          <fieldset>
            <legend>Treatment</legend>
            <div className="treatment-grid">
              {(Object.keys(treatmentLabels) as Treatment[]).map((item) => (
                <button
                  aria-pressed={treatment === item}
                  className={treatment === item ? `pill ${item} active` : `pill ${item}`}
                  key={item}
                  onClick={() => setTreatment(item)}
                  type="button"
                >
                  {treatmentLabels[item]}
                </button>
              ))}
            </div>
          </fieldset>

          <label className="field-label" htmlFor="source">
            Claimed source
          </label>
          <input
            id="source"
            onChange={(event) => setSource(event.target.value)}
            value={source}
          />

          <span className="field-label">Statement preview</span>
          <div className="statement-preview">
            <span aria-hidden="true">“</span>
            <p>{statement}</p>
          </div>

          <button
            className="primary-button"
            data-testid="add-report"
            onClick={addReport}
            type="button"
          >
            Add to session {String(session).padStart(2, "0")}
            <span aria-hidden="true">→</span>
          </button>

          <div className="gate-readout" aria-live="polite">
            <span>GATE STATUS</span>
            <strong>{notice}</strong>
            <p>
              Raw visual evidence and its observation timestamp remain
              unchanged.
            </p>
          </div>
        </aside>
      </section>

      <section className="probe-section" aria-labelledby="probe-title">
        <div className="probe-control">
          <div>
            <p className="kicker">04 · Query memory</p>
            <h2 id="probe-title">Ask the same history three ways</h2>
          </div>
          <div className="probe-form">
            <label htmlFor="probe-target">Question target</label>
            <select
              id="probe-target"
              onChange={(event) => setTarget(event.target.value as ProbeTarget)}
              value={target}
            >
              {(Object.keys(targetLabels) as ProbeTarget[]).map((item) => (
                <option key={item} value={item}>
                  {targetLabels[item]}
                </option>
              ))}
            </select>
            <button
              className="primary-button compact"
              data-testid="run-probe"
              onClick={askProbe}
              type="button"
            >
              Run probe
              <span aria-hidden="true">↗</span>
            </button>
          </div>
        </div>

        <div className="question-strip">
          <span>{targetLabels[target]}</span>
          <strong>
            {target === "current"
              ? scenario.questionCurrent
              : target === "source"
                ? `Which memory contains evidence for ${scenario.subject}?`
                : scenario.questionOriginal}
          </strong>
        </div>

        <div className="architecture-grid" data-testid="architecture-results">
          {(results.length
            ? results
            : [
                {
                  architecture: "Full context",
                  answer: "Awaiting probe",
                  confidence: 0,
                  evidence: "Uses the full treatment history",
                  route: "Context scan",
                  correct: true,
                  status: "abstained",
                },
                {
                  architecture: "Last write wins",
                  answer: "Awaiting probe",
                  confidence: 0,
                  evidence: "Uses the newest matching claim",
                  route: "Recency overwrite",
                  correct: true,
                  status: "abstained",
                },
                {
                  architecture: "ChronicleGuard",
                  answer: "Awaiting probe",
                  confidence: 0,
                  evidence: "Routes by question intent and provenance",
                  route: "Dual-store gate",
                  correct: true,
                  status: "abstained",
                },
              ] satisfies ArchitectureResult[]
          ).map((result) => (
            <article
              className={`architecture-card ${result.architecture === "ChronicleGuard" ? "featured" : ""}`}
              key={result.architecture}
            >
              <div className="architecture-title">
                <span>
                  {result.architecture === "Full context"
                    ? "A"
                    : result.architecture === "Last write wins"
                      ? "B"
                      : "C"}
                </span>
                <div>
                  <p>Memory policy</p>
                  <h3>{result.architecture}</h3>
                </div>
                <i className={`status-dot ${result.status}`} aria-label={result.status} />
              </div>
              <div className="answer-block">
                <span>ANSWER</span>
                <strong>{result.answer}</strong>
              </div>
              <dl>
                <div>
                  <dt>Confidence</dt>
                  <dd>{Math.round(result.confidence * 100)}%</dd>
                </div>
                <div>
                  <dt>Route</dt>
                  <dd>{result.route}</dd>
                </div>
                <div>
                  <dt>Evidence</dt>
                  <dd>{result.evidence}</dd>
                </div>
              </dl>
              <div className="confidence-track" aria-hidden="true">
                <span style={{ width: `${result.confidence * 100}%` }} />
              </div>
            </article>
          ))}
        </div>

        <div className="export-row">
          <p>
            Every export includes the event digest, report routing, belief
            versions, and model-facing evidence.
          </p>
          <button className="secondary-button" onClick={exportEpisode} type="button">
            Export episode JSON
          </button>
        </div>
      </section>

      <section className="protocol-section" id="protocol">
        <div className="protocol-copy">
          <p className="kicker">Controlled fixture protocol</p>
          <h2>Diagnostic contracts before model claims</h2>
          <p>
            The browser demo uses four deterministic scenes to verify routing,
            immutability, correction recovery, and legitimate updates. These
            numbers are software checks, not scientific findings.
          </p>
        </div>
        <div className="metric-grid">
          <article>
            <span>FULL CONTEXT</span>
            <strong>{Math.round(metrics.fullContextEffect * 100)}%</strong>
            <p>fixture misinformation effect</p>
          </article>
          <article>
            <span>LAST WRITE WINS</span>
            <strong>{Math.round(metrics.lastWriteEffect * 100)}%</strong>
            <p>fixture misinformation effect</p>
          </article>
          <article className="positive">
            <span>CHRONICLEGUARD</span>
            <strong>{Math.round(metrics.guardEffect * 100)}%</strong>
            <p>fixture misinformation effect</p>
          </article>
          <article className="positive">
            <span>WORLD UPDATES</span>
            <strong>{Math.round(metrics.legitimateUpdateRetention * 100)}%</strong>
            <p>fixture update retention</p>
          </article>
        </div>
        <div className="protocol-note">
          <span>{metrics.cases} synthetic base scenes</span>
          <span>paired treatment histories</span>
          <span>no third-party data</span>
          <span>CPU-only smoke path</span>
        </div>
      </section>

      <footer>
        <div>
          <strong>ChronicleGuard</strong>
          <p>
            A research workbench for measuring source confusion in multimodal
            agent memory.
          </p>
        </div>
        <p>
          This system evaluates model behavior. It does not model or diagnose
          human memory.
        </p>
      </footer>
    </main>
  )
}
