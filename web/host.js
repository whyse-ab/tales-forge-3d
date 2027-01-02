import { Socket } from "./phoenix.js";
import { gpuTimer, passes } from "./gpu_timer.js";

// Connects the Blood WebAssembly build to the browser: WebGL2, keys, taps and the scroll.
const params = new URLSearchParams(location.search);
// Later assets add their review drawing function here.
const reviewView = (view) => (exports, game, seed, light) =>
  exports.review(game, seed, light === "neutral" ? 1 : 0, view);
const assets = new Map([
  ["inn", reviewView(0)],
  ["fire", reviewView(1)],
  ["stone", reviewView(2)],
  ["wood", reviewView(3)],
  ["brenna", reviewView(4)],
  ["south-wall", reviewView(5)],
  ["bar", reviewView(6)],
  ...[0, 1, 2, 3].map((quarter) => ["camera-" + quarter * 90, reviewView(7 + quarter)]),
  ["stress", reviewView(11)],
  ["brenna-talk", reviewView(16)],
  ["stress-under", reviewView(12)],
]);
const stressReview = ["stress", "stress-under"].includes(params.get("asset"));
const stress = params.get("scene") === "stress" || stressReview;

function numberParam(name, fallback, pattern, min, max) {
  const raw = params.get(name);
  if (raw === null || !pattern.test(raw)) return fallback;
  return Math.min(max, Math.max(min, Number(raw)));
}
const treeCount = numberParam("trees", 30, /^\d+$/, 0, 120);
const leafDensity = numberParam("leaves", 1, /^(\d+(\.\d*)?|\.\d+)$/, 0, 8);
const shadowsOn = params.get("shadows") !== "0";
const charactersParam = params.get("characters") ?? "50";
const assetName = params.get("asset");
const seedText = params.get("seed") ?? "";
const seed = Number(seedText);
// The stress seed from the URL, or 1 when the URL has no valid u32 seed.
function validStressSeed() {
  return /^\d+$/.test(seedText) && seed <= 4294967295 ? seed : 1;
}
const gaitViews = new Map([["side", 13], ["front", 14], ["play", 15]]);
let gaitFrame = {
  view: gaitViews.get(params.get("view") ?? "side") ?? 13,
  phase: numberParam("phase", 0, /^(\d+(\.\d*)?|\.\d+)$/, 0, 1),
  brenna: params.get("character") === "brenna",
  change: numberParam("change", 0, /^\d+$/, 0, 13),
};
assets.set("gait", (exports, game, seed, light) => {
  exports.gait(game, gaitFrame.phase, gaitFrame.brenna ? 1 : 0, gaitFrame.change ?? 0);
  exports.review(game, seed, light === "neutral" ? 1 : 0, gaitFrame.view);
});

const light = params.get("light") ?? "dusk";
const knownLight = light === "dusk" || light === "neutral";
const review = knownLight && /^\d+$/.test(seedText) && seed <= 4294967295 ? assets.get(assetName) : null;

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

// Blood 0.0.27 and later retire a wasm instance after a trap, so the game cannot continue.
window.addEventListener("error", () => fail("The game stopped. Reload the page."));

if (!gl) fail("This browser has no WebGL2.");

let e = null;
let characterCount = 50;
let characterStatus = 0;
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

// Targets: 0 = the canvas, 1 = the HDR scene, 2 and 3 = the two quarter-size glow passes.
let hdrSupported = !!gl && !!gl.getExtension("EXT_color_buffer_float");
let hdrTargets = [];
let hdrActive = false;
let hdrWidth = 0;
let hdrHeight = 0;

function unbindTextures() {
  for (const unit of [0, 1]) {
    gl.activeTexture(gl.TEXTURE0 + unit);
    gl.bindTexture(gl.TEXTURE_2D, null);
  }
  gl.activeTexture(gl.TEXTURE0);
}

let multisample = null;
let shadowMap = null;

// Counts the draw calls and triangles of every pass in the frame.
let drawCalls = 0;
let triangles = 0;
let gpu = null;

function countDraw(count) {
  drawCalls++;
  triangles += count / 3;
}

function releaseMultisample() {
  if (!multisample) return;
  gl.deleteFramebuffer(multisample.framebuffer);
  gl.deleteRenderbuffer(multisample.color);
  gl.deleteRenderbuffer(multisample.depth);
  multisample = null;
}

