import { Socket } from "./phoenix.js";

// Connects the Blood WebAssembly build to the browser: WebGL2, keys, taps and the scroll.
const params = new URLSearchParams(location.search);
// Later assets add their review drawing function here.
const assets = new Map([
  ["inn", (exports, game, seed, light) => exports.inn_review(game, seed, light === "day" ? 1 : 0)],
]);
const seedText = params.get("seed") ?? "";
const seed = Number(seedText);
const light = params.get("light") === "day" ? "day" : "dusk";
const review = /^\d+$/.test(seedText) && seed <= 4294967295 ? assets.get(params.get("asset")) : null;

if (review) {
  for (const id of ["scroll", "chat", "access", "hint", "fps"]) {
    document.getElementById(id).hidden = true;
  }
}
const canvas = document.getElementById("view");
const scroll = document.getElementById("scroll");
const fpsBox = document.getElementById("fps");
const errorBox = document.getElementById("error");
const gl = canvas.getContext("webgl2", review ? { antialias: true, preserveDrawingBuffer: true } : { antialias: true });

function fail(message) {
  errorBox.style.display = "grid";
  errorBox.textContent = message;
  console.error(message);
}

if (!gl) fail("This browser has no WebGL2.");

let e = null;
const text = (p, n) => new TextDecoder().decode(new Uint8Array(e.memory.buffer, p, n));
const programs = [];
const buffers = [];
const layouts = [];

function shader(type, source) {
  const s = gl.createShader(type);
  gl.shaderSource(s, source);
  gl.compileShader(s);
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) fail(gl.getShaderInfoLog(s));
  return s;
}

const env = {
  gl_program(vp, vn, fp, fn) {
    const p = gl.createProgram();
    gl.attachShader(p, shader(gl.VERTEX_SHADER, text(vp, vn)));
    gl.attachShader(p, shader(gl.FRAGMENT_SHADER, text(fp, fn)));
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) fail(gl.getProgramInfoLog(p));
    programs.push(p);
    return programs.length;
  },
  gl_use: (p) => gl.useProgram(programs[p - 1]),
  gl_set(p, np, nn, x, y, z, w) {
    gl.uniform4f(gl.getUniformLocation(programs[p - 1], text(np, nn)), x, y, z, w);
  },
  gl_set_mat(p, np, nn, mp, mn) {
    const m = new Float32Array(e.memory.buffer, mp, mn).slice();
    gl.uniformMatrix4fv(gl.getUniformLocation(programs[p - 1], text(np, nn)), false, m);
  },
  gl_buffer() { buffers.push(gl.createBuffer()); return buffers.length; },
  gl_upload(b, p, n) {
    gl.bindBuffer(gl.ARRAY_BUFFER, buffers[b - 1]);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(e.memory.buffer, p, n), gl.DYNAMIC_DRAW);
  },
  gl_layout() { layouts.push(gl.createVertexArray()); return layouts.length; },
  gl_bind_layout: (v) => gl.bindVertexArray(layouts[v - 1]),
  gl_attr(loc, size, b, stride, offset) {
    gl.bindBuffer(gl.ARRAY_BUFFER, buffers[b - 1]);
    gl.enableVertexAttribArray(loc);
    gl.vertexAttribPointer(loc, size, gl.FLOAT, false, stride, offset);
  },
  gl_viewport: (w, h) => gl.viewport(0, 0, w, h),
  gl_clear(r, g, b) {
    gl.clearColor(r, g, b, 1);
    gl.clearDepth(1);
    gl.enable(gl.DEPTH_TEST);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
  },
  gl_draw: (count) => gl.drawArrays(gl.TRIANGLES, 0, count),
};

const keepMoving = new URLSearchParams(location.search).get("freeze") === "1" ? 0 : 1;
const { instance } = await WebAssembly.instantiateStreaming(fetch("inn.wasm"), { env }).catch(async () => {
  const bytes = await (await fetch("inn.wasm")).arrayBuffer();
  return WebAssembly.instantiate(bytes, { env });
});
e = instance.exports;
if (e.__wasm_call_ctors) e.__wasm_call_ctors();
const game = e.inn_new(keepMoving);

