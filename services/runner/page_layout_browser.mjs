// The browser run of AP-21 (condition 6 of runs/AP-21/06-plan-decision.md): where the nav and the statement are, measured
// in a headless Chrome at 1440x780 and at 390x660 (mobile emulation, scale 3) on /, /lab and /cv. Heavy: run it only in the
// heavy slot, against a page server of a clone on a loopback port, never against the show's port.
//
// Run: node services/runner/page_layout_browser.mjs <devtools port> <page port> [empty folder for the six screenshots]
// (the caller has started the headless Chrome and the page server of a clone; exit 2 when there is no page server on the
// page port or the folder is not empty)
// It prints one line per case and size and address ("pass" or "FAIL", then the measure) and exits 1 when a case fails.
// It finds things by nav, #statement, data-screen and data-only only; it starts and ends nothing but its own tab.
import { readdirSync, writeFileSync } from "node:fs";

const [devtools, port, shots] = process.argv.slice(2);
const SIZES = [
  { name: "1440", width: 1440, height: 780, deviceScaleFactor: 1, mobile: false },
  { name: "390", width: 390, height: 660, deviceScaleFactor: 3, mobile: true },
];
const PATHS = { "/": "live", "/lab": "lab", "/cv": "cv" };

// Runs in the page; returns the measures. Window sizes are the document's client box, so a scrollbar does not count.
const MEASURE = `(() => {
  const box = el => { const r = el.getBoundingClientRect(); return { left: r.left, right: r.right, top: r.top, bottom: r.bottom, width: r.width, height: r.height }; };
  const name = { "/": "live", "/lab": "lab", "/cv": "cv" }[location.pathname];
  const nav = document.querySelector("nav");
  const statement = document.getElementById("statement");
  const shown = el => !!el && el.getClientRects().length > 0 && getComputedStyle(el).visibility !== "hidden";
  const first = name === "live" ? statement : document.querySelector('section[data-screen="' + name + '"] h2');
  const stage = document.querySelector('section[data-screen="live"] .stage');
  return {
    name, width: document.documentElement.clientWidth, height: document.documentElement.clientHeight,
    nav: box(nav),
    links: [...nav.querySelectorAll("a")].map(a => ({ text: a.textContent, box: box(a), current: a.hasAttribute("aria-current"), path: a.pathname })),
    first: first && shown(first) ? box(first) : null,
    statement: shown(statement) ? box(statement) : null,
    stage: shown(stage) ? box(stage) : null,
  };
})()`;

function cases(m, size) {
  const out = [];
  const add = (name, ok, detail) => out.push({ name, ok, detail });
  const centre = m.nav.left + m.nav.width / 2;
  add("nav centred", Math.abs(centre - m.width / 2) <= 2, `nav centre ${centre.toFixed(1)}, window centre ${m.width / 2}`);
  const outside = m.links.filter(l => l.box.left < 0 || l.box.right > m.width || l.box.top < 0 || l.box.bottom > m.height);
  add("all three links inside the window", m.links.length === 3 && !outside.length,
      `${m.links.length} links, outside: ${outside.map(l => `${l.text} ${l.box.left.toFixed(0)}-${l.box.right.toFixed(0)}`).join(", ") || "none"}`);
  add("nav at the top", m.nav.top < 120, `nav top ${m.nav.top.toFixed(1)}`);
  add("nav above the content", !!m.first && m.nav.bottom <= m.first.top,
      `nav bottom ${m.nav.bottom.toFixed(1)}, first content top ${m.first ? m.first.top.toFixed(1) : "not shown"}`);
  const current = m.links.filter(l => l.current);
  add("the current screen marked", current.length === 1 && PATHS[current[0].path] === m.name,
      `marked: ${current.map(l => l.text).join(", ") || "none"}`);
  if (m.name === "live") {
    add("statement visible", !!m.statement && m.statement.bottom <= m.height,
        `statement bottom ${m.statement ? m.statement.bottom.toFixed(1) : "not shown"}, window ${m.height}`);
    if (size.name === "1440") {
      const s = m.stage;
      const inside = s ? (Math.min(s.bottom, m.height) - Math.max(s.top, 0)) / s.height : 0;
      add("picture on the first screen at 1440", !!s && s.top < 0.6 * m.height && inside >= 0.4,
          `stage top ${s ? s.top.toFixed(1) : "not shown"} (limit ${0.6 * m.height}), ${(inside * 100).toFixed(0)} % inside`);
    }
  } else {
    add("statement only on the live screen", !m.statement, `statement ${m.statement ? "shown" : "not shown"}`);
  }
  return out;
}

async function main() {
  if (shots && readdirSync(shots).length) { console.error(`the screenshot folder ${shots} is not empty`); process.exit(2); }
  const up = await fetch(`http://127.0.0.1:${port}/`).then(r => r.status === 200, () => false);
  if (!up) { console.error(`no page server on 127.0.0.1:${port}`); process.exit(2); }
  const tab = await (await fetch(`http://127.0.0.1:${devtools}/json/new?about:blank`, { method: "PUT" })).json();
  const socket = new WebSocket(tab.webSocketDebuggerUrl);
  await new Promise((resolve, reject) => { socket.onopen = resolve; socket.onerror = reject; });
  let next = 0;
  const waiting = new Map(), events = [];
  socket.onmessage = e => {
    const message = JSON.parse(e.data);
    if (message.id && waiting.has(message.id)) { waiting.get(message.id)(message); waiting.delete(message.id); }
    else if (message.method) events.push(message.method);
  };
  const send = (method, params = {}) => new Promise((resolve, reject) => {
    const id = ++next;
    waiting.set(id, m => (m.error ? reject(new Error(`${method}: ${m.error.message}`)) : resolve(m.result)));
    socket.send(JSON.stringify({ id, method, params }));
  });
  const settle = ms => new Promise(r => setTimeout(r, ms));
  await send("Page.enable");
  let failed = 0;
  try {
    for (const size of SIZES) {
      await send("Emulation.setDeviceMetricsOverride", size);
      await send("Emulation.setTouchEmulationEnabled", { enabled: size.mobile });
      for (const path of Object.keys(PATHS)) {
        events.length = 0;
        await send("Page.navigate", { url: `http://127.0.0.1:${port}${path}` });
        for (let i = 0; i < 100 && !events.includes("Page.loadEventFired"); i++) await settle(50);
        await settle(700);
        const { result } = await send("Runtime.evaluate", { expression: MEASURE, returnByValue: true });
        for (const c of cases(result.value, size)) {
          failed += !c.ok;
          console.log(`${c.ok ? "pass" : "FAIL"} ${size.name} ${path} | ${c.name} | ${c.detail}`);
        }
        if (shots) {
          const { data } = await send("Page.captureScreenshot", { format: "png" });
          writeFileSync(`${shots}/${PATHS[path]}-${size.name}.png`, Buffer.from(data, "base64"));
        }
      }
    }
  } finally {
    socket.close();
    await fetch(`http://127.0.0.1:${devtools}/json/close/${tab.id}`);
  }
  console.log(`${failed} failed`);
  process.exit(failed ? 1 : 0);
}

main().catch(e => { console.error(String(e)); process.exit(2); });
