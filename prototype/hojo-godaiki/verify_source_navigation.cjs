"use strict";
// Verify the hyperlinks in the Hojo viewer by clicking them in a
// browser, not by merely comparing href strings or trusting URL fragments.
const fs = require("node:fs");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { recorder, observeDocuments, observePage } = require("../navigation_trace.cjs");

const HERE = __dirname;
const expectedIds = Array.from({ length: 36 }, (_, n) => `HG-${String(n + 1).padStart(4, "0")}`);

function assert(value, message) {
  if (!value) throw new Error(message);
}

const documentKey = href => {
  const url = new URL(href);
  return url.origin + decodeURIComponent(url.pathname) + url.search;
};

async function checkOne(viewer, record, trace, popupTimeoutMs, sourceOrigin) {
  const link = viewer.locator(`article[id="${record.id}"] a`, { hasText: "Wikisource原節を読む" });
  assert((await link.count()) === 1, `${record.id}: missing/duplicated viewer link`);
  const href = await link.getAttribute("href");
  const expected = record.source_url;
  assert(href === expected, `${record.id}: HTML link != article source_url`);

  const desired = new URL(expected);
  const fragment = decodeURIComponent(desired.hash.substring(1));
  assert(desired.origin === sourceOrigin && fragment.length > 0,
    `${record.id}: invalid source domain/fragment`);

  const context = viewer.context();
  const { observe } = trace;
  const docs = observeDocuments(context, observe);
  const popups = new Set();
  const onPopup = page => {
    popups.add(page);
    observe("popup-created", { actualUrl: page.url(), popupNumber: popups.size });
    observePage(page, observe);
  };
  viewer.on("popup", onPopup);
  let popup;
  try {
    const expectedPopup = viewer.waitForEvent("popup", { timeout: popupTimeoutMs });
    observe("click-started", { href, expectedFragment: fragment });
    const click = link.click({ timeout: popupTimeoutMs }).then(
      () => observe("click-finished", { outcome: "SUCCESS" }),
      error => { observe("click-finished", { outcome: "FAIL", error: error.message }); throw error; }
    );
    [popup] = await Promise.all([expectedPopup, click]);
    assert(await popup.opener() === viewer && popup.context() === context,
      `${record.id}: popup is not owned by this operation`);
    await popup.waitForLoadState("domcontentloaded", { timeout: 30000 });
    observe("domcontentloaded-observed", { actualUrl: popup.url() });
    assert(documentKey(popup.url()) === documentKey(expected),
      `${record.id}: popup did not land at requested Wikisource volume`);
    assert(decodeURIComponent(new URL(popup.url()).hash.substring(1)) === fragment,
      `${record.id}: popup lost/changed hash`);
    await popup.waitForFunction(({ fragment, chapter }) => {
      const target = document.getElementById(fragment);
      if (!target) return false;
      const heading = target.closest("h1,h2,h3,h4,h5,h6");
      const label = heading?.textContent.trim() || target.textContent.trim();
      if (label) return label.endsWith(chapter);
      // Wikisource also uses an empty span followed by the section heading.
      let sibling = target.nextElementSibling;
      while (sibling && !sibling.textContent.trim()) sibling = sibling.nextElementSibling;
      return Boolean(sibling?.textContent.trim().endsWith(chapter));
    }, { fragment, chapter: record.chapter }, { timeout: 15000 });

    await popup.waitForFunction(fragment => {
      const target = document.getElementById(fragment);
      if (!target) return false;
      const rect = target.getBoundingClientRect();
      return rect.bottom >= -32 && rect.top <= window.innerHeight;
    }, fragment, { timeout: 12000 });

    const state = await popup.evaluate(fragment => {
      const target = document.getElementById(fragment);
      const permalink = document.querySelector("#t-permalink a")?.href;
      const revision = permalink ? new URL(permalink).searchParams.get("oldid")
        || new URL(permalink).pathname.match(/PermanentLink\/(\d+)$/)?.[1] || null : null;
      return { href: location.href, title: document.title, fragment, revision,
        targetFound: Boolean(target), targetY: target?.getBoundingClientRect().top,
        viewportHeight: innerHeight, scrollY };
    }, fragment);
    assert(documentKey(state.href) === documentKey(expected) &&
      decodeURIComponent(new URL(state.href).hash.substring(1)) === fragment,
      `${record.id}: popup final URL does not match selected article`);
    const matching = docs.requestsFor(popup).filter(row => documentKey(row.url) === documentKey(expected));
    assert(popups.size === 1, `${record.id}: ambiguous popup count ${popups.size}`);
    assert(matching.length === 1 && matching[0].status >= 200 && matching[0].status < 300,
      `${record.id}: missing, ambiguous or non-success correlated document response`);
    state.status = matching[0].status;
    state.documentURL = matching[0].url;
    state.documentRequestId = matching[0].requestId;
    observe("expected-section-observed", { ...state, chapter: record.chapter });
    console.log(`PASS ${record.id} ${record.chapter}: ${JSON.stringify(state)}`);
  } catch (error) {
    const state = await (popup ? popup.evaluate(() => ({
      href: location.href, title: document.title,
      bodyLength: (document.body?.innerText || "").length,
      bodyStart: (document.body?.innerText || "").slice(0, 800),
      targetIDs: [...document.querySelectorAll("[id]")].map(x => x.id)
        .filter(x => /伊豆|早雲|関東|天文|上杉|生捕|小田原|旗馬|犬也|弓馬/.test(x)).slice(0, 30),
      tocLinks: [...document.querySelectorAll('a[href*="#"]')]
        .map(x=>({text:(x.textContent||"").trim().slice(0,75), href:x.getAttribute("href")}))
        .filter(x=>/伊豆|早雲|関東|天文|上杉|生捕|小田原|旗馬|犬也|弓馬/.test(x.text))
        .slice(0, 25),
      headings: [...document.querySelectorAll("h1,h2,h3,h4,h5,h6")]
        .map(x => ({text: (x.textContent || "").trim().slice(0,90),
          ids: [x.id, ...[...x.querySelectorAll("[id]")].map(n=>n.id)]}))
        .filter(x => /伊豆早雲|関東天文|上杉朝成|旗馬じるし|犬也入道/.test(x.text))
        .slice(0, 20)
    })) : Promise.resolve({ popup: "NOT_OBSERVED" })).catch(e => ({diagnosticError: String(e)}));
    throw new Error(`${record.id}: real click/section-position verification FAILED: ${error.message}; ${JSON.stringify(state)}`);
  } finally {
    trace.documentRequests = popup ? docs.requestsFor(popup) : [];
    if (!popups.size) observe("popup-not-observed");
    viewer.off("popup", onPopup);
    // Keep document observation enabled through context close for shutdown.
    trace.detachDocuments = docs.detach;
  }
}