function listen(target, type, handler) {
  if (!review) target.addEventListener(type, handler);
}

function resize() {
  const dpr = Math.min(devicePixelRatio || 1, 2);
  const w = Math.round(canvas.clientWidth * dpr);
  const h = Math.round(canvas.clientHeight * dpr);
  if (canvas.width !== w || canvas.height !== h) {
    canvas.width = w;
    canvas.height = h;
  }
  e.inn_resize(game, w, h);
}
addEventListener("resize", review ? drawReview : resize);

function drawReview() {
  resize();
  review(e, game, seed, light);
  document.body.dataset.assetReady = "true";
}

const keys = new Set();
const bit = { KeyW: 1, ArrowUp: 1, KeyS: 2, ArrowDown: 2, KeyA: 4, ArrowLeft: 4, KeyD: 8, ArrowRight: 8 };
listen(window, "keydown", (ev) => {
  if (ev.target instanceof HTMLInputElement) return;
  if (bit[ev.code]) { keys.add(bit[ev.code]); ev.preventDefault(); }
});
for (const input of document.querySelectorAll("input")) {
  input.addEventListener("focus", () => keys.clear());
  input.addEventListener("keydown", (ev) => ev.stopPropagation());
}
listen(window, "keyup", (ev) => { if (bit[ev.code]) keys.delete(bit[ev.code]); });

listen(canvas, "pointerdown", (ev) => {
  const r = canvas.getBoundingClientRect();
  const x = ((ev.clientX - r.left) / r.width) * 2 - 1;
  const y = 1 - ((ev.clientY - r.top) / r.height) * 2;
  e.inn_tap(game, x, y);
});

let last = performance.now();
let frames = 0;
let fpsStart = last;
window.innStats = { fps: 0, frames: 0 };


// Live talk with Brenna over Phoenix Channels.
const scrollLine = scroll.querySelector("span");
const scrollNote = document.getElementById("scroll-note");
const offlineLine = scrollLine.textContent;
const chat = document.getElementById("chat");
const wordsInput = document.getElementById("chat-words");
const sendButton = document.getElementById("chat-send");
const access = document.getElementById("access");
const reviewer = document.getElementById("reviewer");
const reviewerInput = document.getElementById("reviewer-code");
const reviewerNote = document.getElementById("reviewer-note");
const codeKey = "tales-forge-reviewer-code";
let live = false;
let channel = null;
let turn = null;

function showLine(line, note = "") {
  scrollLine.textContent = line;
  scrollNote.textContent = note;
  scrollNote.hidden = !note;
}

function setLive(on) {
  if (live === on) return;
  live = on;
  turn = null;
  e.inn_set_live(game, on ? 1 : 0);
  showLine(offlineLine);
}

function saveCode(code) {
  try {
    if (code) sessionStorage.setItem(codeKey, code);
    else sessionStorage.removeItem(codeKey);
  } catch {
    // The page still works when the browser restricts storage.
  }
}

function savedCode() {
  try {
    return sessionStorage.getItem(codeKey) || "";
  } catch {
    return "";
  }
}

function complete(reply, reason) {
  turn = null;
  if (typeof reply === "string") {
    if (e.inn_talk_reply(game)) showLine(reply);
    return;
  }
  if (e.inn_talk_fail(game)) {
    showLine(
      "My mind is elsewhere for a moment, friend. Ask me again, and I will listen.",
      reason === "rate_limited" ? "Brenna needs a short rest. Come back and talk to her in a while." : "",
    );
  }
}

let connection = null;