function releaseHdr() {
  releaseMultisample();
  for (const t of hdrTargets) {
    if (!t) continue;
    gl.deleteFramebuffer(t.framebuffer);
    gl.deleteTexture(t.texture);
    if (t.depth) gl.deleteRenderbuffer(t.depth);
  }
  hdrTargets = [];
}

function createTarget(w, h, withDepth) {
  const t = {
    framebuffer: gl.createFramebuffer(),
    texture: gl.createTexture(),
    depth: null,
    w,
    h,
  };
  hdrTargets.push(t);
  gl.activeTexture(gl.TEXTURE0);
  gl.bindTexture(gl.TEXTURE_2D, t.texture);
  gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA16F, w, h);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  gl.bindFramebuffer(gl.FRAMEBUFFER, t.framebuffer);
  gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t.texture, 0);
  if (withDepth && !createMultisample(w, h)) {
    gl.bindFramebuffer(gl.FRAMEBUFFER, t.framebuffer);
    t.depth = gl.createRenderbuffer();
    gl.bindRenderbuffer(gl.RENDERBUFFER, t.depth);
    gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, w, h);
    gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, t.depth);
  }
  gl.bindFramebuffer(gl.FRAMEBUFFER, t.framebuffer);
  return gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE;
}

// Keep the smooth edges of the canvas. The HDR scene can also use a single sample.
function createMultisample(w, h) {
  const available = Array.from(gl.getInternalformatParameter(gl.RENDERBUFFER, gl.RGBA16F, gl.SAMPLES) || []);
  const samples = Math.max(0, ...available.filter((n) => n <= 4));
  if (samples < 2) return false;
  multisample = {
    framebuffer: gl.createFramebuffer(),
    color: gl.createRenderbuffer(),
    depth: gl.createRenderbuffer(),
  };
  gl.bindFramebuffer(gl.FRAMEBUFFER, multisample.framebuffer);
  gl.bindRenderbuffer(gl.RENDERBUFFER, multisample.color);
  gl.renderbufferStorageMultisample(gl.RENDERBUFFER, samples, gl.RGBA16F, w, h);
  gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.RENDERBUFFER, multisample.color);
  gl.bindRenderbuffer(gl.RENDERBUFFER, multisample.depth);
  gl.renderbufferStorageMultisample(gl.RENDERBUFFER, samples, gl.DEPTH_COMPONENT24, w, h);
  gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, multisample.depth);
  if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE) return true;
  releaseMultisample();
  return false;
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
  gl_set_vec4s(p, np, nn, dp, dn) {
    if (dn === 0) return;
    const d = new Float32Array(e.memory.buffer, dp, dn).slice();
    gl.uniform4fv(gl.getUniformLocation(programs[p - 1], text(np, nn)), d);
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
  gl_draw(count) {
    if (count === 0) return;
    countDraw(count);
    gl.drawArrays(gl.TRIANGLES, 0, count);
  },
  gl_draw_range(first, count) {
    if (count === 0) return;
    countDraw(count);
    gl.drawArrays(gl.TRIANGLES, first, count);
  },
  gl_upload_indices(b, p, n) {
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, buffers[b - 1]);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint32Array(e.memory.buffer, p, n), gl.STATIC_DRAW);
  },
  gl_draw_indexed(count) {
    if (count === 0) return;
    countDraw(count);
    gl.drawElements(gl.TRIANGLES, count, gl.UNSIGNED_INT, 0);
  },
  gl_pass: (id) => gpu.pass(id),
  gl_shadow_begin(size) {
    gl.activeTexture(gl.TEXTURE3);
    gl.bindTexture(gl.TEXTURE_2D, null);
    if (!shadowMap) {
      shadowMap = { framebuffer: gl.createFramebuffer(), texture: gl.createTexture() };
      gl.bindTexture(gl.TEXTURE_2D, shadowMap.texture);
      gl.texStorage2D(gl.TEXTURE_2D, 1, gl.DEPTH_COMPONENT24, size, size);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      gl.bindTexture(gl.TEXTURE_2D, null);
      gl.bindFramebuffer(gl.FRAMEBUFFER, shadowMap.framebuffer);
      gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, shadowMap.texture, 0);
      gl.drawBuffers([gl.NONE]);
      gl.readBuffer(gl.NONE);
      if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) {
        fail("The browser could not create the shadow map.");
      }
    }
    gl.activeTexture(gl.TEXTURE0);
    gl.bindFramebuffer(gl.FRAMEBUFFER, shadowMap.framebuffer);
    gl.viewport(0, 0, size, size);
    gl.disable(gl.BLEND);
    gl.depthMask(true);
    gl.enable(gl.DEPTH_TEST);
    gl.clearDepth(1);
    gl.clear(gl.DEPTH_BUFFER_BIT);
    gl.enable(gl.POLYGON_OFFSET_FILL);
    gl.polygonOffset(1.5, 2.0);
  },
  gl_shadow_end() {
    gl.disable(gl.POLYGON_OFFSET_FILL);
    gl.activeTexture(gl.TEXTURE3);
    gl.bindTexture(gl.TEXTURE_2D, shadowMap.texture);
    gl.activeTexture(gl.TEXTURE0);
  },
  gl_shadow_texture(p, np, nn) {
    gl.uniform1i(gl.getUniformLocation(programs[p - 1], text(np, nn)), 3);
  },
  gl_begin(w, h) {
    unbindTextures();
    w = Math.max(1, w);
    h = Math.max(1, h);
    if (hdrSupported && (w !== hdrWidth || h !== hdrHeight)) {
      releaseHdr();
      hdrTargets = [null];
      const bw = Math.max(1, Math.floor(w / 4));
      const bh = Math.max(1, Math.floor(h / 4));
      const ok = createTarget(w, h, true) && createTarget(bw, bh, false) && createTarget(bw, bh, false);
      hdrWidth = w;
      hdrHeight = h;
      if (!ok) {
        releaseHdr();
        hdrSupported = false;
      }
    }
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, null);
    hdrActive = hdrSupported;
    gl.bindFramebuffer(gl.FRAMEBUFFER, hdrActive ? (multisample ? multisample.framebuffer : hdrTargets[1].framebuffer) : null);
    return hdrActive ? 1 : 0;
  },
  gl_additive(on) {
    if (on) {
      gl.enable(gl.BLEND);
      gl.depthMask(false);
      if (hdrActive) {
        // Subtract the fire's light from alpha to keep a separate mask of the fire.
        gl.blendEquationSeparate(gl.FUNC_ADD, gl.FUNC_REVERSE_SUBTRACT);
        gl.blendFuncSeparate(gl.ONE, gl.ONE, gl.ONE, gl.ONE);
      } else {
        gl.blendFuncSeparate(gl.ONE, gl.ONE, gl.ZERO, gl.ONE);
      }
    } else {
      gl.disable(gl.BLEND);
      gl.depthMask(true);
      gl.blendEquationSeparate(gl.FUNC_ADD, gl.FUNC_ADD);
    }
  },
  gl_post(target) {
    gl.disable(gl.DEPTH_TEST);
    if (target === 2 && multisample) {
      gl.bindFramebuffer(gl.READ_FRAMEBUFFER, multisample.framebuffer);
      gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, hdrTargets[1].framebuffer);
      gl.blitFramebuffer(0, 0, hdrWidth, hdrHeight, 0, 0, hdrWidth, hdrHeight, gl.COLOR_BUFFER_BIT, gl.NEAREST);
    }
    const t = hdrTargets[target];
    gl.bindFramebuffer(gl.FRAMEBUFFER, t && target < 4 ? t.framebuffer : null);
    if (t && target < 4) gl.viewport(0, 0, t.w, t.h);
    else gl.viewport(0, 0, hdrWidth, hdrHeight);
  },
  // The surface texture stays on unit 2. The glow passes use units 0 and 1.
  gl_surface_texture(p, np, nn, dp, dn) {
    const size = Math.sqrt(dn / 4);
    const texture = gl.createTexture();
    gl.activeTexture(gl.TEXTURE2);
    gl.bindTexture(gl.TEXTURE_2D, texture);
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, size, size, 0, gl.RGBA, gl.UNSIGNED_BYTE,
      new Uint8Array(e.memory.buffer, dp, dn));
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.REPEAT);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
    gl.generateMipmap(gl.TEXTURE_2D);
    gl.uniform1i(gl.getUniformLocation(programs[p - 1], text(np, nn)), 2);
    gl.activeTexture(gl.TEXTURE0);
  },
  gl_set_texture(p, np, nn, unit, source) {
    gl.activeTexture(gl.TEXTURE0 + unit);
    gl.bindTexture(gl.TEXTURE_2D, hdrTargets[source].texture);
    gl.uniform1i(gl.getUniformLocation(programs[p - 1], text(np, nn)), unit);
  },
};

