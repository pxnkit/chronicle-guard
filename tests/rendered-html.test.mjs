import assert from "node:assert/strict"
import { access, readFile } from "node:fs/promises"
import test from "node:test"

async function render() {
  const workerUrl = new URL("../dist/server/index.js", import.meta.url)
  workerUrl.searchParams.set("test", `${process.pid}-${Date.now()}`)
  const { default: worker } = await import(workerUrl.href)

  return worker.fetch(
    new Request("http://localhost/", {
      headers: { accept: "text/html" },
    }),
    {
      ASSETS: {
        fetch: async () => new Response("Not found", { status: 404 }),
      },
    },
    {
      waitUntil() {},
      passThroughOnException() {},
    },
  )
}

test("server-renders the finished ChronicleGuard workbench", async () => {
  const response = await render()
  assert.equal(response.status, 200)
  assert.match(response.headers.get("content-type") ?? "", /^text\/html\b/i)

  const html = await response.text()
  assert.match(html, /<title>ChronicleGuard \| Multimodal Recall Integrity Lab<\/title>/i)
  assert.match(html, /ChronicleGuard/)
  assert.match(html, /Synthetic scenes/)
  assert.match(html, /Original evidence sealed/)
  assert.match(html, /data-testid="add-report"/)
  assert.match(html, /data-testid="run-probe"/)
  assert.doesNotMatch(html, /codex-preview/)
  assert.doesNotMatch(html, /Your site is taking shape/)
  assert.doesNotMatch(html, /react-loading-skeleton/)
})

test("removes all disposable starter assets and metadata", async () => {
  const [page, layout, packageJson] = await Promise.all([
    readFile(new URL("../app/page.tsx", import.meta.url), "utf8"),
    readFile(new URL("../app/layout.tsx", import.meta.url), "utf8"),
    readFile(new URL("../package.json", import.meta.url), "utf8"),
  ])

  assert.match(page, /fixtureMetrics/)
  assert.match(page, /data-testid="architecture-results"/)
  assert.match(layout, /title: "ChronicleGuard/)
  assert.doesNotMatch(layout, /codex-preview|_sites-preview|Starter Project/)
  assert.doesNotMatch(packageJson, /react-loading-skeleton/)
  await assert.rejects(access(new URL("../app/_sites-preview", import.meta.url)))
  await assert.rejects(access(new URL("../public/favicon.svg", import.meta.url)))
})
