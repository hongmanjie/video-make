const fs = require("node:fs"),
  path = require("node:path"),
  { createRequire } = require("node:module"),
  crypto = require("node:crypto");
const { fitReadmeTiming } = require("../src/readme-intro.cjs");
const root = path.resolve(__dirname, ".."),
  r = JSON.parse(
    fs.readFileSync(path.join(root, "runtime.paths.json"), "utf8"),
  );
const req = createRequire(require.resolve("@remotion/cli/package.json"));
const { bundle } = req("@remotion/bundler"),
  { openBrowser, selectComposition, renderStill, renderMedia } =
    req("@remotion/renderer");
const { spawnSync } = require("node:child_process");
const sha = (p) =>
  crypto.createHash("sha256").update(fs.readFileSync(p)).digest("hex");
async function main() {
  const args = process.argv.slice(2),
    action = args[0] ?? "inspect";
  if (!["inspect", "preview", "render", "covers"].includes(action))
    throw Error("Use inspect, preview, render or covers");
  const value = (flag) =>
    args.includes(flag) ? args[args.indexOf(flag) + 1] : null;
  const ep = path.resolve(root, value("--episode") ?? "template");
  if (!ep.startsWith(root + path.sep))
    throw Error("Episode must stay in video-v3");
  const formal = action === "render";
  const onlyOpening = args.includes("--opening");
  const onlyCases = args.includes("--cases");
  if (onlyCases && (action !== "preview" || onlyOpening))
    throw Error("--cases is a separate silent preview clip only");
  if (onlyOpening && action !== "preview")
    throw Error("--opening is a silent preview clip only");
  const prep = spawnSync(
    r.workflowPython,
    [
      path.join(root, "scripts/workflow.py"),
      formal ? "build" : "prepare",
      "--episode",
      ep,
    ],
    {
      encoding: "utf8",
      env: { ...process.env, PYTHONUTF8: "1", PYTHONDONTWRITEBYTECODE: "1" },
    },
  );
  if (prep.status !== 0) throw Error(prep.stderr || prep.stdout);
  const props = JSON.parse(
    fs.readFileSync(
      path.join(ep, "data", formal ? "props.json" : "preview-props.json"),
      "utf8",
    ),
  );
  if (formal && props.timeline.preview)
    throw Error("A preview is not a release");
  const format = value("--format") ?? props.project.format ?? "portrait";
  if (!["portrait", "landscape"].includes(format))
    throw Error("Use portrait or landscape");
  const out = path.join(
    ep,
    "output",
    ...(action !== "covers" && format === "landscape" ? ["landscape"] : []),
  );
  fs.mkdirSync(out, { recursive: true });
  const serveUrl = await bundle({
    entryPoint: path.join(root, "src/index.ts"),
    publicDir: path.join(ep, "public"),
    outDir: path.join(root, ".cache", "bundle"),
  });
  const browser = await openBrowser("chrome", {
    browserExecutable: r.chromeExecutable,
    chromeMode: "chrome-for-testing",
  });
  const common = {
    serveUrl,
    inputProps: props,
    puppeteerInstance: browser,
    chromeMode: "chrome-for-testing",
    timeoutInMilliseconds: 120000,
    logLevel: "warn",
    onBrowserLog: () => {},
  };
  const outputs = [];
  const compositions = new Map();
  const compositionFor = async (id) => {
    if (!compositions.has(id))
      compositions.set(id, await selectComposition({ ...common, id }));
    return compositions.get(id);
  };
  const save = () => {
    const text = JSON.stringify(
      {
        action,
        preview: !formal,
        createdAt: new Date().toISOString(),
        outputs,
      },
      null,
      2,
    );
    fs.writeFileSync(
      path.join(
        out,
        action +
          (onlyOpening ? "-opening" : onlyCases ? "-cases" : "") +
          "-record.json",
      ),
      text,
    );
    fs.writeFileSync(path.join(out, "render-record.json"), text);
  };
  try {
    const still = async (id, frame, file) => {
      const composition = await compositionFor(id);
      const logs = [];
      await renderStill({
        ...common,
        composition,
        frame,
        output: file,
        imageFormat: "png",
        overwrite: true,
        onBrowserLog: (log) => {
          const k = log.text.indexOf("V3_LAYOUT ");
          if (k >= 0) logs.push(JSON.parse(log.text.slice(k + 10)));
        },
      });
      if (logs.some((l) => l.overflow?.length))
        throw Error(
          "Actual text overflow in " + file + ": " + JSON.stringify(logs),
        );
      outputs.push({
        file,
        sha256: sha(file),
        frame,
        layoutMeasurements: logs,
      });
      save();
    };
    if (action === "covers") {
      for (const [id, name] of [
        ["GithubCover43", "cover-bilibili-4x3.png"],
        ["GithubCover169", "cover-bilibili-16x9.png"],
        ["GithubCoverPortrait", "cover-portrait.png"],
      ])
        await still(id, 0, path.join(out, name));
    } else {
      const id = format === "landscape" ? "GithubLandscape" : "GithubPortrait";
      const requested = value("--scene")?.split(",");
      if (requested && action !== "inspect")
        throw Error("--scene filters inspection only");
      if (
        requested?.some(
          (name) => !props.timeline.scenes.some((s) => s.id === name),
        )
      )
        throw Error("Unknown scene id");
      for (const s of props.timeline.scenes.filter(
        (s) =>
          (!requested || requested.includes(s.id)) &&
          (!onlyOpening || s.type === "intro") &&
          (!onlyCases || s.type === "example"),
      )) {
        let offsets =
          s.type === "intro"
            ? [0, 800, 1500, 2000, 2500, 3300, 4100]
            : s.type === "example" && s.media?.kind === "image"
              ? [320, 1000, 3600]
              : s.type === "mechanism"
                ? [550, 1550, 2700, 4000]
                : [1000, 2900];
        if (s.media?.readmeIntro) {
          const span = s.endMs - s.startMs,
            plan = fitReadmeTiming(s.media.readmeIntro, span);
          offsets = [
            0,
            plan.cameraStartMs + plan.cameraDurationMs * 0.6,
            plan.cameraStartMs + plan.cameraDurationMs + 60,
            ...plan.selections.flatMap((r) => [
              r.startMs + r.durationMs * 0.5,
              r.startMs + r.durationMs + 80,
            ]),
            span - 120,
          ];
        }
        for (let i = 0; i < offsets.length; i++) {
          const offset = Math.min(
            offsets[i],
            Math.max(0, s.endMs - s.startMs - 34),
          );
          await still(
            id,
            Math.round((s.startMs + offset) * 0.03),
            path.join(out, `frame-${s.id}-${i}.png`),
          );
        }
      }
      // Review the body-to-tail boundary, press, confirmation and final held frame.
      // Partial opening/case previews keep their existing scope.
      if (!requested && !onlyOpening && !onlyCases && props.timeline.followEnding) {
        const end = props.timeline.followEnding;
        const first = Math.round(end.startMs * 0.03);
        for (const [phase, frame] of [["boundary-before", first - 1], ["enter", first + 12], ["press", first + 44], ["check", first + 57], ["hold", first + 107]]) {
          await still(id, Math.max(0, frame), path.join(out, `frame-follow-${phase}.png`));
        }
      }
      if (action !== "inspect") {
        const composition = await compositionFor(id);
        const file = path.join(
          out,
          formal
            ? "video.mp4"
            : onlyOpening
              ? "opener-preview.mp4"
              : onlyCases
                ? "cases-preview.mp4"
                : "template-preview.mp4",
        );
        await renderMedia({
          ...common,
          composition: onlyOpening
            ? {
                ...composition,
                durationInFrames: Math.ceil(
                  Math.max(
                    ...props.timeline.scenes
                      .filter((s) => s.type === "intro")
                      .map((s) => s.endMs),
                  ) * 0.03,
                ),
              }
            : composition,
          ...(onlyCases
            ? {
                frameRange: [
                  Math.round(
                    Math.min(
                      ...props.timeline.scenes
                        .filter((s) => s.type === "example")
                        .map((s) => s.startMs),
                    ) * 0.03,
                  ),
                  Math.round(
                    Math.max(
                      ...props.timeline.scenes
                        .filter((s) => s.type === "example")
                        .map((s) => s.endMs),
                    ) * 0.03,
                  ) - 1,
                ],
              }
            : {}),
          outputLocation: file,
          codec: "h264",
          audioCodec: "aac",
          crf: 18,
          pixelFormat: "yuv420p",
          imageFormat: "png",
          concurrency: 1,
          onProgress: (() => {
            let last = -1;
            return (p) => {
              const step = Math.floor(p.progress * 10);
              if (step > last) {
                last = step;
                console.log(
                  JSON.stringify({
                    renderProgress: Math.min(100, step * 10),
                    renderedFrames: p.renderedFrames,
                  }),
                );
              }
            };
          })(),
        });
        outputs.push({ file, sha256: sha(file) });
        save();
      }
    }
  } finally {
    await browser.close({ silent: true });
  }
  console.log(
    JSON.stringify(
      {
        status: "rendered-needs-review",
        outputs: outputs.map((o) => ({
          file: o.file,
          frame: o.frame,
          sha256: o.sha256,
        })),
        record: path.join(
          out,
          action +
            (onlyOpening ? "-opening" : onlyCases ? "-cases" : "") +
            "-record.json",
        ),
      },
      null,
      2,
    ),
  );
}
main().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
