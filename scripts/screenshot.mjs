#!/usr/bin/env node
/**
 * Capture screenshots of the running app through the Chrome DevTools Protocol.
 *
 * Usage:  node scripts/screenshot.mjs <base-url> <out-dir>
 * Requires a local Chrome/Chromium started with --remote-debugging-port=9222.
 * No npm dependency: Node 18+ ships fetch and WebSocket.
 */
const BASE = process.argv[2] ?? "http://localhost:3000";
const OUT = process.argv[3] ?? "/downloads/screens";
const CDP = process.env.CDP_URL ?? "http://127.0.0.1:9222";
import { writeFileSync, mkdirSync } from "node:fs";

let seq = 0;
const pending = new Map();

function connect(wsUrl) {
  const ws = new WebSocket(wsUrl);
  ws.addEventListener("message", (event) => {
    const msg = JSON.parse(event.data);
    if (msg.id && pending.has(msg.id)) {
      const { resolve, reject } = pending.get(msg.id);
      pending.delete(msg.id);
      msg.error ? reject(new Error(JSON.stringify(msg.error))) : resolve(msg.result);
    }
  });
  const ready = new Promise((resolve, reject) => {
    ws.addEventListener("open", () => resolve());
    ws.addEventListener("error", (e) => reject(new Error("websocket error " + e.message)));
  });
  const send = (method, params = {}) =>
    new Promise((resolve, reject) => {
      const id = ++seq;
      pending.set(id, { resolve, reject });
      ws.send(JSON.stringify({ id, method, params }));
    });
  return { ws, ready, send };
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function evaluate(send, expression) {
  const { result } = await send("Runtime.evaluate", {
    expression,
    awaitPromise: true,
    returnByValue: true,
  });
  return result?.value;
}

async function shot(send, name, { width = 1440, height = 900, full = true } = {}) {
  const contentHeight = await evaluate(
    send,
    "Math.max(document.body.scrollHeight, document.documentElement.scrollHeight)",
  );
  const targetHeight = full ? Math.min(Math.max(contentHeight || height, height), 6000) : height;
  await send("Emulation.setDeviceMetricsOverride", {
    width,
    height: targetHeight,
    deviceScaleFactor: 1,
    mobile: width < 600,
  });
  const timing = await evaluate(
    send,
    `(() => {
      const n = performance.getEntriesByType('navigation')[0];
      const res = performance.getEntriesByType('resource');
      const bytes = res.reduce((sum, r) => sum + (r.transferSize || 0), 0);
      return {
        dcl: n ? Math.round(n.domContentLoadedEventEnd) : null,
        load: n ? Math.round(n.loadEventEnd) : null,
        resources: res.length,
        transferredKB: Math.round(bytes / 1024),
      };
    })()`,
  );
  console.log(`perf ${name}:`, JSON.stringify(timing));
  await sleep(400);
  const { data } = await send("Page.captureScreenshot", {
    format: "png",
    captureBeyondViewport: true,
  });
  mkdirSync(OUT, { recursive: true });
  const path = `${OUT}/${name}.png`;
  writeFileSync(path, Buffer.from(data, "base64"));
  console.log(`saved ${path} (${width}x${targetHeight})`);
}

async function clickByText(send, text) {
  const ok = await evaluate(
    send,
    `(() => {
      const el = [...document.querySelectorAll('button, a')].find((n) => n.textContent.trim().startsWith(${JSON.stringify(text)}));
      if (!el) return false;
      el.click();
      return true;
    })()`,
  );
  if (!ok) throw new Error(`no clickable element with text "${text}"`);
  await sleep(900);
}

async function fill(send, selector, value) {
  const ok = await evaluate(
    send,
    `(() => {
      const el = document.querySelector(${JSON.stringify(selector)});
      if (!el) return false;
      const setter = Object.getOwnPropertyDescriptor(el.constructor.prototype, 'value').set;
      setter.call(el, ${JSON.stringify(value)});
      el.dispatchEvent(new Event('input', { bubbles: true }));
      el.dispatchEvent(new Event('change', { bubbles: true }));
      return true;
    })()`,
  );
  if (!ok) throw new Error(`no field ${selector}`);
  await sleep(150);
}

async function openPage(url, width) {
  const res = await fetch(`${CDP}/json/new?${encodeURIComponent(url)}`, { method: "PUT" });
  const target = await res.json();
  const { ws, ready, send } = connect(target.webSocketDebuggerUrl);
  await ready;
  await send("Page.enable");
  await send("Runtime.enable");
  await send("Emulation.setDeviceMetricsOverride", {
    width,
    height: 900,
    deviceScaleFactor: 1,
    mobile: width < 600,
  });
  await send("Page.navigate", { url });
  await sleep(2500);
  return { ws, send, targetId: target.id };
}

async function close(ws, targetId) {
  try {
    ws.close();
    await fetch(`${CDP}/json/close/${targetId}`);
  } catch {
    /* ignore */
  }
}

const jobs = [
  {
    name: "home-desktop",
    url: `${BASE}/`,
    width: 1440,
    actions: [],
  },
  {
    name: "home-mobile",
    url: `${BASE}/`,
    width: 390,
    actions: [],
  },
  {
    name: "workspace-assistant",
    url: `${BASE}/workspace`,
    width: 1440,
    actions: [
      { click: "Deflection of a simply supported beam" },
      { wait: 1800 },
    ],
  },
  {
    name: "workspace-calculator",
    url: `${BASE}/workspace`,
    width: 1440,
    actions: [
      { click: "Calculator" },
      { wait: 1200 },
      { fill: "#formula-select", value: "beam-deflection-point" },
      { wait: 600 },
      { fill: "#input-F", value: "12" },
      { fill: 'select[aria-label="Unit for Point load"]', value: "kN" },
      { fill: "#input-L", value: "4" },
      { fill: "#input-E", value: "200" },
      { fill: 'select[aria-label="Unit for Elastic modulus"]', value: "GPa" },
      { fill: "#input-I", value: "8.53e-6" },
      { click: "Calculate" },
      { wait: 1500 },
    ],
  },
  {
    name: "workspace-knowledge",
    url: `${BASE}/workspace`,
    width: 1440,
    actions: [
      { click: "Knowledge" },
      { wait: 800 },
      { fill: 'input[aria-label="Knowledge base query"]', value: "design flow head pumps" },
      { click: "Search" },
      { wait: 1600 },
    ],
  },
  {
    name: "workspace-beamlab",
    url: `${BASE}/workspace`,
    width: 1440,
    actions: [
      { click: "Beam lab" },
      { wait: 2200 },
    ],
  },
  {
    name: "workspace-beamlab-guided",
    url: `${BASE}/workspace`,
    width: 1440,
    actions: [
      { click: "Beam lab" },
      { wait: 1500 },
      { click: "guided" },
      { wait: 400 },
      { click: "Next step" },
      { wait: 300 },
      { click: "Next step" },
      { wait: 300 },
      { click: "Next step" },
      { wait: 300 },
      { click: "Solve" },
      { wait: 1600 },
    ],
  },
  {
    name: "workspace-documents",
    url: `${BASE}/workspace`,
    width: 1440,
    actions: [
      { click: "Documents" },
      { wait: 1200 },
    ],
  },
];

for (const job of jobs) {
  const { ws, send, targetId } = await openPage(job.url, job.width);
  try {
    for (const action of job.actions) {
      if (action.click) await clickByText(send, action.click);
      if (action.fill) await fill(send, action.fill, action.value);
      if (action.wait) await sleep(action.wait);
    }
    await shot(send, job.name, { width: job.width });
  } finally {
    await close(ws, targetId);
  }
}