function connect(params) {
  if (connection) return;
  const socket = new Socket("/3d/socket", { params });
  const ch = socket.channel("inn:valley", {});
  connection = socket;
  let joined = false;
  let stopped = false;

  function pause() {
    if (turn) complete(null);
    channel = null;
    setLive(false);
  }

  function stop(message = "") {
    if (stopped) return;
    stopped = true;
    ch.leave();
    socket.disconnect();
    connection = null;
    pause();
    if (params.code) {
      access.hidden = false;
      reviewerNote.textContent = message;
      if (!joined) saveCode("");
    }
  }

  function lost() {
    if (stopped) return;
    if (!joined) {
      stop(params.code ? "Check your reviewer access code and try again." : "");
      return;
    }
    pause();
  }

  socket.onError(lost);
  socket.onClose(lost);
  ch.onClose(() => stop());
  ch.onError(lost);

  ch.join()
    .receive("ok", () => {
      if (stopped) return;
      joined = true;
      channel = ch;
      access.hidden = true;
      access.open = false;
      reviewerNote.textContent = "";
      setLive(true);
    })
    .receive("error", (err) => {
      const unavailable = err && err.reason === "unavailable";
      stop(unavailable ? "Brenna is away from the bar. Enjoy the inn in offline mode." : "");
    })
    .receive("timeout", () => {
      if (!joined) stop("The connection to Brenna took a long time. Try again.");
    });
  socket.connect();
}

async function startConnection() {
  if (review) return;
  try {
    const response = await fetch("/3d/token");
    if (!response.ok) return;
    const data = await response.json();
    if (!data) return;
    if (typeof data.token === "string" && data.token) {
      connect({ token: data.token });
    } else if (data.token === null) {
      access.hidden = false;
      const code = savedCode();
      if (code) connect({ code });
    }
  } catch {
    // The GitHub Pages preview runs in offline mode.
    setLive(false);
  }
}

reviewer.addEventListener("submit", (ev) => {
  ev.preventDefault();
  const code = reviewerInput.value.trim();
  if (!code) return;
  saveCode(code);
  reviewerInput.value = "";
  reviewerInput.blur();
  connect({ code });
});

chat.addEventListener("submit", (ev) => {
  ev.preventDefault();
  const words = wordsInput.value.trim();
  if (!words || !live || !channel || turn || !e.inn_near_brenna(game)) return;
  if (!e.inn_talk_start(game)) return;
  wordsInput.value = "";
  const current = {};
  turn = current;
  const active = () => {
    if (turn !== current) return false;
    if (!e.inn_near_brenna(game) || e.inn_phase(game) !== 1) {
      turn = null;
      return false;
    }
    return true;
  };
  channel.push("say", { words }, 20000)
    .receive("ok", (data) => {
      if (active()) complete(data && typeof data.reply === "string" ? data.reply : null);
    })
    .receive("error", (err) => {
      if (active()) complete(null, err && err.reason);
    })
    .receive("timeout", () => {
      if (active()) complete(null);
    });
});

function renderChat() {
  const near = e.inn_near_brenna(game) !== 0;
  if (turn && (!near || e.inn_phase(game) !== 1)) turn = null;
  const show = live && near;
  if (!show && chat.contains(document.activeElement)) document.activeElement.blur();
  chat.hidden = !show;
  sendButton.disabled = turn !== null;
  document.body.classList.toggle("chatting", show);
}

startConnection();

function frame(now) {
  if (review) {
    drawReview();
    return;
  }
  resize();
  const dt = Math.min((now - last) / 1000, 0.1);
  last = now;
  let mask = 0;
  for (const b of keys) mask |= b;
  e.inn_keys(game, mask);
  e.inn_frame(game, dt);
  scroll.style.display = e.inn_scroll(game) ? "block" : "none";
  renderChat();
  frames++;
  window.innStats.frames++;
  if (now - fpsStart >= 1000) {
    window.innStats.fps = Math.round((frames * 1000) / (now - fpsStart));
    fpsBox.textContent = window.innStats.fps + " fps";
    frames = 0;
    fpsStart = now;
  }
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);

window.innDebug = {
  x: () => e.inn_x(game),
  z: () => e.inn_z(game),
  phase: () => e.inn_phase(game),
};
