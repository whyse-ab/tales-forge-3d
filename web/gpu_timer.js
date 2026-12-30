// Measures the graphics card's time for each pass with asynchronous timer queries.
// Only one elapsed-time query can be active, so the passes are measured one after another.
export const passes = ["scene", "shadow", "glow"];

export function gpuTimer(gl) {
  const ext = gl ? gl.getExtension("EXT_disjoint_timer_query_webgl2") : null;
  let pending = [];
  let active = null;
  let measuring = false;
  let frame = null;
  const sums = [0, 0, 0];
  let count = 0;
  let last = null;

  function poll() {
    if (!ext || gl.isContextLost()) return;
    const ready = [];
    while (pending.length && pending[0].queries.every((q) => gl.getQueryParameter(q.query, gl.QUERY_RESULT_AVAILABLE))) {
      ready.push(pending.shift());
    }
    // A disjoint timer makes every pending reading unreliable.
    if (gl.getParameter(ext.GPU_DISJOINT_EXT)) {
      for (const f of [...ready, ...pending]) for (const q of f.queries) gl.deleteQuery(q.query);
      pending = [];
      sums.fill(0);
      count = 0;
      return;
    }
    for (const f of ready) {
      const values = [0, 0, 0];
      let valid = true;
      for (const q of f.queries) {
        const ns = gl.getQueryParameter(q.query, gl.QUERY_RESULT);
        gl.deleteQuery(q.query);
        if (Number.isFinite(ns) && ns >= 0) values[q.pass] += ns / 1000000;
        else valid = false;
      }
      if (valid) {
        for (let i = 0; i < passes.length; i++) sums[i] += values[i];
        count++;
      }
    }
  }

  function stop() {
    if (!active) return;
    gl.endQuery(ext.TIME_ELAPSED_EXT);
    frame.queries.push(active);
    active = null;
  }

  return {
    draw(render) {
      if (!ext || gl.isContextLost()) {
        render();
        return;
      }
      poll();
      frame = { queries: [] };
      measuring = pending.length < 8;
      try {
        render();
      } finally {
        stop();
        if (frame.queries.length) pending.push(frame);
        measuring = false;
        frame = null;
      }
    },
    pass(id) {
      if (!measuring) return;
      stop();
      const query = gl.createQuery();
      if (!query) return;
      gl.beginQuery(ext.TIME_ELAPSED_EXT, query);
      active = { query, pass: id };
    },
    take() {
      if (ext) poll();
      if (count > 0) {
        last = {};
        for (let i = 0; i < passes.length; i++) last[passes[i]] = sums[i] / count;
        sums.fill(0);
        count = 0;
      }
      return last;
    },
  };
}