const keepMoving = new URLSearchParams(location.search).get("freeze") === "1" ? 0 : 1;
const { instance } = await WebAssembly.instantiateStreaming(fetch("client.wasm"), { env }).catch(async () => {
  const bytes = await (await fetch("client.wasm")).arrayBuffer();
  return WebAssembly.instantiate(bytes, { env });
});
e = instance.exports;
if (e.__wasm_call_ctors) e.__wasm_call_ctors();
const game = e.new(keepMoving);
gpu = gpuTimer(gl);
if (stress) {
  const bytes = new TextEncoder().encode(charactersParam);
  const size = Math.max(1, bytes.length);
  const ptr = e.blood_alloc(size, 16) >>> 0;
  if (!ptr) throw new Error("The character setting needs more memory.");
  let result;
  try {
    new Uint8Array(e.memory.buffer, ptr, size).set(bytes);
    result = e.stress(game, validStressSeed(), treeCount, leafDensity, shadowsOn ? 1 : 0, ptr, bytes.length);
  } finally {
    e.blood_free(ptr, size);
  }
  characterCount = result % 256;
  characterStatus = Math.floor(result / 256);
  document.title = "Tales Forge — Stress scene";
  document.body.classList.add("stress");
  document.getElementById("scroll").hidden = true;
  document.getElementById("hint").textContent = "Q/E turn · scroll zoom · R centre";
}