// A failure or late popup cannot bleed into the next section: each actual
// click has its own opener, popup and exclusive browser context.
async function checkRecord(browser, record, {
  setup = viewer => viewer.goto(pathToFileURL(path.join(HERE, "index.html")).href),
  popupTimeoutMs = 20000,
  sourceOrigin = "https://ja.wikisource.org",
  log = trace => console.log("OBSERVATION " + JSON.stringify(trace))
} = {}) {
  const trace = recorder(record.id);
  const context = await browser.newContext({ viewport: { width: 1280, height: 780 } });
  try {
    const viewer = await context.newPage();
    await setup(viewer);
    await checkOne(viewer, record, trace, popupTimeoutMs, sourceOrigin);
    trace.outcome = "PASS";
  } catch (error) {
    trace.outcome = "FAIL";
    trace.observe("operation-error", { error: error.message });
    throw error;
  } finally {
    await context.close();
    trace.detachDocuments?.();
    trace.observe("operation-context-closed");
    const { operation, events, documentRequests = [], outcome } = trace;
    log({ operation, events, documentRequests, outcome });
  }
}

function selectRecords(records, onlyId) {
  assert(records.length === expectedIds.length &&
    records.every((record, index) => record.id === expectedIds[index]),
    `exactly ${expectedIds.length} ordered Hojo articles required`);
  if (onlyId === undefined) return records;
  assert(expectedIds.includes(onlyId),
    `FAIL limited: 0 checks attempted; unknown ONLY_HG_ID ${JSON.stringify(onlyId)}`);
  return records.filter(record => record.id === onlyId);
}

async function checkSections(records, onlyId, check) {
  const mode = onlyId === undefined ? "full" : "limited";
  const expected = new Set(onlyId === undefined ? expectedIds : [onlyId]);
  const attempted = new Set();
  const succeeded = new Set();

  for (const record of records) {
    const id = record.id;
    assert(expected.has(id) && !attempted.has(id), `unexpected or duplicate section check: ${id}`);
    attempted.add(id);
    try {
      await check(record);
      succeeded.add(id);
    } catch (error) {
      console.error(`FAIL ${id}: ${error.stack || error}`);
    }
  }

  const counts = `${succeeded.size}/${expected.size} passed, ${attempted.size} attempted`;
  assert(attempted.size === expected.size && succeeded.size === expected.size,
    `FAIL ${mode}: ${counts}`);
  return `PASS ${mode}: ${counts} in Chromium`;
}

async function main() {
  const data = JSON.parse(fs.readFileSync(path.join(HERE, "hojo_godaiki_records.json"), "utf8"));
  const onlyId = process.env.ONLY_HG_ID;
  const records = selectRecords(data.records, onlyId);
  const { chromium } = require("playwright");
  const browser = await chromium.launch({headless: true});
  let summary;
  try {
    summary = await checkSections(records, onlyId, record => checkRecord(browser, record));
  } finally {
    await browser.close();
  }
  console.log(summary);
}

if (require.main === module) {
  main().catch(error => { console.error(error.stack || error); process.exitCode = 1; });
}

module.exports = { selectRecords, checkSections, checkRecord };
