/** Merge this type into src/types.ts and add `visual?: MechanismVisual` to Beat. */
export type MechanismVisualItem = {
  label: string;
  detail?: string;
  symbol?: "app" | "agent" | "layers" | "tools" | "evidence" | "result";
  sourceIds: string[];
};

export type MechanismVisual = {
  mode: "unpack" | "hub" | "dispatch" | "evidence" | "resolve";
  /** Every binding references the current project's mechanism.nodes, never a built-in REA role. */
  input?: string;
  hub?: string;
  output?: string;
  members?: string[];
  /** Source-backed labels for the objects being expanded, connected or returned. */
  items?: MechanismVisualItem[];
  packetLabel?: string;
  stageLabel?: string;
  timing?: { revealMs?: number; travelMs?: number; settleMs?: number };
};

export type Source = { id: string; url: string; basis: string; role: string };
export type Media = {
  asset: string;
  kind: "image" | "video";
  sourceId: string;
  sha256: string;
  imageWidth?: number;
  imageHeight?: number;
  sourceDurationMs?: number;
  annotations?: SourceAnnotation[];
  readmeIntro?: ReadmeIntro;
  /** Retired opening treatment. Prepare rejects it; keep only for reading historical props. */
  repoSpotlight?: RepoSpotlight;
  transition?: { preset: "stack-cover-up-v1"; durationMs?: number };
  focus?: import("./evidence/source-focus-geometry.cjs").SourceFocusPlan;
  translationOverlay?: import("./evidence/SourceTranslationOverlay").SourceOverlayTreatment;
  trimStartMs?: number;
  trimEndMs?: number;
  speed?: number;
  audioMode?: "mute" | "source-only";
};
export type ReadmeIntro = {
  preset: "readme-text-drag-v1";
  sourceAsset: string;
  sourceSha256: string;
  sourceWidth: number;
  sourceHeight: number;
  side: "left" | "right";
  cameraBounds: { x: number; y: number; width: number; height: number };
  cameraStartMs: number;
  cameraDurationMs: number;
  selections: {
    id: string;
    text: string;
    bounds: { x: number; y: number; width: number; height: number };
    startMs: number;
    durationMs: number;
  }[];
};
export type RepoSpotlight = {
  preset: "repo-select-lift-v1";
  sourceAsset: string;
  sourceSha256: string;
  sourceWidth: number;
  sourceHeight: number;
  bounds: { x: number; y: number; width: number; height: number };
  startMs: number;
  durationMs: number;
};
export type SourceAnnotation = {
  id: string;
  kind: "marker" | "ring" | "underline";
  bounds: { x: number; y: number; width: number; height: number };
  startMs: number;
  durationMs: number;
  color?: string;
};
export type Node = {
  id: string;
  title: string;
  detail: string;
  symbol: "app" | "agent" | "layers" | "tools" | "evidence" | "result";
  x: number;
  y: number;
  sourceIds: string[];
};
export type Edge = {
  id: string;
  from: string;
  to: string;
  label?: string;
  sourceIds: string[];
};
export type Beat = {
  visual?: MechanismVisual;
  title: string;
  description: string;
  nodes: string[];
  edges: string[];
};
/** One original, source-backed use case. The actual result media remains scene.media. */
export type CaseStudy = {
  /** Original X identity. Never shorten or translate the account identifier. */
  authorName: string;
  /** Without @; the card adds @ using the independent handle font. */
  authorHandle: string;
  /** At most two true, nonoverlapping description substrings. */
  emphasis?: string[];
  /** Historical provenance only; never rendered as the identity header. */
  creator?: string;
  sourceUrl: string;
  description: string;
  attribution: "author-reported" | "project-authored" | "self-recorded";
  evidenceSourceId: string;
  mediaRole: "demo-video" | "result-screenshot" | "interaction-recording";
};
export type Scene = {
  id: string;
  type: "intro" | "example" | "mechanism";
  title: string;
  narration: string;
  media?: Media;
  caseStudy?: CaseStudy;
  beat?: Beat;
  previewDurationMs: number;
  sourceIds: string[];
  audioMode?: "source-only";
};
export type Project = {
  schemaVersion: 1;
  name: string;
  tagline: string;
  openingDescription: string;
  repoUrl: string;
  owner: string;
  repo: string;
  format: "portrait" | "landscape";
  cover: {
    prefix: "Github推荐";
    visual: "mechanism-symbol" | "project-logo";
    symbol: "layers" | "compress";
    logoAsset?: string;
  };
  sources: Source[];
  mechanism: { nodes: Node[]; edges: Edge[] };
  scenes: Scene[];
};
export type TimedScene = Scene & {
  startMs: number;
  endMs: number;
  narrationStartMs?: number;
  narrationEndMs?: number;
};
export type Caption = {
  startMs: number;
  endMs: number;
  text: string;
  sceneId: string;
};
export type Timeline = {
  followEnding?: import("./FollowEnding").FollowEndingData;
  contentDurationMs?: number;
  preview: boolean;
  durationMs: number;
  audioFile?: string;
  scenes: TimedScene[];
  captions: Caption[];
  narrationSha256?: string;
};
export type VideoProps = { project: Project; timeline: Timeline };