function listen(target, type, handler, options) {
  if (!review) target.addEventListener(type, handler, options);
}

function resize() {
  const dpr = Math.min(devicePixelRatio || 1, 2);
  const w = Math.round(canvas.clientWidth * dpr);
  const h = Math.round(canvas.clientHeight * dpr);
  if (canvas.width !== w || canvas.height !== h) {
    canvas.width = w;
    canvas.height = h;
  }
  e.resize(game, w, h);
}
addEventListener("resize", review ? drawReview : resize);

function drawReview() {
  resize();
  review(e, game, seed, light);
  document.body.dataset.assetReady = "true";
}

const keys = new Set();
const bit = { KeyW: 1, ArrowUp: 1, KeyS: 2, ArrowDown: 2, KeyA: 4, ArrowLeft: 4, KeyD: 8, ArrowRight: 8, ShiftLeft: 16, ShiftRight: 16 };
listen(window, "keydown", (ev) => {
  if (ev.target instanceof HTMLInputElement) return;
  if (bit[ev.code]) { keys.add(bit[ev.code]); ev.preventDefault(); }
  if (ev.code === "KeyR" && !ev.ctrlKey && !ev.metaKey && !ev.altKey) e.centre(game);
  if (ev.ctrlKey || ev.metaKey || ev.altKey) return;
  if (ev.code === "KeyQ" || ev.code === "KeyE") {
    if (!ev.repeat) e.turn(game, ev.code === "KeyE" ? 1 : -1);
    ev.preventDefault();
  }
  if (ev.key === "+" || ev.code === "NumpadAdd") {
    if (!ev.repeat) e.zoom(game, 1);
    ev.preventDefault();
  } else if (ev.key === "-" || ev.key === "−" || ev.code === "NumpadSubtract") {
    if (!ev.repeat) e.zoom(game, -1);
    ev.preventDefault();
  }
});
for (const input of document.querySelectorAll("input")) {
  input.addEventListener("focus", () => keys.clear());
  input.addEventListener("keydown", (ev) => ev.stopPropagation());
}
listen(window, "keyup", (ev) => { if (bit[ev.code]) keys.delete(bit[ev.code]); });

