// Builds a contact sheet of the assets for four seeds, at dusk and in neutral white light.
import { createServer } from "node:http";
import { playerStrips } from "./player_sheet.mjs";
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
const assets = ["stress", "gait", "brenna-quaternius", "brenna-phone", "player-quaternius"].includes(process.argv[2]) ? [] : process.argv[2] ? [process.argv[2]] : ["inn", "fire", "stone", "wood", "brenna"];
const validAssets = ["inn", "fire", "stone", "wood", "brenna", "brenna-talk", "south-wall", "bar", "camera-0", "camera-90", "camera-180", "camera-270", "stress", "stress-under", "gait", "brenna-quaternius", "brenna-phone", "player-quaternius"];
if (process.argv[2] && !validAssets.includes(process.argv[2])) {
  console.error(`Usage: node tools/contact_sheet.mjs [asset]. Valid names: ${validAssets.join(", ")}`);
  process.exit(1);
}
const seeds = [1, 2, 3, 4];
// Each asset uses an existing seed at the edge of its range for shapes, texture, offsets or blinking.
const extremeSeeds = new Map([
  ["inn", 162],
  ["fire", 720],
  ["stone", 233],
  ["wood", 2711],
  ["brenna", 31],
]);
const extremeFor = (asset) => extremeSeeds.get(asset);
// Brenna keeps a fully open view and a half-closed blink (17). Her extreme seed closes her eyes.
const seedsFor = (asset) => {
  const extreme = extremeFor(asset);
  if (extreme === undefined) return seeds;
  return asset === "brenna" ? [1, 2, 17, extreme] : [...seeds.slice(0, 3), extreme];
};
const lights = ["dusk", "neutral"];
let mainWasm = false;
let mainWasmPath = process.argv[3];
if (!process.argv[2] && process.env.MAIN_CLIENT_WASM) mainWasmPath = process.env.MAIN_CLIENT_WASM;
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
  const found = candidates.find((file) => existsSync(file));
  if (!found) throw new Error("Install Chrome or Chromium, or set CHROME_BIN to the browser file.");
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
    // The local preview has no live talk server. A null token keeps the game offline.
    if (pathname === "/3d/token") {
      res.writeHead(200, { "Content-Type": "application/json" });
      res.end(JSON.stringify({ token: null }));
      return;
    }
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
    const data = await readFile(mainWasm && pathname === "/client.wasm" ? resolve(mainWasmPath) : file);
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
let collectConsole = false;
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
  console.error("The contact sheet took more than ten minutes.");
  if (browser) browser.kill("SIGKILL");
  process.exit(1);
}, 600000);

