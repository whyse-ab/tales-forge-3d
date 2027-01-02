// Comparison strips for the Quaternius player and the player before this look test.
export async function playerStrips({ base, send, evaluate, until, errors, useMain, fromMain }) {
  const originalName = fromMain ? "Player from main" : "Original player";
  const rows = [];
  for (const [view, viewTitle] of [["front", "Front view"], ["side", "Side view"], ["play", "Play camera"]]) {
    for (const [change, state] of [[14, "Standing"], [0, "Walking"], [5, "Running"]]) {
      const phases = change === 14 ? [0] : [0.125, 0.375, 0.625, 0.875];
      const captured = [];
      for (const original of [true, false]) {
        useMain(original && fromMain);
        // Main shows a standing character at the end of stopping.
        const mainStanding = original && fromMain && change === 14;
        const selected = mainStanding ? 2 : change;
        const query = { asset: "gait", seed: "1", light: "neutral", view, change: String(selected) };
        if (original && !fromMain) query.look = "original";
        const url = base + "/?" + new URLSearchParams(query);
        await send("Page.navigate", { url });
        await until(async () => {
          if (errors.length) throw new Error(errors.join("\n"));
          const current = await evaluate('({url: location.href, ready: document.body?.dataset.assetReady === "true", error: document.getElementById("error")?.textContent || ""})');
          if (current.url !== url) return false;
          if (current.error) throw new Error(current.error);
          return current.ready;
        }, url);
        const frames = [];
        for (const phase of phases) {
          const frame = await evaluate("window.clientDebug.gait(" + JSON.stringify(view) + ", " + (mainStanding ? 1 : phase) + ", " + selected + ")");
          frame.label = original ? originalName : "Quaternius player";
          frames.push(frame);
        }
        captured.push(frames);
        useMain(false);
      }
      rows.push({
        title: "Player / " + state + " / " + viewTitle,
        frames: phases.flatMap((_, i) => [captured[0][i], captured[1][i]]),
        comparison: view,
      });
    }
  }
  return rows;
}
