// The browser checks of AP-60 (runs/AP-60/04-plan.md, checks A, B, D, E and G; conditions 2, 8 and 11 of
// 06-plan-decision.md): the Lab's backlog table measured in a headless Chrome on /lab only. Heavy: run it only in the
// heavy slot, against a page server of a copy on a loopback port of its own, never against the show's port.
//
// Run: node services/runner/lab_table_browser.mjs <devtools port> <page port> measure
//      node services/runner/lab_table_browser.mjs <devtools port> <page port> shot <width> <file>
// (the caller has started the headless Chrome and the page server; exit 2 when there is no page server on the port)
// `measure` prints one JSON line per check and size: {"check", "size", "ok", "detail"}. It finds things by
// data-screen="lab", #lab-views, #board and nav only; it starts and ends nothing but its own tab.
import { writeFileSync } from "node:fs";

const [devtools, port, mode, width, file] = process.argv.slice(2);
const SIZES = {
  1280: { width: 1280, height: 800, deviceScaleFactor: 1, mobile: false },
  760: { width: 760, height: 800, deviceScaleFactor: 1, mobile: false },
  600: { width: 600, height: 800, deviceScaleFactor: 1, mobile: false },
  390: { width: 390, height: 660, deviceScaleFactor: 3, mobile: true },
};

// Runs in the page; returns the measures. Works on AP-28's list (li > details > summary) too, so that the same checks
// can be seen to fail on main's page.
const MEASURE = `(() => {
  const css = el => getComputedStyle(el);
  const shown = el => !!el && el.getClientRects().length > 0 && css(el).display !== "none" && css(el).visibility !== "hidden";
  const rgb = text => (text.match(/[0-9.]+/g) || []).map(Number);
  const lum = ([r, g, b]) => { const f = c => { c /= 255; return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4; };
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
  const ratio = (a, b) => { const [h, l] = [lum(a), lum(b)].sort((x, y) => y - x); return (h + 0.05) / (l + 0.05); };
  const ground = el => { for (let at = el; at; at = at.parentElement) { const c = rgb(css(at).backgroundColor);
    if (c.length === 3 || (c.length === 4 && c[3] > 0)) return c.slice(0, 3); } return [20, 17, 15]; };
  const list = document.getElementById("board-list");
  const rows = [...(list ? list.children : [])].map(r => r.tagName === "TR" ? (r.classList.contains("b-row") ? r : null)
    : r.querySelector("summary")).filter(Boolean);
  const head = document.querySelector("#board thead tr");
  const lines = (head ? [head] : []).concat(rows).map(r => [...r.children].filter(shown).map(c => c.getBoundingClientRect().left));
  const columns = Math.max(0, ...lines.map(l => l.length));
  const spread = [];
  for (let i = 0; i < columns; i++) { const xs = lines.map(l => l[i]).filter(x => x !== undefined); spread.push(Math.max(...xs) - Math.min(...xs)); }
  const nav = document.querySelector("nav").getBoundingClientRect();
  const view = document.querySelector("#lab-views h3");
  const marks = [...document.querySelectorAll("#board-list tr.b-row")].map(r => {
    const mark = r.querySelector(".b-mark"), word = r.querySelector(".b-word"), back = ground(r);
    return { type: word ? word.textContent : "", work: r.classList.contains("b-work"), back,
             mark: mark ? rgb(css(mark).backgroundColor).slice(0, 3) : null, word: word ? rgb(css(word).color).slice(0, 3) : null };
  });
  const backs = [...new Set(marks.map(m => m.back.join(",")))].map(b => b.split(",").map(Number));
  const work = document.querySelector("#board-list tr.b-row.b-work"), plain = document.querySelector("#board-list tr.b-row:not(.b-work)");
  const edge = work ? css(work.children[0]).boxShadow : "";
  const edgeColour = rgb(edge).slice(0, 3), edgeWidth = edge.includes("inset") ? rgb(edge)[3] : 0;
  return {
    width: document.documentElement.clientWidth, scroll: document.documentElement.scrollWidth - document.documentElement.clientWidth,
    frames: [...document.querySelectorAll("#board .b-frame")].filter(shown).map(f => f.scrollWidth - f.clientWidth),
    navCentre: nav.left + nav.width / 2, head: !!head && shown(head), rows: rows.length, spread,
    view: view && shown(view) ? { text: view.textContent, left: view.getBoundingClientRect().left, right: view.getBoundingClientRect().right,
                                  next: view.parentElement.nextElementSibling ? view.parentElement.nextElementSibling.id : "" } : null,
    colours: marks.filter(m => m.mark && m.word).flatMap(m => backs.map(b => ({ type: m.type, work: m.work,
      mark: ratio(m.mark, b), word: ratio(m.word, b) }))),
    workBack: work ? ground(work).join(",") : "", plainBack: plain ? ground(plain).join(",") : "",
    edgeWidth, edgeRatio: edgeColour.length === 3 ? ratio(edgeColour, ground(document.body)) : 0,
  };
})()`;