try {
  if (!existsSync(join(web, "client.wasm"))) throw new Error("Run ./build.sh first.");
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
    } else if (collectConsole && message.method === "Runtime.consoleAPICalled" &&
               ["error", "assert"].includes(message.params.type)) {
      errors.push(message.params.args.map((a) => a.value ?? a.description ?? JSON.stringify(a)).join(" "));
    } else if (collectConsole && message.method === "Log.entryAdded" && message.params.entry.level === "error") {
      const entry = message.params.entry;
      errors.push(entry.text + (entry.url ? " (" + entry.url + ")" : ""));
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

  let lookSheet = null;
  lookTest: {
  if (!process.argv[2] || process.argv[2] === "brenna-quaternius" || process.argv[2] === "brenna-phone") {
    let captureNumber = 0;
    async function open(query) {
      query.capture = String(++captureNumber);
      const url = base + "/?" + new URLSearchParams(query);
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
    }

    if (process.argv[2] === "brenna-phone") {
      await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
      await open({ asset: "brenna-talk", seed: "1", light: "dusk" });
      const shot = await send("Page.captureScreenshot", { format: "png", fromSurface: true });
      await writeFile(output, Buffer.from(shot.data, "base64"));
      console.log("Wrote " + output + " (390 x 844)");
      break lookTest;
    }

    const rows = [];
    const views = [
      { view: "front", title: "Front view" },
      { view: "side", title: "Side view" },
      { view: "play", title: "Play camera" },
    ];
    const poses = [
      { change: 14, phase: 0, label: "Standing" },
      { change: 0, phase: 0.0, label: "Mid-walk 1" },
      { change: 0, phase: 0.25, label: "Mid-walk 2" },
      { change: 0, phase: 0.5, label: "Mid-walk 3" },
    ];
    async function capture(view, look, selected, light = "neutral") {
      mainWasm = look === "original" && Boolean(mainWasmPath);
      const query = { asset: "gait", seed: "1", light, view, character: "brenna", change: String(selected[0].change) };
      if (look === "rigid" || (look === "original" && !mainWasm)) query.look = look;
      await open(query);
      const frames = [];
      for (const pose of selected) {
        const frame = await evaluate("window.clientDebug.gait(" + JSON.stringify(view) + ", " + pose.phase + ", " + pose.change + ")");
        frames.push({ ...frame, label: pose.label });
      }
      mainWasm = false;
      return frames;
    }
    const originalName = mainWasmPath ? "Brenna from main" : "Original Brenna";
    const captured = {};
    // Main shows a standing Brenna at the end of stopping.
    const comparison = [
      mainWasmPath ? { change: 2, phase: 1, label: "Standing" } : poses[0],
      poses[2],
    ];
    for (const { view, title } of views) {
      captured[view] = {
        current: await capture(view, "current", poses),
        original: await capture(view, "original", comparison),
      };
    }
    for (const { view, title } of [views[2], views[0], views[1]]) {
      const { current, original } = captured[view];
      const named = (frame, name) => ({ ...frame, label: name + " / " + frame.label });
      rows.push({
        title: "Side by side / " + title,
        frames: [
          named(original[0], originalName), named(current[0], "Quaternius"),
          named(original[1], originalName), named(current[2], "Quaternius"),
        ],
      });
    }
    const face = [{ change: 14, phase: 0, label: "Face" }];
    const faces = [];
    for (const [look, light, label] of [
      ["original", "neutral", originalName + " / neutral"],
      ["current", "neutral", "Quaternius / neutral"],
      ["original", "dusk", originalName + " / dusk"],
      ["current", "dusk", "Quaternius / dusk"],
    ]) {
      const [frame] = await capture("front", look, face, light);
      faces.push({ ...frame, label, original: look === "original" });
    }
    rows.push({ title: "Face / neutral light and dusk", frames: faces });
    for (const { view, title } of [views[2], views[0], views[1]]) {
      rows.push({ title: "Brenna-Quaternius / " + title, frames: captured[view].current });
    }
    rows.push({ title: "Talk / front view", frames: await capture("front", "current", [{ change: 11, phase: 0.4, label: "Idle_Talking_Loop" }]) });
    const rigid = await capture("front", "rigid", [{ change: 0, phase: 0.25, label: "Skinning off" }]);
    const close = await capture("side", "rigid", [{ change: 0, phase: 0.25, label: "Skinning off / side" }]);
    rows.push({
      title: "Disabled-rule check / each triangle follows one bone",
      frames: [
        { ...captured.front.current[2], label: "Skinning on" },
        rigid[0],
        { ...captured.side.current[2], label: "Skinning on / side" },
        close[0],
      ],
    });

    rows.splice(3, 0, rows.pop());
    if (!process.argv[2]) {
      // The full sheet shows the comparisons and keeps its front and side walking strips below.
      const essential = rows.filter((row) =>
        !row.title.startsWith("Talk /") &&
        row.title !== "Brenna-Quaternius / Front view" &&
        row.title !== "Brenna-Quaternius / Side view");
      rows.splice(0, rows.length, ...essential);
    }

    await send("Page.navigate", { url: base + "/__contact_sheet" });
    await until(() => evaluate(`location.pathname === "/__contact_sheet" && document.readyState === "complete"`), "the contact sheet page");
    const renderer = async (rows) => {
      const fw = 400;
      const fh = 420;
      const top = 40;
      const bottom = 36;
      const canvas = document.createElement("canvas");
      canvas.width = fw * 4;
      canvas.height = rows.length * (top + fh + bottom);
      const ctx = canvas.getContext("2d");
      ctx.fillStyle = "#111318";
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      const result = [];
      for (let r = 0; r < rows.length; r++) {
        const row = rows[r];
        const y = r * (top + fh + bottom);
        ctx.fillStyle = "#223044";
        ctx.fillRect(0, y, canvas.width, top);
        ctx.fillStyle = "#ffffff";
        ctx.font = "bold 23px sans-serif";
        ctx.textBaseline = "middle";
        ctx.fillText(row.title, 12, y + top / 2);
        for (let i = 0; i < row.frames.length; i++) {
          const frame = row.frames[i];
          const image = new Image();
          image.src = frame.image;
          await image.decode();
          const x = i * fw;
          // The play camera is farther away: enlarge the same area around each character.
          const face = row.title.startsWith("Face /");
          const sw = face ? 120 : row.title.includes("Play camera") ? 290 : row.title.startsWith("Disabled-rule") ? 210 : 384;
          const sh = sw * fh / fw;
          const centreX = (frame.data[2] + frame.data[5]) * 0.5 * frame.width;
          const feetY = (frame.data[1]) * frame.height;
          // In the front review, the original Brenna holds her head behind the centre of her feet.
          const sx = centreX - sw / 2 - (face && frame.original ? 46 : 0);
          const sy = feetY - sh * (face ? 2.98 : row.title.startsWith('Disabled-rule') ? 1.55 : 0.90);
          ctx.save();
          ctx.beginPath();
          ctx.rect(x, y + top, fw - 1, fh);
          ctx.clip();
          ctx.fillStyle = "#8c8c8c";
          ctx.fillRect(x, y + top, fw - 1, fh);
          ctx.drawImage(image, sx, sy, sw, sh, x, y + top, fw, fh);
          ctx.restore();
          ctx.fillStyle = "#ffffff";
          ctx.font = "19px sans-serif";
          ctx.fillText(frame.label, x + 10, y + top + fh + bottom / 2);
        }
      }
      result.push(canvas.toDataURL("image/png"));
      return result[0];
    };
    const data = await evaluate("(" + renderer.toString() + ")(" + JSON.stringify(rows) + ")");
    if (!process.argv[2]) {
      lookSheet = data;
    } else {
      await writeFile(output, Buffer.from(data.split(",")[1], "base64"));
      console.log("Wrote " + output + " (" + rows.length + " Brenna-Quaternius strips)");
      break lookTest;
    }
  }
  const tiles = [];
  const shots = [];
  for (const asset of assets) {
    for (const light of lights) {
      for (const seed of seedsFor(asset)) shots.push({ asset, light, seed });
    }
  }
  if (!process.argv[2] || process.argv[2] === "inn") {
    shots.push({ asset: "south-wall", light: "dusk", seed: 1 });
    shots.push({ asset: "bar", light: "dusk", seed: 1 });
  }
  if (!process.argv[2] || process.argv[2] === "inn") {
    for (const light of lights) {
      for (const angle of [0, 90, 180, 270]) shots.push({ asset: "camera-" + angle, light, seed: 1 });
    }
  }
  if (!process.argv[2]) shots.push({ asset: "brenna-talk", light: "dusk", seed: 1 });
  if (!process.argv[2] || process.argv[2] === "stress") {
    shots.push({ asset: "stress", light: "dusk", seed: 1 });
    shots.push({ asset: "stress-under", light: "neutral", seed: 1 });
  }
  for (const { asset, light, seed } of shots) {
    const query = { asset, seed: String(seed), light };
    const url = base + "/?" + new URLSearchParams(query);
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
    const extreme = seed === extremeFor(asset) ? " (extreme)" : "";
    const names = new Map([
      ["south-wall", "character beside the low south wall"],
      ["bar", "character behind the bar"],
      ["brenna-talk", "play view / middle zoom / Brenna talking behind the bar"],
      ["stress", "stress scene / normal camera"],
      ["stress-under", "stress scene / under the trees"],
    ]);
    const name = names.get(asset) ?? (asset.startsWith("camera-")
      ? "play view / middle zoom / " + asset.slice(7) + "°"
      : asset);
    tiles.push({ image: "data:image/png;base64," + shot.data, label: name + " / seed " + seed + extreme + " / " + light });
  }

  // Strips of eight frames: full strides, then the player starting and stopping.
  const gait = [];
  if (!process.argv[2] || process.argv[2] === "gait") {
    const onlyBrenna = process.argv[2] === "gait" && process.argv[3] === "brenna";
    const strips = [
      { view: "side", title: "Side view, close", brenna: onlyBrenna },
      { view: "front", title: "Front view, close", brenna: onlyBrenna },
      { view: "play", title: "Play camera, middle zoom", brenna: onlyBrenna },
    ];
    if (!onlyBrenna) {
      strips.push(
        { view: "side", title: "Side view, close", brenna: true },
        { view: "front", title: "Front view, close", brenna: true },
        { view: "side", title: "Starting, side view", brenna: false, change: 1 },
        { view: "side", title: "Stopping, side view", brenna: false, change: 2 },
        { view: "side", title: "Slow walk 91_10, side view", brenna: false, change: 4 },
        { view: "side", title: "Run 139_10, side view", brenna: false, change: 5 },
        { view: "play", title: "Run 139_10, play camera, middle zoom", brenna: false, change: 5 },
        { view: "side", title: "Woman walk 144_33, side view", brenna: true, change: 6 },
        { view: "front", title: "Turning in place 90 degrees, front view", brenna: false, change: 3 },
        { view: "side", title: "Sit 143_18 on inn chair, side view", brenna: false, change: 7, seconds: 2.50 },
        { view: "side", title: "Sit 143_18 on inn chair, side view", brenna: false, change: 13, seconds: 2.50 },
        { view: "play", title: "Sit 143_18 on inn chair, play camera", brenna: false, change: 7, seconds: 2.50 },
        { view: "play", title: "Sit 143_18 on inn chair, play camera", brenna: false, change: 13, seconds: 2.50 },
        { view: "side", title: "Serve 80_27, side view", brenna: false, change: 10, seconds: 2.60 },
        { view: "play", title: "Serve 80_27, play camera", brenna: false, change: 10, seconds: 2.60 },
        { view: "side", title: "Talk 18_08 (explain), side view", brenna: true, change: 11, seconds: 1.47 },
        { view: "play", title: "Talk 18_08 (explain), play camera", brenna: true, change: 11, seconds: 1.47 },
      );
    }
    for (const { view, title, brenna, change = 0, seconds = 0 } of strips) {
      const query = { asset: "gait", seed: "1", light: "neutral", view, change: String(change) };
      if (brenna) query.character = "brenna";
      const url = base + "/?" + new URLSearchParams(query);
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
      const frames = [];
      for (let i = 0; i < 8; i++) {
        const transition = change >= 1 && change <= 3;
        const actionClip = change >= 7;
        const phase = transition || actionClip ? i / 7 : i / 8;
        const frame = await evaluate("window.clientDebug.gait(" + JSON.stringify(view) + ", " + phase + ", " + change + ")");
        if (transition) frame.label = (phase * (change === 2 ? 0.50 : change === 3 ? 0.30 : 0.35)).toFixed(2) + " s";
        else if (actionClip && seconds > 0) frame.label = (phase * seconds).toFixed(2) + " s";
        frames.push(frame);
      }
      gait.push({ title, frames });
    }
  }

  if (!process.argv[2] || process.argv[2] === "player-quaternius") {
    const fromMain = process.argv[2] === "player-quaternius" ? Boolean(process.argv[3]) : Boolean(process.env.MAIN_CLIENT_WASM);
    const player = await playerStrips({ base, send, evaluate, until, errors, useMain: (on) => { mainWasm = on; }, fromMain });
    gait.unshift(...player);
  }

  if (!process.argv[2]) {
    collectConsole = true;
    await send("Log.enable");

    // Preserve the drawing buffer so that the checks can read the game canvas.
    await send("Page.addScriptToEvaluateOnNewDocument", { source: `(() => {
      const getContext = HTMLCanvasElement.prototype.getContext;
      HTMLCanvasElement.prototype.getContext = function(type, options) {
        return getContext.call(this, type, type === "webgl2" ? { ...options, preserveDrawingBuffer: true } : options);
      };
    })()` });

    async function openGame(query) {
      const url = base + "/" + query;
      await send("Page.navigate", { url });
      await until(async () => {
        if (errors.length) throw new Error(errors.join("\n"));
        const state = await evaluate(`({
          url: location.href,
          frames: window.clientStats?.frames || 0,
          error: document.getElementById("error")?.textContent || ""
        })`);
        if (state.url !== url) return false;
        if (state.error) throw new Error(state.error);
        return state.frames >= 2;
      }, url);
    }

    // This floor area receives the hearth's flickering light and excludes characters.
    async function hearthFrames() {
      const result = await evaluate(`(async () => {
        const canvas = document.getElementById("view");
        const copy = document.createElement("canvas");
        copy.width = canvas.width;
        copy.height = canvas.height;
        const ctx = copy.getContext("2d");
        const read = () => {
          ctx.drawImage(canvas, 0, 0);
          return ctx.getImageData(300, 250, 60, 40).data;
        };
        const first = read();
        const start = window.clientStats.frames;
        await new Promise((ok) => setTimeout(ok, 700));
        const end = performance.now() + 10000;
        while (window.clientStats.frames < start + 2 && performance.now() < end) {
          await new Promise((ok) => setTimeout(ok, 50));
        }
        if (window.clientStats.frames < start + 2) throw new Error("The game stopped drawing frames.");
        const second = read();
        let changed = 0;
        for (let i = 0; i < first.length; i += 4) {
          if (first[i] !== second[i] || first[i + 1] !== second[i + 1] ||
              first[i + 2] !== second[i + 2] || first[i + 3] !== second[i + 3]) changed++;
        }
        const all = ctx.getImageData(0, 0, copy.width, copy.height).data;
        let nonblack = 0;
        const colours = new Set();
        for (let i = 0; i < all.length; i += 4) {
          if (all[i] !== 0 || all[i + 1] !== 0 || all[i + 2] !== 0) nonblack++;
          colours.add((all[i] << 16) | (all[i + 1] << 8) | all[i + 2]);
        }
        const gl = canvas.getContext("webgl2");
        return { changed, nonblack, colours: colours.size, glError: gl.getError(), lost: gl.isContextLost() };
      })()`);
      if (result.nonblack === 0 || result.colours < 20) throw new Error("The inn image is black or empty.");
      if (result.glError !== 0 || result.lost) throw new Error("WebGL error: " + result.glError);
      if (errors.length) throw new Error(errors.join("\n"));
      return result;
    }

    await openGame("?freeze=1");
    const frozen = await hearthFrames();
    if (frozen.changed !== 0) {
      throw new Error("The frozen fire changed " + frozen.changed + " pixels between two frames.");
    }
    console.log("Frozen fire: two frames have identical pixels.");

    await send("Page.addScriptToEvaluateOnNewDocument", { source: `(() => {
      window.floatRequests = 0;
      window.floatTextures = 0;
      const proto = WebGL2RenderingContext.prototype;
      const getExtension = proto.getExtension;
      proto.getExtension = function(name) {
        if (name === "EXT_color_buffer_float") {
          window.floatRequests++;
          return null;
        }
        return getExtension.call(this, name);
      };
      const texStorage2D = proto.texStorage2D;
      proto.texStorage2D = function(...args) {
        if (args[2] === this.RGBA16F) window.floatTextures++;
        return texStorage2D.apply(this, args);
      };
    })()` });

    await openGame("");
    const fallback = await hearthFrames();
    const floatState = await evaluate("({ requests: window.floatRequests, textures: window.floatTextures })");
    if (!floatState.requests || floatState.textures) {
      throw new Error("The game did not use the fallback without EXT_color_buffer_float.");
    }
    // Moving fire confirms that the compared area contains the fire.
    if (fallback.changed === 0) throw new Error("The moving fire did not change between two frames.");
    console.log("Fallback without EXT_color_buffer_float: the inn draws a visible image with no errors.");
    collectConsole = false;
    await send("Log.disable");
  }

  const moodboard = "data:image/png;base64," + (await readFile(join(root, "docs", "art", "moodboard.png"))).toString("base64");
  const vision = await readFile(join(root, "docs", "vision.md"), "utf8");
  const paletteSection = vision.split(/^### Palette\s*$/m)[1]?.split(/^#{1,3} /m)[0] ?? "";
  const palette = [...paletteSection.matchAll(/^\|\s*([^|]+?)\s*\|\s*`(#[0-9a-fA-F]{6})`\s*\|\s*$/gm)]
    .map((match) => ({ name: match[1], colour: match[2] }));
  if (palette.length === 0) throw new Error("The palette table in docs/vision.md is missing or empty.");
  await send("Page.navigate", { url: base + "/__contact_sheet" });
  await until(() => evaluate(`location.pathname === "/__contact_sheet" && document.readyState === "complete"`), "the contact sheet page");

  await evaluate(`(async () => {
    const tiles = ${JSON.stringify(tiles)};
    const gait = ${JSON.stringify(gait)};
    const gaitOnly = ${process.argv[2] === "gait" || process.argv[2] === "player-quaternius"};
    const labelHeight = 36;
    const referenceHeight = 460;
    const tilesBottom = referenceHeight + ${(height + 36) * Math.ceil(tiles.length / seeds.length)};
    const gaitTop = gaitOnly ? 0 : tilesBottom;
    const canvas = document.createElement("canvas");
    canvas.width = ${width * seeds.length};
    canvas.height = gaitTop + gait.length * (40 + 400 + 36);
    const ctx = canvas.getContext("2d");

    async function drawGait(ctx, canvasWidth, top) {
      const fw = canvasWidth / 8;
      const fh = 400;
      const rowHeight = 40 + fh + 36;
      for (let row = 0; row < gait.length; row++) {
        const strip = gait[row];
        const y = top + row * rowHeight;
        const first = strip.frames[0];
        const character = first.name + ", " + first.data[8].toFixed(2) + " m";
        ctx.fillStyle = "#223044";
        ctx.fillRect(0, y, canvasWidth, 40);
        ctx.fillStyle = "#ffffff";
        ctx.font = "bold 24px sans-serif";
        ctx.textBaseline = "middle";
        ctx.fillText(strip.title + " / " + character, 12, y + 20);
        ctx.font = "20px sans-serif";
        ctx.fillStyle = "#4de8ff";
        ctx.fillText("L: left foot on ground", canvasWidth - 510, y + 20);
        ctx.fillStyle = "#ffb000";
        ctx.fillText("R: right foot on ground", canvasWidth - 270, y + 20);
        for (let i = 0; i < strip.frames.length; i++) {
          const frame = strip.frames[i];
          const image = new Image();
          image.src = frame.image;
          await image.decode();
          const x = i * fw;
          // Crop a wide capture to the shape of a strip frame, around the character.
          const sw = strip.comparison ? (strip.comparison === "play" ? 230 : 340) : Math.min(frame.width, frame.height * fw / fh);
          const sh = sw * fh / fw;
          const same = frame.width / frame.height === fw / fh;
          const sx = strip.comparison ? (frame.data[2] + frame.data[5]) * 0.5 * frame.width - sw / 2 : same ? 0 : Math.max(0, Math.min(frame.width - sw, frame.data[0] * frame.width - sw / 2));
          const sy = strip.comparison ? frame.data[1] * frame.height - sh * 0.85 : same ? 0 : Math.max(0, Math.min(frame.height - sh, frame.data[1] * frame.height - sh * 0.62));
          const topImage = y + 40;
          const px = (u) => x + (u * frame.width - sx) / sw * fw;
          const py = (v) => topImage + (v * frame.height - sy) / sh * fh;
          ctx.save();
          ctx.beginPath();
          ctx.rect(x, topImage, fw - 1, fh);
          ctx.clip();
          ctx.drawImage(image, sx, sy, sw, sh, x, topImage, fw, fh);
          ctx.strokeStyle = "#2a2016";
          ctx.lineWidth = 2;
          ctx.beginPath();
          ctx.moveTo(x, py(frame.data[1]));
          ctx.lineTo(x + fw, py(frame.data[1]));
          ctx.stroke();
          for (const [offset, colour, letter, side] of [[2, "#4de8ff", "L", -1], [5, "#ffb000", "R", 1]]) {
            if (frame.data[offset + 2] !== 1) continue;
            const mx = px(frame.data[offset]);
            const my = py(frame.data[offset + 1]);
            // Left and right marks sit on separate levels below the ground, so both stay visible.
            const depth = side < 0 ? 16 : 38;
            ctx.strokeStyle = colour;
            ctx.fillStyle = colour;
            ctx.lineWidth = 3;
            ctx.beginPath();
            ctx.moveTo(mx, my);
            ctx.lineTo(mx, my + depth);
            ctx.stroke();
            ctx.beginPath();
            ctx.ellipse(mx, my, 9, 4, 0, 0, Math.PI * 2);
            ctx.fill();
            ctx.font = "bold 16px sans-serif";
            ctx.textBaseline = "middle";
            ctx.fillStyle = "#2a2016";
            ctx.fillText(letter, side < 0 ? mx - 18 : mx + 7, my + depth);
          }
          ctx.restore();
          ctx.fillStyle = "#ffffff";
          ctx.font = "20px sans-serif";
          ctx.textBaseline = "middle";
          ctx.fillText(strip.comparison ? frame.label : character + " / " + (frame.label ?? "Frame " + (i + 1)), x + 12, topImage + fh + 18);
        }
      }
    }

    ctx.fillStyle = "#111318";
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    if (gaitOnly) {
      await drawGait(ctx, canvas.width, 0);
      window.sheet = canvas.toDataURL("image/png");
      return;
    }
    // The reference occupies its own strip above the asset tiles.
    const mood = new Image();
    mood.src = ${JSON.stringify(moodboard)};
    await mood.decode();
    const sx = mood.width / 1600;
    const sy = mood.height / 1000;
    const drawMood = (x, y, w, h, dx, dy, dw, dh) =>
      ctx.drawImage(mood, x * sx, y * sy, w * sx, h * sy, dx, dy, dw, dh);
    ctx.fillStyle = "#16120f";
    ctx.fillRect(0, 0, canvas.width, referenceHeight);
    ctx.fillStyle = "#efe4c9";
    ctx.font = "bold 24px sans-serif";
    ctx.textBaseline = "middle";
    ctx.fillText("Mood board", 16, 26);

    const panels = [
      [35, 130, 695, 375],
      [748, 130, 815, 375],
      [35, 540, 368, 285],
      [418, 540, 368, 285],
      [805, 540, 368, 285],
      [1191, 540, 372, 285],
    ];
    const gap = 12;
    const totalAspect = panels.reduce((sum, panel) => sum + panel[2] / panel[3], 0);
    const scale = (canvas.width - 32 - gap * (panels.length - 1)) / totalAspect;
    let left = 16;
    for (const [x, y, w, h] of panels) {
      const dw = scale * w / h;
      drawMood(x, y, w, h, left, 46, dw, scale);
      left += dw + gap;
    }

    const paletteTop = 46 + scale + 16;
    const palette = ${JSON.stringify(palette)};
    const paletteWidth = (canvas.width - 32) / palette.length;
    for (let i = 0; i < palette.length; i++) {
      const { name, colour } = palette[i];
      const x = 16 + i * paletteWidth;
      ctx.fillStyle = colour;
      ctx.fillRect(x, paletteTop, paletteWidth - 10, 48);
      ctx.strokeStyle = "#8c8178";
      ctx.lineWidth = 1;
      ctx.strokeRect(x, paletteTop, paletteWidth - 10, 48);
      ctx.fillStyle = "#efe4c9";
      ctx.font = "20px sans-serif";
      ctx.fillText(name, x, paletteTop + 66);
      ctx.fillText(colour, x, paletteTop + 90);
    }
    for (let i = 0; i < tiles.length; i++) {
      const image = new Image();
      image.src = tiles[i].image;
      await image.decode();
      const x = (i % ${seeds.length}) * ${width};
      const y = referenceHeight + Math.floor(i / ${seeds.length}) * (${height} + labelHeight);
      ctx.drawImage(image, x, y);
      ctx.fillStyle = "#ffffff";
      ctx.font = "20px sans-serif";
      ctx.textBaseline = "middle";
      ctx.fillText(tiles[i].label, x + 12, y + ${height} + labelHeight / 2);
    }
    await drawGait(ctx, canvas.width, gaitTop);
    window.sheet = canvas.toDataURL("image/png");
  })()`);
  let data = await evaluate("window.sheet");
  if (lookSheet) {
    const combine = async (sources) => {
      const images = await Promise.all(sources.map(async (src) => {
        const image = new Image();
        image.src = src;
        await image.decode();
        return image;
      }));
      const [look, full] = images;
      const top = Math.round(look.height * full.width / look.width);
      const canvas = document.createElement("canvas");
      canvas.width = full.width;
      canvas.height = top + full.height;
      const ctx = canvas.getContext("2d");
      ctx.drawImage(look, 0, 0, full.width, top);
      ctx.drawImage(full, 0, top);
      return canvas.toDataURL("image/png");
    };
    data = await evaluate("(" + combine.toString() + ")(" + JSON.stringify([lookSheet, data]) + ")");
  }
  await writeFile(output, Buffer.from(data.split(",")[1], "base64"));
  console.log("Wrote " + output + " (" + tiles.length + " tiles" + (gait.length ? ", " + gait.length + " gait strips" : "") + ")");
  }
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