listen(canvas, "pointerdown", (ev) => {
  if (ev.pointerType !== "touch") {
    tap(ev.clientX, ev.clientY);
    return;
  }
  // A touch walks when the finger lifts, so a pinch never starts a walk.
  touches.set(ev.pointerId, { x: ev.clientX, y: ev.clientY, startX: ev.clientX, startY: ev.clientY });
  if (touches.size === 1) {
    pinching = false;
  } else {
    pinching = true;
    pinchStart = touchDistance();
  }
});

function tap(clientX, clientY) {
  const r = canvas.getBoundingClientRect();
  const x = ((clientX - r.left) / r.width) * 2 - 1;
  const y = 1 - ((clientY - r.top) / r.height) * 2;
  e.tap(game, x, y);
}

const touches = new Map();
let pinching = false;
let pinchStart = 0;

function touchDistance() {
  const [a, b] = touches.values();
  return a && b ? Math.hypot(a.x - b.x, a.y - b.y) : 0;
}

listen(window, "pointermove", (ev) => {
  const touch = touches.get(ev.pointerId);
  if (!touch) return;
  touch.x = ev.clientX;
  touch.y = ev.clientY;
  if (touches.size !== 2 || pinchStart <= 0) return;
  const distance = touchDistance();
  if (distance <= 0) return;
  const ratio = distance / pinchStart;
  if (ratio >= 1.35 || ratio <= 1 / 1.35) {
    e.zoom(game, ratio > 1 ? 1 : -1);
    pinchStart = distance;
  }
});

function endTouch(ev) {
  const touch = touches.get(ev.pointerId);
  if (!touch) return;
  touches.delete(ev.pointerId);
  if (ev.type === "pointerup" && !pinching) tap(touch.startX, touch.startY);
  pinchStart = touchDistance();
  if (touches.size === 0) pinching = false;
}
listen(window, "pointerup", endTouch);
listen(window, "pointercancel", endTouch);
listen(document, "gesturestart", (ev) => ev.preventDefault());

// Small trackpad movements add up to one zoom step.
let wheelSum = 0;
let wheelTime = 0;
listen(canvas, "wheel", (ev) => {
  ev.preventDefault();
  let delta = ev.deltaY;
  if (ev.deltaMode === 1) delta *= 33;
  else if (ev.deltaMode === 2) delta *= 800;
  if (delta === 0) return;
  if (ev.timeStamp - wheelTime > 200 || Math.sign(delta) !== Math.sign(wheelSum)) wheelSum = 0;
  wheelTime = ev.timeStamp;
  wheelSum += delta;
  if (Math.abs(wheelSum) >= 50) {
    e.zoom(game, wheelSum < 0 ? 1 : -1);
    wheelSum = 0;
  }
}, { passive: false });

const turnBox = document.getElementById("turn");
turnBox.hidden = !!review;
document.getElementById("turn-left").addEventListener("click", () => e.turn(game, -1));
document.getElementById("turn-right").addEventListener("click", () => e.turn(game, 1));
let runToggle = false;
const runButton = document.getElementById("run-toggle");
if (runButton) {
  runButton.addEventListener("click", () => {
    runToggle = !runToggle;
    runButton.setAttribute("aria-pressed", String(runToggle));
    runButton.textContent = runToggle ? "Walk" : "Run";
  });
}

let last = performance.now();
let frames = 0;
let frameTimeSum = 0;
let fpsStart = last;
window.clientStats = { fps: 0, frames: 0, frameMs: 0, gpuMs: null };
const hint = document.getElementById("hint");
const startX = e.x(game);
const startZ = e.z(game);


// Live talk with the serving stranger over Phoenix Channels.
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
let arrivalShownUntil = 0;
let previousLine = null;
const scrollName = scroll.querySelector("b");
function readPlaceData() {
  const size = e.place_data(game, 0, 0);
  const ptr = e.blood_alloc(size, 16) >>> 0;
  if (!ptr) throw new Error("The place data needs more memory.");
  try {
    e.place_data(game, ptr, size);
    return JSON.parse(text(ptr, size));
  } finally {
    e.blood_free(ptr, size);
  }
}
const placeData = readPlaceData();
const strangerName = scrollName.textContent;
const fixtureNames = ["", ...placeData.fixtures];
let strangerCharacter = placeData.serving_stranger;

function showLine(line, note = "") {
  arrivalShownUntil = 0;
  previousLine = null;
  scrollName.textContent = strangerName;
  scrollLine.textContent = line;
  scrollNote.textContent = note;
  scrollNote.hidden = !note;
}

