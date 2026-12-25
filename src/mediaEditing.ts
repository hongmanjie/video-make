import type { VisualShot } from "./types";

/** Shared rounded cut boundary prevents a one-frame overlap from ceil(duration). */
export const shotFrameWindow = (shot: VisualShot, fps: number, holdUntilMs?: number) => {
  const from = Math.round(shot.startMs / 1000 * fps);
  let end = Math.round(shot.endMs / 1000 * fps);
  // The tail starts on ceil(program end); retain the final media for that
  // fractional frame. Video coverage is checked against real trim frames. Internal cuts still share their ordinary rounded edge.
  if (shot.media && holdUntilMs != null && Number.isFinite(holdUntilMs)) {
    end = Math.max(end, Math.min(Math.ceil(shot.endMs/1000*fps-1e-8), Math.round(holdUntilMs/1000*fps)));
  }
  return {from, duration: Math.max(1, end - from)};
};

/** Text changes cut cleanly; only optional visual dissolves overlap. */
export const dissolveFrames = (incoming?: VisualShot, outgoing?: VisualShot): number => {
  if (!incoming?.media || !outgoing?.media) return 0;
  const a = incoming.media;
  const b = outgoing.media;
  if (a.imageSwitch || a.transition !== "dissolve" || incoming.durationMs <= 500 || outgoing.durationMs <= 500) return 0;
  if ([a, b].some((m) => ["text", "chart", "table"].indexOf(m.contentKind ?? "") >= 0 || m.readability?.mode === "text" || m.callouts?.length)) return 0;
  // Same-source changes (such as a highlight) should not replay an entrance.
  return a.asset === b.asset || a.focusPush ? 0 : 6;
};
