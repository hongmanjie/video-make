import React from "react";
import {Composition, registerRoot} from "remotion";
import {OpeningMontage, emptyOpening, openingMontageFrames} from "./OpeningMontage";

const fps = 30;
const OpeningRoot: React.FC = () => <Composition id="OpeningMontage" component={OpeningMontage}
  defaultProps={emptyOpening} width={1080} height={1920} fps={fps} durationInFrames={1}
  calculateMetadata={({props}) => ({durationInFrames: openingMontageFrames(props, fps)})} />;
registerRoot(OpeningRoot);