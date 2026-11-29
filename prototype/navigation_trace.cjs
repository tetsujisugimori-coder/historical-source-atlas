"use strict";
const { performance } = require("node:perf_hooks");

function recorder(operation) {
  const start = performance.now();
  const events = [];
  const observe = (phase, details = {}) => events.push({
    phase, utc: new Date().toISOString(), elapsedMs: +(performance.now() - start).toFixed(3), ...details
  });
  return { operation, events, observe };
}

// Context-level observation captures the first popup request before Playwright
// exposes the popup. Resolve Request -> Frame -> Page only after assignment.
function observeDocuments(context, observe) {
  const requests = new Map();
  const track = req => {
    if (!req.isNavigationRequest() || req.resourceType() !== "document") return null;
    if (!requests.has(req)) requests.set(req, { requestId: requests.size + 1, url: req.url() });
    return requests.get(req);
  };
  const onRequest = req => {
    const row = track(req);
    if (row) observe("document-request", { ...row, redirectedFrom: requests.get(req.redirectedFrom())?.requestId ?? null });
  };
  const onResponse = response => {
    const row = track(response.request());
    if (row) {
      row.status = response.status();
      observe("document-response", { ...row });
    }
  };
  const onFinished = req => {
    const row = track(req);
    if (row) observe("document-requestfinished", { ...row });
  };
  const onFailed = req => {
    const row = track(req);
    if (row) observe("document-requestfailed", { ...row, failure: req.failure() });
  };
  const hooks = { request: onRequest, response: onResponse, requestfinished: onFinished, requestfailed: onFailed };
  for (const [name, handler] of Object.entries(hooks)) context.on(name, handler);
  return {
    requestsFor(page) {
      return [...requests].filter(([req]) => {
        try { return req.frame() === page.mainFrame(); } catch { return false; }
      }).map(([, row]) => ({ ...row }));
    },
    detach() { for (const [name, handler] of Object.entries(hooks)) context.off(name, handler); }
  };
}

function observePage(page, observe) {
  const log = (phase, fields = {}) => observe(phase, { actualUrl: page.url(), ...fields });
  const hooks = {
    framenavigated: frame => {
      if (frame === page.mainFrame()) log("main-frame-navigated", { frameUrl: frame.url() });
    },
    domcontentloaded: () => log("domcontentloaded-event"),
    close: () => log("page-closed"),
    crash: () => log("page-crash"),
  };
  for (const [name, handler] of Object.entries(hooks)) page.on(name, handler);
  return () => { for (const [name, handler] of Object.entries(hooks)) page.off(name, handler); };
}

module.exports = { recorder, observeDocuments, observePage };
