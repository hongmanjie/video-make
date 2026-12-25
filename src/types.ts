export type Caption = {
  lines?: string[];
  fontSize?: number;
  phoneSafeFontSize?: number;
  layoutVersion?: number;
  text: string;
  startMs: number;
  endMs: number;
  timestampMs: number | null;
  confidence: number | null;
};

export type MediaCamera = {
  fromScale?: number;
  toScale?: number;
  fromX?: number;
  toX?: number;
  fromY?: number;
  toY?: number;
};

export type MediaCallout = {
  sourceId?: string;
  id?: string;
  type: "circle" | "box" | "underline" | "highlight" | "arrow" | "cursor";
  animation?: "fade" | "sweep";
  startMs?: number;
  drawMs?: number;
  brushStyle?: 'marker-ink-v1' | 'windows-selection-v1';
  targetKind?: 'text-line' | 'region';
  selectionId?: string;
  selectionText?: string;
  lineIndex?: number;
  lineCount?: number;
  textBounds?: {x:number;y:number;width:number;height:number};
  /** Normalized source-image coordinates when the parent media has dimensions. */
  x: number;
  y: number;
  width: number;
  height: number;
  color?: string;
  startProgress?: number;
  endProgress?: number;
  /** Required for cursor callouts: the fact this pointer is bound to. */
  factId?: string;
  targetText?: string;
  reason?: string;
};

export type MediaScroll = {
  openingPost?:boolean;
  from: number;
  to: number;
  holdStartMs?:number;
  holdEndMs?:number;
  column?: {x:number; width:number};
  overviewMs?: number;
};

export type TextSelectionPlan = {
  openingPost?:boolean;
  preset:"side-turn-text-select-v1"|"x-full-to-post-v1"|"full-image-to-subject-v1"; sourceAsset:string; sourceSha256:string; sourceWidth:number; sourceHeight:number; side:"left"|"right";
  cameraBounds:{x:number;y:number;width:number;height:number}; cameraStartMs:number;cameraDurationMs:number;
  cameraMode?: 'front';
  attention?: 'blur-context';
  contextHoldMs?: number;
  selections:{id:string;text:string;bounds:{x:number;y:number;width:number;height:number};startMs:number;durationMs:number;endMs?:number;
    glassClearance?:{left:number;right:number};
    treatment?:'selection'|'lift'|'select-lift';layout?:'stacked';textBounds?:{x:number;y:number;width:number;height:number};
    lines?:{text:string;bounds:{x:number;y:number;width:number;height:number};joinPrevious?:boolean}[]}[];
};

export type EvidenceMedia = {
  xCaptureLayout?: 'full-interface' | 'post-only';
  imageSwitch?: 'quick' | 'cut' | 'snap';
  attachmentReveal?: {fromShotId:string;parentSha256:string;attachmentSha256?:string;thumbnail:{x:number;y:number;width:number;height:number};
    detailBounds?:{x:number;y:number;width:number;height:number};reason:string};
  imageReentryReason?: string;
  imageReentryAnchor?: string;
  annotationTargetPolicy?: 'complete-target-v1';
  textSelection?:TextSelectionPlan;
  playbackRate?:number;
  resumeFrom?: string;
  videoSync?:{anchorText:string;sourceTimeMs:number;resolvedNarrationMs?:number;matchedFrameMs?:number};
  viewerTextTreatment?: import('./EvidenceTranslation').TranslationTreatment;
  effectPreset?: "marker-focus" | "push-highlight" | "underline" | "focus-box";
  purpose?: "evidence" | "illustration";
  relevance?: "direct" | "context";
  contextLabel?: string;
  transition?: "cut" | "dissolve";
  footageType?: "demo" | "person" | "event" | "scene" | "webpage-scroll" | "answer-scroll";
  captureMethod?: string;
  imageEffect?: "none" | "gentle-reveal";
  focusPush?: { fromScale: number; startMs?: number; durationMs: number; editorialReason?: string; userInstruction?: string };
  asset: string;
  kind: "image" | "video";
  visualSourceType?:
    | "x-post"
    | "x-post-image"
    | "official-article"
    | "hf-page"
    | "hf-image"
    | "x-post-video"
    | "official-video"
    | "official-page-recording"
    | "hf-video"
    | "official-image"
    | "product-ui"
    | "source-article"
    | "source-image"
    | "source-video";
  // Additional v5 sources retain their real attribution, not an official label.
  contentKind?: "text" | "chart" | "table" | "visual" | "video";
  sourceLanguage?: "zh" | "en" | "mixed" | "visual";
  translation?:
    | "not-needed"
    | "x-native"
    | "page-native"
    | "browser"
    | "unavailable";
  translationUnavailableReason?: string;
  assetKind?:
    | "official-screenshot"
    | "x-screenshot"
    | "news-screenshot"
    | "product-ui"
    | "model-card"
    | "official-chart"
    | "official-image"
    | "official-video-clip"
    | "official-webpage-recording"
    | "source-image"
    | "source-video-clip";
  /** Original asset dimensions, used to map callouts into object-fit: contain. */
  imageWidth?: number;
  imageHeight?: number;
  role?:
    | "hook-proof"
    | "entry"
    | "step"
    | "output"
    | "comparison"
    | "boundary"
    | "impact"
    | "statement"
    | "context";
  whyThisFrame?: string;
  fit?: "contain" | "cover";
  stageSubjectBounds?: {x:number;y:number;width:number;height:number};
  stageMatte?: string;
  /** Computed from the measured subject and the output crop during timeline build. */
  readFocus?: unknown[];
  stageSubjectScale?: number;
  chartMetric?: "aa-intelligence-index";
  // "width": span the full 1080 canvas width and keep the clip's own aspect ratio,
  // growing the media stage instead of letterboxing inside 1032x804.
  stageFill?: "width";
  focus?: string;
  trimStartMs?: number;
  trimEndMs?: number | null;
  loop?: boolean;
  usagePeriod?: "opening" | "middle" | "ending";
  camera?: MediaCamera | null;
  scroll?: MediaScroll | null;
  callouts?: MediaCallout[];
  readability?: {
    mode?: "text" | "visual";
    presentation?: "static" | "crop" | "scroll" | "video";
    targetText?: string;
    sourceTextHeightPx?: number;
  };
  annotationReview?: {
    status?: "passed" | "needs_review" | "failed";
    assetSha256?: string;
    coordinatesCheckedInRenderedFrame?: boolean;
    targetTextVisible?: boolean;
    doesNotCoverText?: boolean;
    doesNotPointToWhitespace?: boolean;
    fullShapeVisible?: boolean;
    completeTargetCovered?: boolean;
    adjacentRowsUntouched?: boolean;
    underlineAlignedBelowText?: boolean;
    verifiedAt?: string;
  } | null;
};

