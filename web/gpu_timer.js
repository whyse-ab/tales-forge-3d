// Measures the graphics card's time for each frame with asynchronous timer queries.
export function gpuTimer(gl) {
  const ext = gl ? gl.getExtension("EXT_disjoint_timer_query_webgl2") : null;
  let pending = [];
  let sum = 0;
  let count = 0;
  let last = null;

  function poll() {
    if (!ext || gl.isContextLost()) return;
    const samples = [];
    while (pending.length && gl.getQueryParameter(pending[0], gl.QUERY_RESULT_AVAILABLE)) {
      const query = pending.shift();
      samples.push(gl.getQueryParameter(query, gl.QUERY_RESULT));
      gl.deleteQuery(query);
    }
    // A disjoint timer makes every pending reading unreliable.
    if (gl.getParameter(ext.GPU_DISJOINT_EXT)) {
      for (const query of pending) gl.deleteQuery(query);
      pending = [];
      sum = 0;
      count = 0;
      return;
    }
    for (const ns of samples) {
      if (Number.isFinite(ns) && ns >= 0) {
        sum += ns / 1000000;
        count++;
      }
    }
  }

  return {
    draw(render) {
      if (!ext || gl.isContextLost()) {
        render();
        return;
      }
      poll();
      const query = pending.length < 8 ? gl.createQuery() : null;
      if (!query) {
        render();
        return;
      }
      gl.beginQuery(ext.TIME_ELAPSED_EXT, query);
      try {
        render();
      } finally {
        gl.endQuery(ext.TIME_ELAPSED_EXT);
        pending.push(query);
      }
    },
    take() {
      if (ext) poll();
      if (count > 0) {
        last = sum / count;
        sum = 0;
        count = 0;
      }
      return last;
    },
  };
}