function setLive(on) {
  if (live === on) return;
  live = on;
  turn = null;
  e.set_live(game, on ? 1 : 0);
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
    if (e.talk_reply(game)) showLine(reply);
    return;
  }
  if (e.talk_fail(game)) {
    showLine(
      placeData.text.fallback,
      reason === "rate_limited" ? placeData.text.rate_limited : "",
    );
  }
}

function showArrival(name, line) {
  const previous = previousLine || { line: scrollLine.textContent, note: scrollNote.textContent };
  showLine(line);
  previousLine = previous;
  scrollName.textContent = name;
  arrivalShownUntil = performance.now() + 6000;
}

let endConnection = null;

function serverUnavailable() {
  if (endConnection) endConnection();
}

function sendArrival(fixture, character) {
  if (!fixture || !live || !channel) return;
  const ch = channel;
  ch.push("command", { command: "/go " + fixtureNames[fixture], character })
    .receive("ok", (data) => {
      if (!live || channel !== ch) return;
      if (data && typeof data.reply === "string") {
        showArrival(placeData.text.arrival_title, data.reply);
      }
    })
    .receive("error", (err) => {
      // The character stays where the client draws them. The client does not send the arrival again.
      if (!live || channel !== ch) return;
      if (err && err.reason === "unavailable") {
        serverUnavailable();
        return;
      }
      showArrival(placeData.text.arrival_title, "The walk to the " + fixtureNames[fixture] + " was refused.");
    })
    .receive("timeout", () => {});
}

function sendArrivals() {
  const stranger = e.take_arrival(game, 1);
  const player = e.take_arrival(game, 0);
  if (strangerCharacter) sendArrival(stranger, strangerCharacter);
  sendArrival(player, "player");
}

function receiveCommand(data) {
  if (!live || !data || typeof data.character !== "string" || typeof data.command !== "string") return;
  const encoder = new TextEncoder();
  const who = encoder.encode(data.character);
  const line = encoder.encode(data.command);
  // The first buffer holds the character, followed by the command.
  const size = who.length + line.length;
  if (!who.length || !line.length) return;
  const ptr = e.blood_alloc(size, 16) >>> 0;
  if (!ptr) return;
  try {
    const memory = new Uint8Array(e.memory.buffer, ptr, size);
    memory.set(who, 0);
    memory.set(line, who.length);
    if (e.command(game, ptr, who.length, ptr + who.length, line.length)) strangerCharacter = data.character;
  } finally {
    e.blood_free(ptr, size);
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
    endConnection = null;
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

  endConnection = () => stop();

  ch.on("command", (data) => {
    if (!stopped && channel === ch) receiveCommand(data);
  });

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
      stop(unavailable ? placeData.text.unavailable : "");
    })
    .receive("timeout", () => {
      if (!joined) stop(placeData.text.timeout);
    });
  socket.connect();
}

async function startConnection() {
  if (review || stress) return;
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
  if (!words || !live || !channel || turn || !e.near_stranger(game)) return;
  if (!e.talk_start(game)) return;
  wordsInput.value = "";
  const current = {};
  turn = current;
  const active = () => {
    if (turn !== current) return false;
    if (!e.near_stranger(game) || e.phase(game) !== 1) {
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
      if (err && err.reason === "unavailable") serverUnavailable();
    })
    .receive("timeout", () => {
      if (active()) complete(null);
    });
});

function renderChat() {
  const near = e.near_stranger(game) !== 0;
  if (turn && (!near || e.phase(game) !== 1)) turn = null;
  const show = live && near;
  if (!show && chat.contains(document.activeElement)) document.activeElement.blur();
  chat.hidden = !show;
  sendButton.disabled = turn !== null;
  document.body.classList.toggle("chatting", show);
}

startConnection();

// Keeps the last reading of each shadow mode, so the page with shadows off can show the difference.
const shadowKey = (on) => "stress-shadows-" + [validStressSeed(), treeCount, leafDensity, characterCount, on ? 1 : 0].join("-");

