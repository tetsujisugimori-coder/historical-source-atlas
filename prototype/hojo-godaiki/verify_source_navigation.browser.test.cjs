"use strict";
const assert = require("node:assert/strict");
const http = require("node:http");
const { test } = require("node:test");
const { chromium } = require("playwright");
const { checkRecord } = require("./verify_source_navigation.cjs");

test("popup is attributable only to the current click (localhost fixture)", async t => {
  const server = http.createServer((req, res) => {
    res.writeHead(200, { "Content-Type": "text/html; charset=utf-8" });
    res.end('<span id="target"></span><h3>Source target</h3><span id="other"></span><h3>Other</h3>');
  });
  await new Promise(resolve => server.listen(0, "127.0.0.1", resolve));
  t.after(() => server.close());
  const origin = "http://127.0.0.1:" + server.address().port;
  const target = origin + "/volume#target";
  const browser = await chromium.launch();
  t.after(() => browser.close());
  const traces = [];
  const run = (id, scripts = "", timeout = 2000, beforeSetup = async () => {}) => checkRecord(browser,
    { id, chapter: "Source target", source_url: target },
    {
      sourceOrigin: origin, popupTimeoutMs: timeout, log: trace => traces.push(trace),
      setup: async viewer => { await beforeSetup(viewer); await viewer.setContent(`<article id="${id}"><a href="${target}" target="_blank" rel="noopener noreferrer">Wikisource原節を読む</a></article><script>${scripts}</script>`); }
    });

  await t.test("normal records correlated document and real click", async () => {
    await run("HG-0013");
    const trace = traces.at(-1);
    assert.equal(trace.outcome, "PASS");
    assert.equal(trace.documentRequests.length, 1);
    assert.equal(trace.documentRequests[0].status, 200);
    assert.equal(trace.events.filter(e => e.phase === "popup-created").length, 1);
    const stage = p => trace.events.find(e => e.phase === p);
    for (const p of ["click-started", "click-finished", "document-request", "document-response",
      "document-requestfinished", "expected-section-observed", "page-closed", "operation-context-closed"]) {
      assert.ok(stage(p), p);
    }
    assert.ok(stage("click-started").elapsedMs <= stage("document-request").elapsedMs);
    assert.ok(stage("document-request").elapsedMs <= stage("document-response").elapsedMs);
  });

  const after = (ms, href) => `document.querySelector('a').onclick = e => {
      e.preventDefault(); setTimeout(() => window.open(${JSON.stringify(href)}, '_blank'), ${ms});
    };`;
  await t.test("delayed popup beyond deadline fails despite successful click", async () => {
    await assert.rejects(run("HG-0014", after(900, target), 500), /Timeout/i);
    const trace = traces.at(-1);
    assert.equal(trace.outcome, "FAIL");
    assert.equal(trace.documentRequests.length, 0);
    assert.ok(trace.events.some(e => e.phase === "click-finished" && e.outcome === "SUCCESS"));
    assert.ok(trace.events.some(e => e.phase === "popup-not-observed"));
  });

  await t.test("expired prior opener cannot satisfy next operation even for same destination", async () => {
    const prior = await browser.newContext();
    try {
      const oldViewer = await prior.newPage();
      await oldViewer.setContent(`<a href="${target}" target="_blank">Prior operation</a>`);
      let newViewer;
      let release;
      const newClick = new Promise(resolve => { release = resolve; });
      const current = assert.rejects(run("HG-0015",
        "document.querySelector('a').onclick=e=>{ e.preventDefault(); window.releasePrior(); };",
        2000, async viewer => { newViewer = viewer; await viewer.exposeFunction("releasePrior", release); }),
        /Timeout/i);
      await Promise.race([newClick, current.then(() => { throw new Error("current real click was not observed"); })]);
      assert.notEqual(newViewer, oldViewer);
      assert.notEqual(newViewer.context(), oldViewer.context());
      assert.equal(newViewer.isClosed(), false, "prior popup must occur during the new operation");
      const [pastPopup] = await Promise.all([oldViewer.waitForEvent("popup", { timeout: 1000 }), oldViewer.locator("a").click()]);
      assert.equal(await pastPopup.opener(), oldViewer);
      assert.equal(pastPopup.context(), prior);
      assert.equal(pastPopup.url(), target, "stale event has the same valid destination");
      assert.equal(newViewer.isClosed(), false, "same-target stale popup observed before new timeout");
      await current;
      const trace = traces.at(-1);
      assert.equal(trace.outcome, "FAIL");
      assert.equal(trace.documentRequests.length, 0);
      assert.ok(trace.events.some(e => e.phase === "popup-not-observed"));
    } finally {
      await prior.close();
    }
    await run("HG-0016");
    assert.equal(traces.at(-1).outcome, "PASS");
  });

  await t.test("HTTP 200 from same volume cannot pass wrong article", async () => {
    await assert.rejects(run("HG-0017", after(0, origin + "/volume#other")), /popup lost\/changed hash/);
    const trace = traces.at(-1);
    assert.equal(trace.outcome, "FAIL");
    assert.equal(trace.documentRequests[0].status, 200);
    assert.ok(!trace.events.some(e => e.phase === "expected-section-observed"));
  });
});
