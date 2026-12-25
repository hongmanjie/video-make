import React from 'react';
import {Composition} from 'remotion';
import {currentLesson,LessonFilm,Paper} from './Lesson';
import {SeriesCover} from './SeriesCover';
import type {CoverInfo} from './SeriesCover';
import coverData from './current-cover.json';
import profile from './series-profile.json';
import {MechanismStill} from './landscape';
import {SeekBuddyAsciiPreview,seekBuddyAsciiLoopSeconds} from './design-study/SeekBuddyAscii';
import {TokenizerPreviewStage} from './landscape/Tokenizer';
import {tokenizerPreviewDuration} from './landscape/tokenizer-scene';
import tokenizerDraft from '../episodes/002-tokenization/lesson.json';
import type {Lesson} from './types';
import exchangeSample from '../examples/exchange.json';
import studioSample from '../examples/studio.json';
const cover=coverData as CoverInfo;

const TokenizerMechanismPreview = () => <Paper>
  <TokenizerPreviewStage/>
</Paper>;

export const Root:React.FC=()=> <>
 <Composition id="StudioExchange" component={LessonFilm} width={profile.width} height={profile.height} fps={profile.fps} durationInFrames={Math.round(exchangeSample.durationSeconds*profile.fps)} defaultProps={{lesson:exchangeSample as Lesson,audioEnabled:false}}/>
 <Composition id="StudioChat" component={LessonFilm} width={profile.width} height={profile.height} fps={profile.fps} durationInFrames={Math.round(studioSample.durationSeconds*profile.fps)} defaultProps={{lesson:studioSample as Lesson,audioEnabled:false}}/>
 <Composition id="MechanismStill" component={MechanismStill} width={1024} height={1024} fps={profile.fps} durationInFrames={1} defaultProps={{lesson:currentLesson,time:101.68,crop:[1010,135,740,485]}}/>
 <Composition id="CoverPortrait" component={SeriesCover} width={1080} height={1440} fps={30} durationInFrames={1} defaultProps={{lesson:currentLesson,cover}}/>
 <Composition id="CoverVertical" component={SeriesCover} width={1080} height={1920} fps={30} durationInFrames={1} defaultProps={{lesson:currentLesson,cover}}/>
 <Composition id="CoverLandscape" component={SeriesCover} width={1920} height={1080} fps={30} durationInFrames={1} defaultProps={{lesson:currentLesson,cover}}/>
 <Composition id="CoverClassic" component={SeriesCover} width={1440} height={1080} fps={30} durationInFrames={1} defaultProps={{lesson:currentLesson,cover}}/>
 <Composition id="FirstLessonPreview" component={LessonFilm} width={profile.width} height={profile.height} fps={profile.fps} durationInFrames={Math.ceil(currentLesson.durationSeconds*profile.fps)} defaultProps={{lesson:currentLesson,audioEnabled:true}} calculateMetadata={({props})=>({durationInFrames:Math.ceil((props.lesson as typeof currentLesson).durationSeconds*profile.fps)})}/>
 <Composition id="LessonDraft" component={LessonFilm} width={profile.width} height={profile.height} fps={profile.fps} durationInFrames={Math.ceil(currentLesson.durationSeconds*profile.fps)} defaultProps={{lesson:currentLesson,audioEnabled:false}} calculateMetadata={({props})=>({durationInFrames:Math.ceil((props.lesson as typeof currentLesson).durationSeconds*profile.fps)})}/>
 <Composition id="LessonProduction" component={LessonFilm} width={profile.width} height={profile.height} fps={profile.fps} durationInFrames={Math.ceil(currentLesson.durationSeconds*profile.fps)} defaultProps={{lesson:currentLesson,audioEnabled:true}} calculateMetadata={({props})=>({durationInFrames:Math.ceil((props.lesson as typeof currentLesson).durationSeconds*profile.fps)})}/>
 <Composition id="AsciiMotionPreview" component={SeekBuddyAsciiPreview} width={profile.width} height={profile.height} fps={profile.fps} durationInFrames={Math.round(seekBuddyAsciiLoopSeconds*profile.fps)}/>
 <Composition id="AsciiLessonPreview" component={LessonFilm} width={profile.width} height={profile.height} fps={profile.fps} durationInFrames={Math.round(seekBuddyAsciiLoopSeconds*profile.fps)} defaultProps={{lesson:currentLesson,audioEnabled:true,asciiMotion:'seekbuddy' as const}}/>
 <Composition id="TokenizerMechanismPreview" component={TokenizerMechanismPreview} width={profile.width} height={profile.height} fps={profile.fps} durationInFrames={Math.round(tokenizerPreviewDuration*profile.fps)}/>
 <Composition id="TokenizationLessonDraft" component={LessonFilm} width={profile.width} height={profile.height} fps={profile.fps} durationInFrames={Math.ceil(tokenizerDraft.durationSeconds*profile.fps)} defaultProps={{lesson:tokenizerDraft as Lesson,audioEnabled:false}}/>
 </>;