function shadowComparison(gpuPasses, cpu) {
  try {
    const current = { cpu, gpu: gpuPasses === null ? null : gpuPasses.scene + gpuPasses.shadow + gpuPasses.glow,
      shadow: gpuPasses === null ? null : gpuPasses.shadow };
    sessionStorage.setItem(shadowKey(shadowsOn), JSON.stringify(current));
    if (shadowsOn) return "";
    const previous = JSON.parse(sessionStorage.getItem(shadowKey(true)) || "null");
    if (!previous) return " · shadows off";
    const cpuSaved = (previous.cpu - current.cpu).toFixed(1);
    const gpuSaved = previous.gpu !== null && current.gpu !== null
      ? " · GPU shadow cost " + (previous.gpu - current.gpu).toFixed(1) + " ms" : "";
    return " · shadows off · difference from shadows on: CPU " + cpuSaved + " ms" + gpuSaved;
  } catch {
    return shadowsOn ? "" : " · shadows off";
  }
}

function frame(now) {
  if (review) {
    drawReview();
    return;
  }
  const frameStart = performance.now();
  resize();
  const dt = Math.min((now - last) / 1000, 0.1);
  last = now;
  let mask = 0;
  for (const b of keys) mask |= b;
  if (runToggle) mask |= 16;
  e.keys(game, mask);
  drawCalls = 0;
  triangles = 0;
  gpu.draw(() => e.frame(game, dt));
  if (!hint.classList.contains("faded") && (e.x(game) !== startX || e.z(game) !== startZ)) {
    hint.classList.add("faded");
  }
  sendArrivals();
  if (arrivalShownUntil && now < arrivalShownUntil) {
    scroll.style.display = "block";
  } else {
    if (arrivalShownUntil) {
      showLine(previousLine.line, previousLine.note);
    }
    scroll.style.display = e.scroll(game) ? "block" : "none";
  }
  renderChat();
  frameTimeSum += performance.now() - frameStart;
  frames++;
  window.clientStats.frames++;
  if (now - fpsStart >= 1000) {
    const avgMs = frameTimeSum / frames;
    window.clientStats.fps = Math.round((frames * 1000) / (now - fpsStart));
    window.clientStats.frameMs = avgMs;
    const gpuPasses = gpu.take();
    const gpuMs = gpuPasses === null ? null : passes.reduce((sum, name) => sum + gpuPasses[name], 0);
    window.clientStats.gpuMs = gpuMs;
    window.clientStats.gpuPasses = gpuPasses;
    window.clientStats.triangles = triangles;
    window.clientStats.drawCalls = drawCalls;
    const shadows = stress && !shadowsOn;
    const gpuText = gpuMs === null ? "GPU n/a" : "GPU " + passes.map((name) =>
      name + " " + (name === "shadow" && shadows ? "0.0" : gpuPasses[name].toFixed(1))).join(" · ") + " ms";
    let counter = window.clientStats.fps + " fps · CPU " + avgMs.toFixed(1) + " ms · " + gpuText +
      " · " + triangles + " triangles · " + drawCalls + " draw calls";
    if (stress) {
      counter += " · " + characterCount + (characterCount === 1 ? " character" : " characters");
      if (characterStatus === 1) counter += " (use a whole number from 1 to 200; showing the default 50)";
      if (characterStatus === 2) counter += " (maximum 200 characters)";
    }
    if (stress) counter += shadowComparison(gpuPasses, avgMs);
    if (fpsBox.dataset.build) counter += " · " + fpsBox.dataset.build;
    fpsBox.textContent = counter;
    frames = 0;
    frameTimeSum = 0;
    fpsStart = now;
  }
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);

window.clientDebug = {
  x: () => e.x(game),
  z: () => e.z(game),
  phase: () => e.phase(game),
  gait: (view, phase, change = 0) => {
    if (!review || assetName !== "gait") throw new Error("Open the gait review view first.");
    gaitFrame = { ...gaitFrame, view: gaitViews.get(view) ?? gaitFrame.view, phase: phase ?? gaitFrame.phase, change };
    drawReview();
    return {
      image: canvas.toDataURL("image/png"),
      width: canvas.width,
      height: canvas.height,
      data: Array.from({ length: 9 }, (_, i) => e.gait_data(game, i)),
      name: gaitFrame.brenna ? "Brenna" : "Player",
    };
  },
  drawReview: () => {
    if (!review) return 0;
    const t0 = performance.now();
    review(e, game, seed, light);
    return performance.now() - t0;
  },
};
