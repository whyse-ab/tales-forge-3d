// Builds a contact sheet of the assets for four seeds, at dusk and in daylight.
import { createServer } from "node:http";
import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { mkdtemp, readFile, writeFile, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { delimiter, dirname, extname, join, resolve, sep } from "node:path";
import { fileURLToPath } from "node:url";
import { setTimeout as sleep } from "node:timers/promises";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const web = join(root, "web");
const output = join(root, "contact-sheet.png");
const assets = process.argv[2] ? [process.argv[2]] : ["inn", "fire"];
const seeds = [1, 2, 3, 4];
const lights = ["dusk", "day"];
const width = 640;
const height = 480;
const types = {
  ".html": "text/html",
  ".js": "text/javascript",
  ".wasm": "application/wasm",
  ".css": "text/css",
  ".png": "image/png",
};

function findBrowser() {
  const override = process.env.CHROME_BIN || process.env.CHROME_PATH;
  if (override) return override;
  const candidates = [];
  for (const name of ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser"]) {
    for (const dir of (process.env.PATH || "").split(delimiter)) candidates.push(join(dir, name));
  }
  candidates.push(
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
  );
  const found = candidates.find((path) => existsSync(path));
  if (!found) throw new Error("Install Chrome or Chromium, or set CHROME_BIN to its path.");
  return found;
}

async function until(check, description) {
  const end = Date.now() + 30000;
  while (Date.now() < end) {
    const value = await check();
    if (value) return value;
    await sleep(100);
  }
  throw new Error("Timed out waiting for " + description + ".");
}

const server = createServer(async (req, res) => {
  try {
    const pathname = decodeURIComponent(new URL(req.url, "http://localhost").pathname);
    if (pathname === "/__contact_sheet") {
      res.writeHead(200, { "Content-Type": "text/html" });
      res.end("<!doctype html><title>Contact sheet</title><body></body>");
      return;
    }
    const file = resolve(web, "." + (pathname === "/" ? "/index.html" : pathname));
    if (!file.startsWith(web + sep)) {
      res.writeHead(403).end();
      return;
    }
    const data = await readFile(file);
    res.writeHead(200, { "Content-Type": types[extname(file)] || "application/octet-stream" });
    res.end(data);
  } catch {
    res.writeHead(404).end();
  }
});

let profile;
let browser;
let socket;
const pending = new Map();
const errors = [];
let sequence = 0;

function send(method, params = {}) {
  return new Promise((resolvePromise, reject) => {
    const id = ++sequence;
    pending.set(id, { resolve: resolvePromise, reject, method });
    socket.send(JSON.stringify({ id, method, params }));
  });
}

async function evaluate(expression) {
  const result = await send("Runtime.evaluate", {
    expression, awaitPromise: true, returnByValue: true,
  });
  if (result.exceptionDetails) {
    throw new Error(result.exceptionDetails.exception?.description || result.exceptionDetails.text);
  }
  return result.result.value;
}

let browserLog = "";
const watchdog = setTimeout(() => {
  console.error("The contact sheet took more than three minutes.");
  if (browser) browser.kill("SIGKILL");
  process.exit(1);
}, 180000);

try {
  if (!existsSync(join(web, "inn.wasm"))) throw new Error("Run ./build.sh first.");
  await new Promise((ok, reject) => {
    server.once("error", reject);
    server.listen(0, "127.0.0.1", ok);
  });
  const base = "http://127.0.0.1:" + server.address().port;
  profile = await mkdtemp(join(tmpdir(), "contact-sheet-"));
  const flags = [
    "--headless=new",
    "--use-angle=swiftshader",
    "--enable-unsafe-swiftshader",
    "--remote-debugging-port=0",
    "--user-data-dir=" + profile,
    "--no-first-run",
    "--no-default-browser-check",
    "--disable-dev-shm-usage",
    "--hide-scrollbars",
    "--force-device-scale-factor=1",
    "about:blank",
  ];
  // Chrome requires this flag when it runs as root.
  if (process.getuid?.() === 0) flags.unshift("--no-sandbox");
  let launchError;
  browser = spawn(findBrowser(), flags, { stdio: ["ignore", "ignore", "pipe"] });
  browser.on("error", (error) => { launchError = error; });
  browser.stderr.on("data", (data) => { browserLog = (browserLog + data).slice(-4000); });

  const port = await until(async () => {
    if (launchError) throw launchError;
    if (browser.exitCode !== null) throw new Error("The browser stopped.\n" + browserLog);
    try {
      return (await readFile(join(profile, "DevToolsActivePort"), "utf8")).split("\n")[0];
    } catch {
      return null;
    }
  }, "the browser");

  const targets = await (await fetch("http://127.0.0.1:" + port + "/json/list")).json();
  const page = targets.find((target) => target.type === "page");
  if (!page) throw new Error("The browser opened no page.");
  socket = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise((ok, reject) => {
    socket.addEventListener("open", ok, { once: true });
    socket.addEventListener("error", reject, { once: true });
  });
  socket.addEventListener("message", ({ data }) => {
    const message = JSON.parse(data);
    if (message.id && pending.has(message.id)) {
      const call = pending.get(message.id);
      pending.delete(message.id);
      if (message.error) call.reject(new Error(call.method + ": " + message.error.message));
      else call.resolve(message.result);
    } else if (message.method === "Runtime.exceptionThrown") {
      const d = message.params.exceptionDetails;
      errors.push(d.exception?.description || d.text);
    }
  });
  socket.addEventListener("close", () => {
    for (const call of pending.values()) call.reject(new Error("The browser connection closed."));
    pending.clear();
  });

  await send("Page.enable");
  await send("Runtime.enable");
  await send("Emulation.setDeviceMetricsOverride", {
    width, height, deviceScaleFactor: 1, mobile: false,
  });

  const tiles = [];
  for (const asset of assets) {
    for (const light of lights) {
      for (const seed of seeds) {
        const url = base + "/?" + new URLSearchParams({ asset, seed: String(seed), light });
        await send("Page.navigate", { url });
        await until(async () => {
          if (errors.length) throw new Error(errors.join("\n"));
          const state = await evaluate(`({
            url: location.href,
            ready: document.body?.dataset.assetReady === "true",
            error: document.getElementById("error")?.textContent || ""
          })`);
          if (state.url !== url) return false;
          if (state.error) throw new Error(state.error);
          return state.ready;
        }, url);
        const shot = await send("Page.captureScreenshot", { format: "png", fromSurface: true });
        tiles.push({ image: "data:image/png;base64," + shot.data, label: asset + " / seed " + seed + " / " + light });
      }
    }
  }

  await send("Page.navigate", { url: base + "/__contact_sheet" });
  await until(() => evaluate(`location.pathname === "/__contact_sheet" && document.readyState === "complete"`), "the contact sheet page");

  await evaluate(`(async () => {
    const tiles = ${JSON.stringify(tiles)};
    const labelHeight = 36;
    const canvas = document.createElement("canvas");
    canvas.width = ${width * seeds.length};
    canvas.height = ${(height + 36) * lights.length * assets.length};
    const ctx = canvas.getContext("2d");
    ctx.fillStyle = "#111318";
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    for (let i = 0; i < tiles.length; i++) {
      const image = new Image();
      image.src = tiles[i].image;
      await image.decode();
      const x = (i % ${seeds.length}) * ${width};
      const y = Math.floor(i / ${seeds.length}) * (${height} + labelHeight);
      ctx.drawImage(image, x, y);
      ctx.fillStyle = "#ffffff";
      ctx.font = "20px sans-serif";
      ctx.textBaseline = "middle";
      ctx.fillText(tiles[i].label, x + 12, y + ${height} + labelHeight / 2);
    }
    window.sheet = canvas.toDataURL("image/png");
  })()`);
  const data = await evaluate("window.sheet");
  await writeFile(output, Buffer.from(data.split(",")[1], "base64"));
  console.log("Wrote " + output + " (" + tiles.length + " tiles)");
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
} finally {
  clearTimeout(watchdog);
  if (socket) socket.close();
  if (browser && browser.exitCode === null && browser.pid) {
    const exited = new Promise((ok) => browser.once("exit", ok));
    browser.kill();
    const force = setTimeout(() => browser.kill("SIGKILL"), 3000);
    await exited;
    clearTimeout(force);
  }
  server.close();
  server.closeAllConnections();
  if (profile) await rm(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 });
}
