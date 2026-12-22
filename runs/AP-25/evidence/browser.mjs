// The headless-Chrome driver of AP-25's page checks (page_check.py, within_minute.py). Heavy: run only in the heavy slot,
// against a page server of a copy on a loopback port of its own, never the show's port. It starts and ends nothing but
// its own tab.
//
//   node browser.mjs read  <devtools port> <url> <wait ms> [shift of the page's clock, ms]
//        one JSON line: the development block as the page shows it (state, line, op, alarms, markup found inside)
//   node browser.mjs watch <devtools port> <url> <seconds>
//        one JSON line every 250 ms: {"t": this computer's time in s, "line": ..., "op": ...}
//   node browser.mjs shot  <devtools port> <url> <width> <height> <mobile 0|1> <file> <wait ms>
//        a screenshot of the window, and one JSON line: {"scroll": horizontal overflow in px}
import { writeFileSync } from "node:fs";

const [command, devtools, url, ...rest] = process.argv.slice(2);
const READ = `(() => {
  const dev = document.getElementById("dev");
  const text = id => document.getElementById(id).textContent;
  return { state: dev.dataset.state, line: text("dev-line"), op: text("dev-op"),
           alarms: [...document.querySelectorAll("#dev-alarms li")].map(li => li.textContent),
           markup: dev.querySelectorAll("img, script, iframe").length,
           scroll: document.documentElement.scrollWidth - document.documentElement.clientWidth };
})()`;

async function tab() {
  const made = await (await fetch(`http://127.0.0.1:${devtools}/json/new?about:blank`, { method: "PUT" })).json();
  const socket = new WebSocket(made.webSocketDebuggerUrl);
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
  const close = async () => { socket.close(); await fetch(`http://127.0.0.1:${devtools}/json/close/${made.id}`); };
  await send("Page.enable");
  return { send, events, close };
}
const settle = ms => new Promise(r => setTimeout(r, ms));
async function open(page, address) {
  page.events.length = 0;
  await page.send("Page.navigate", { url: address });
  for (let i = 0; i < 100 && !page.events.includes("Page.loadEventFired"); i++) await settle(50);
}
async function evaluate(page) {
  const { result } = await page.send("Runtime.evaluate", { expression: READ, returnByValue: true });
  return result.value;
}

async function main() {
  const page = await tab();
  try {
    if (command === "read") {
      const [wait, shift] = rest.map(Number);
      if (shift) {  // the viewer's clock is wrong by `shift` ms: every Date in the page reads it so
        await page.send("Page.addScriptToEvaluateOnNewDocument", { source: `(() => { const real = Date, by = ${shift};
          class Shifted extends real { constructor(...a) { super(...(a.length ? a : [real.now() + by])); }
            static now() { return real.now() + by; } }
          globalThis.Date = Shifted; })();` });
      }
      await open(page, url);
      await settle(wait);
      console.log(JSON.stringify(await evaluate(page)));
    } else if (command === "watch") {
      await open(page, url);
      const end = Date.now() + Number(rest[0]) * 1000;
      while (Date.now() < end) {
        const seen = await evaluate(page);
        console.log(JSON.stringify({ t: Date.now() / 1000, line: seen.line, op: seen.op }));
        await settle(250);
      }
    } else if (command === "shot") {
      const [width, height, mobile, file, wait] = rest;
      await page.send("Emulation.setDeviceMetricsOverride", { width: Number(width), height: Number(height),
        deviceScaleFactor: mobile === "1" ? 2 : 1, mobile: mobile === "1" });
      await open(page, url);
      await settle(Number(wait));
      const { data } = await page.send("Page.captureScreenshot", { format: "png" });
      writeFileSync(file, Buffer.from(data, "base64"));
      console.log(JSON.stringify({ scroll: (await evaluate(page)).scroll }));
    } else {
      throw new Error("unknown command");
    }
  } finally {
    await page.close();
  }
}

main().catch(e => { console.error(String(e).slice(0, 200)); process.exit(2); });