export type Cue = {
  index: number;
  id?: string;
  startMs: number;
  endMs: number;
  durationMs: number;
  sectionKey?: string;
  media?: EvidenceMedia | null;
  accentTerms?: string[];
};

export type VisualShot = {
  readingMoves?: (import("./SourceFocus").SourceFocusPlan & {startFrame:number; settledFrame:number})[];
  index: number;
  id?: string;
  cueIndex: number;
  startMs: number;
  endMs: number;
  durationMs: number;
  sectionKey?: string;
  eyebrow?: string;
  media?: EvidenceMedia | null;
};

export type Timeline = {
  studio?: {version:1; surfaces:Record<string,{width:number;height:number;paper?:string;edges?:string[][];inkInset:number;offsetX?:number}>};
  storyBeats?: import('./StoryBeats').StoryBeat[];
  renderAudioFile?: string;
  backgroundMusic?: {version: number; asset: string; audioFile: string; musicDurationMs: number; offsetMs: number; pauseWindows: {startMs:number;endMs:number}[]; ratio: number};
  contentDurationMs?: number;
  imageSwitchPolicyVersion?: number;
  chartContextVersion?: 1;
  editorialMotionVersion?: 1;
  editorialSoundPolicyVersion?: 1;
  accountMotionPolicy?: {version: number; openingImage?: {id: string; startMs: number; durationMs: number; preset: string} | null; focusTransitions?: import("./SourceFocus").SourceFocusPlan[]; imageTransitions?: import("./ImageTransition").ImageSwitchPlan[]};
  followEnding?: import("./FollowEnding").FollowEndingData;
  closingCard?: import("./ClosingCard").ClosingCardData;
  version: number;
  fps: number;
  width: number;
  height: number;
  audioFile: string;
  audioDurationMs: number;
  durationMs: number;
  title?: string;
  titleLines?: string[];
  accent?: string;
  cues: Cue[];
  visualShots?: VisualShot[];
};

export type TopicData = {
  episodeDate: string;
  title: string;
  titleLines: string[];
  accent: string;
  topic: {
    keyPoints?: KeyPoint[];
    topicId: string;
    summary: string;
    audienceValue: string;
    /** Short kicker line above the two title lines; never hard-coded in components. */
    eyebrow?: string;
    visualPlan?: {
      layoutVersion?: number;
      presentationVersion?: number;
      watermarkText?: string;
      studioVersion?: number;
      controlSafeAssets?: string[];
      backgroundMotion?: "aurora" | "static" | "rhythmic-dots" | "purple-code-rhythm" | "silk" | import('./MacWallpapers').Wallpaper;
      diagramTheme?: 'mac' | 'classic';
      rhythmOffsetMs?: number;
      directionPolicyVersion?: number;
      emphasisShotId?: string;
      /** Background variant id from src/backgrounds.json; fixed for the whole episode. */
      backgroundId?: string;
    };
    mediaPlan?: {
      mode: "process-first" | "evidence-sequence";
      plannedCuts: number;
      requiredRoles: string[];
      realProcessShown?: boolean;
    };
  };
};

export type KeyPoint = { id: string; text: string; cueIds: string[] };

export type CoverIcon = {
  /** New covers use the related manufacturer's original official Logo only. */
  asset: string;
  assetKind?: "official-logo";
  label?: string;
  sourceId?: string;
  sourceUrl?: string;
  provenance?: string;
};

export type CoverData = {
  /** Native Bilibili 16:9 canvas; missing values belong to historical covers. */
  landscapeProfile?: "bilibili-16x9-v1" | "legacy-1146x716";
  deliveryProfile?: "bilibili-dual-v1" | "publish-five-v1";
  /** New covers share the daily layout while using a distinct single-topic base. */
  coverStyle?: "daily-shared-v1" | "account-series-v2";
  seriesKind?: "topic";
  coverBase?: "single-topic-indigo";
  date: string;
  brand?: string;
  eyebrow?: string;
  titleLine1: string;
  titleLine2: string;
  /** Legacy bottom copy; retained only so historical cover data remains readable. */
  subtitle?: string;
  /** Historical overview; account-series-v2 does not display small cover copy. */
  overview?: string;
  /** Up to two verified manufacturer Logos. Historical topic assets stay readable. */
  icons?: readonly CoverIcon[];
  /** Legacy single-icon fields remain readable for historical episodes. */
  iconAsset?: string;
  iconAlt?: string;
  iconSourceId?: string;
  iconSourceUrl?: string;
  /** Legacy GPT Image fields remain readable for historical episodes. */
  landscapeAsset?: string;
  portraitAsset?: string;
};