function checks(m, size) {
  const out = [];
  const add = (check, ok, detail) => out.push({ check, size, ok, detail });
  if (size === 1280 || size === 390) {
    add("A the view is named Backlog", !!m.view && m.view.text === "Backlog" && m.view.left >= 0 && m.view.right <= m.width && m.view.next === "board",
        m.view ? `"${m.view.text}" at ${m.view.left.toFixed(0)}-${m.view.right.toFixed(0)}, next element #${m.view.next}` : "no heading shown");
    const worst = m.spread.length ? Math.max(...m.spread) : Infinity;
    add("B a header row and every column's left edges within 1 px", m.head && m.rows > 1 && worst <= 1,
        `header row ${m.head ? "shown" : "missing"}, ${m.rows} rows, largest spread ${worst.toFixed(1)} px (by column: ${m.spread.map(s => s.toFixed(1)).join(" ")})`);
  }
  if (size !== 1280) {
    add("D the page does not scroll sideways", m.scroll <= 0, `page ${m.scroll} px wider than the window`);
    add("D the nav centred within 1 px", Math.abs(m.navCentre - m.width / 2) <= 1, `nav centre ${m.navCentre.toFixed(1)}, window centre ${m.width / 2}`);
    add("D the table's frame does not scroll", m.frames.every(f => f <= 0), `frame overflow ${m.frames.join(", ") || "no frame"} px`);
  }
  if (size === 1280) {
    const low = m.colours.filter(c => c.mark < 3 || c.word < 4.5);
    const least = m.colours.length ? Math.min(...m.colours.map(c => c.word)) : 0;
    add("E marks 3:1 and type words 4.5:1 on every row background", m.colours.length > 0 && !low.length,
        `${m.colours.length} pairs, lowest ${least.toFixed(2)}:1${low.length ? ", below: " + low.map(c => `${c.type}${c.work ? " in work" : ""}`).join(", ") : ""}`);
    add("G the row in work has its own background and a 3 px edge of 3:1", !!m.workBack && m.workBack !== m.plainBack && m.edgeWidth >= 3 && m.edgeRatio >= 3,
        `background ${m.workBack || "none"} against ${m.plainBack || "none"}, edge ${m.edgeWidth} px at ${m.edgeRatio.toFixed(2)}:1`);
  }
  return out;
}

async function main() {
  const up = await fetch(`http://127.0.0.1:${port}/lab`).then(r => r.status === 200, () => false);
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
  const open = async size => {
    await send("Emulation.setDeviceMetricsOverride", size);
    await send("Emulation.setTouchEmulationEnabled", { enabled: size.mobile });
    events.length = 0;
    await send("Page.navigate", { url: `http://127.0.0.1:${port}/lab` });
    for (let i = 0; i < 100 && !events.includes("Page.loadEventFired"); i++) await settle(50);
    for (let i = 0; i < 100; i++) {  // the list is read after the load; the development state with it
      const { result } = await send("Runtime.evaluate", { expression: 'document.querySelectorAll("#board-list > *").length', returnByValue: true });
      if (result.value > 0) break;
      await settle(100);
    }
    await settle(1500);
  };
  await send("Page.enable");
  try {
    if (mode === "measure") {
      for (const name of [1280, 390, 600, 760]) {
        await open(SIZES[name]);
        const { result } = await send("Runtime.evaluate", { expression: MEASURE, returnByValue: true });
        for (const c of checks(result.value, name)) console.log(JSON.stringify(c));
      }
    } else if (mode === "shot") {
      await open(SIZES[width]);
      const { contentSize } = await send("Page.getLayoutMetrics");
      const clip = { x: 0, y: 0, width: SIZES[width].width, height: Math.min(Math.ceil(contentSize.height), 4000), scale: 1 };
      const { data } = await send("Page.captureScreenshot", { format: "png", captureBeyondViewport: true, clip });
      writeFileSync(file, Buffer.from(data, "base64"));
      console.log(JSON.stringify({ shot: file.split("/").pop(), height: clip.height }));
    }
  } finally {
    socket.close();
    await fetch(`http://127.0.0.1:${devtools}/json/close/${tab.id}`);
  }
}

main().catch(e => { console.error(String(e)); process.exit(2); });
