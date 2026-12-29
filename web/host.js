// Connects the Blood WebAssembly build to the browser: WebGL2, keys, taps and the scroll.
const canvas = document.getElementById("view");
const scroll = document.getElementById("scroll");
const fpsBox = document.getElementById("fps");
const errorBox = document.getElementById("error");
const gl = canvas.getContext("webgl2", { antialias: true });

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
addEventListener("resize", resize);

const keys = new Set();
const bit = { KeyW: 1, ArrowUp: 1, KeyS: 2, ArrowDown: 2, KeyA: 4, ArrowLeft: 4, KeyD: 8, ArrowRight: 8 };
addEventListener("keydown", (ev) => { if (bit[ev.code]) { keys.add(bit[ev.code]); ev.preventDefault(); } });
addEventListener("keyup", (ev) => { if (bit[ev.code]) keys.delete(bit[ev.code]); });

canvas.addEventListener("pointerdown", (ev) => {
  const r = canvas.getBoundingClientRect();
  const x = ((ev.clientX - r.left) / r.width) * 2 - 1;
  const y = 1 - ((ev.clientY - r.top) / r.height) * 2;
  e.inn_tap(game, x, y);
});

let last = performance.now();
let frames = 0;
let fpsStart = last;
window.innStats = { fps: 0, frames: 0 };

function frame(now) {
  resize();
  const dt = Math.min((now - last) / 1000, 0.1);
  last = now;
  let mask = 0;
  for (const b of keys) mask |= b;
  e.inn_keys(game, mask);
  e.inn_frame(game, dt);
  scroll.style.display = e.inn_scroll(game) ? "block" : "none";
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
