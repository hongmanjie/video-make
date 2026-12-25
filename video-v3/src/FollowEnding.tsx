import {FitLine} from "./TextLayout";
import React from "react";
import {SeriesBackground} from "./SeriesBackground";
import {Audio} from "@remotion/media";
import {AbsoluteFill, Easing, Img, interpolate, Sequence, staticFile, useCurrentFrame, useVideoConfig} from "remotion";

export type FollowEndingData = {
  version: number; startMs: number; endMs: number; avatarAsset: string;
  avatarSha256?: string; cueId?: string; message?: string; contentEndMs?: number;
  tapMs?: number; soundAsset?: string; soundSha256?: string; soundDurationMs?: number; soundVolume?: number;
};
const clamp = {extrapolateLeft: "clamp" as const, extrapolateRight: "clamp" as const};
const ease = {...clamp, easing: Easing.bezier(.16, 1, .3, 1)};
const FONT = '"V3 Display", "Smiley Sans Bundled", "Smiley Sans", sans-serif';

// Version 2 is a declared programme tail. Speech and source footage finish first.
// This UI is an invitation; the real platform follow button remains the control.
export const FollowEnding: React.FC<{data?: FollowEndingData; theme?: "topic" | "daily" | "github"; background?:React.ReactNode; projectName?:string; projectTagline?:string; silent?: boolean}> = ({data, theme = "topic", background, projectName, projectTagline, silent = false}) => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const ms = frame / fps * 1000;
  if (!data || ms < data.startMs - .001 || ms >= data.endMs - .001) return null;
  const t = (ms - data.startMs) / (data.endMs - data.startMs);
  const wide = width > height;
  const light = theme === "daily";
  const github = theme === "github";
  const palette = light ? {text:'#F5FBFF',subtle:'#BEDAF0',panel:'linear-gradient(145deg,#254D6AFA,#16384FF5)',border:'#8AB9D5',ring:'#91CAE6',shadow:'#20436030',heading:'#243F58'}
    : github ? {text:'#F3FFF7',subtle:'#B2DBC9',panel:'linear-gradient(145deg,#235447FA,#153E35F5)',border:'#8BC9A9',ring:'#9BD5B1',shadow:'#143C2E30',heading:'#214437'}
    : {text:'#342447',subtle:'#6D5A86',panel:'linear-gradient(145deg,#FAF6FFFF,#E6DDF8F5)',border:'#C9AFE7',ring:'#A989D0',shadow:'#07031266',heading:'#FFF5FF'};
  const fullFrame = data.version >= 2;
  const color = palette.text;
  const subtle = palette.subtle;
  const enter = interpolate(t, [0, .11], [0, 1], ease);
  const press = interpolate(t, [.38, .405, .445], [1, .84, 1.04], clamp);
  const rebound = interpolate(t, [.445, .49], [1.04, 1], ease);
  const check = t >= .46;
  const checkDraw = interpolate(t, [.46, .53], [0, 1], ease);
  const badge = interpolate(t, [.69, .79], [1, 0], ease);
  const halo = interpolate(t, [.405, .62], [0, 1], ease);
  const pointer = interpolate(t, [.17, .35], [0, 1], ease);
  const pointerOpacity = interpolate(t, [.16, .20, .44, .52], [0, 1, 1, 0], clamp);
  const avatar = wide ? 260 : 292;
  const b = 64;
  const panelWidth = wide ? 1060 : 916;
  const panelHeight = wide ? 610 : 744;
  const panelX = (width - panelWidth) / 2;
  const panelY = wide ? 255 : 398;
  const avatarX = (panelWidth - avatar) / 2;
  const avatarY = wide ? 42 : 55;
  const targetX = panelWidth / 2;
  const targetY = avatarY + avatar - 1;
  const badgeScale = (t < .445 ? press : rebound) * badge;
  const clickFrame = Math.round((data.tapMs ?? data.startMs + (data.endMs-data.startMs)*.405) * fps/1000);
  return <>
    {fullFrame ? <AbsoluteFill data-follow-background="body-continuation" style={{zIndex:50,color:palette.heading,fontFamily:FONT}}>
      {background ?? <SeriesBackground />}
      {github && projectName ? <div data-follow-project-title style={{position:"absolute",left:wide?150:70,right:wide?150:70,top:wide?35:132,textAlign:"center",color:palette.heading}}>
        <FitLine text={projectName} width={width-(wide?300:140)} fontSize={wide?103:130} name="follow-project-title" />
        <div style={{marginTop:wide?-14:-8,color:"#437B62"}}><FitLine text={`—— ${projectTagline ?? ""}`} width={width-(wide?300:140)} fontSize={wide?53:67} name="follow-project-tagline" /></div>
      </div> : light ? <>
        <div style={{position:"absolute",left:80,top:wide?60:96,fontSize:37}}>AI 资讯速递</div>
        <div style={{position:"absolute",top:wide?149:236,width:"100%",textAlign:"center",fontSize:62}}>每天看懂 AI 新变化</div>
        <div style={{position:"absolute",top:wide?932:1260,width:"100%",textAlign:"center",fontSize:44}}>感谢收听，我们明天见。</div>
      </> : <>
        <div style={{position:"absolute",top:wide?65:174,width:"100%",textAlign:"center",fontSize:41,color:github ? "#437B62" : "#B999E0",letterSpacing:9}}>{github ? "GitHub 开源推荐" : "AI 热点"}</div>
        <div style={{position:"absolute",top:wide?137:254,width:"100%",textAlign:"center",fontSize:wide?58:67}}>{github ? "一起拆懂开源项目" : "今天AI圈发生了什么？"}</div>
      </>}
    </AbsoluteFill> : null}
    <div style={{position:"absolute",left:panelX,top:panelY,width:panelWidth,height:panelHeight,zIndex:51,
      opacity:enter,translate:`0 ${(1-enter)*24}px`,scale:.98+enter*.02,boxSizing:"border-box",overflow:"visible",
      borderRadius:32,color,fontFamily:FONT,background:palette.panel,
      border:`1px solid ${palette.border}`,boxShadow:`0 24px 70px ${palette.shadow}`,pointerEvents:"none"}}>
      <div style={{position:"absolute",inset:-1,borderRadius:32,border:`1px solid ${palette.border}`,opacity:interpolate(t,[0,.12,.32],[0,.6,.12],clamp)}} />
      <div style={{position:"absolute",left:avatarX-16,top:avatarY-16,width:avatar+32,height:avatar+32,borderRadius:"50%",border:`1px solid ${palette.ring}`}} />
      <div style={{position:"absolute",left:avatarX,top:avatarY,width:avatar,height:avatar,borderRadius:"50%",background:"white",border:"6px solid #fff",boxSizing:"border-box",overflow:"hidden",boxShadow:"0 8px 30px #00000022"}}>
        <Img src={staticFile(data.avatarAsset)} style={{position:"absolute",left:"7%",top:"7%",width:"86%",height:"86%",objectFit:"contain"}} />
      </div>
      {halo>0 && halo<1 ? <div style={{position:"absolute",left:targetX-b/2,top:targetY-b/2,width:b,height:b,borderRadius:"50%",border:"3px solid #ff3864",scale:1+halo*1.9,opacity:(1-halo)*.9}} /> : null}
      <div style={{position:"absolute",left:targetX-b/2,top:targetY-b/2,width:b,height:b,borderRadius:"50%",background:"#ff2855",boxShadow:"0 4px 12px #b8002840",scale:badgeScale,opacity:badge}}>
        <svg viewBox="0 0 64 64" style={{width:b,height:b,display:"block"}}>
          {check ? <path d="M17 32 L28 43 L47 22" pathLength={1} strokeDasharray="1" strokeDashoffset={1-checkDraw} fill="none" stroke="white" strokeWidth="6" strokeLinecap="round" strokeLinejoin="round" /> : <path d="M18 32 H46 M32 18 V46" fill="none" stroke="white" strokeWidth="6" strokeLinecap="round" />}
        </svg>
      </div>
      <div style={{position:"absolute",left:targetX+140*(1-pointer)-12,top:targetY+98*(1-pointer)+14,width:76,height:100,opacity:pointerOpacity,rotate:"-16deg",scale:t>.38 && t<.44 ? .91 : 1,transformOrigin:"10px 0",filter:"drop-shadow(0 3px 5px #00000050)"}}>
        <svg viewBox="0 0 76 100" style={{width:"100%",height:"100%"}}><path d="M18 47 V13 Q18 4 25 4 Q32 4 32 13 V40 Q34 33 40 36 L58 45 Q67 50 64 65 L60 88 Q59 96 48 96 H30 Q22 96 17 86 L4 62 Q0 54 6 50 Q12 47 18 57 Z" fill="#fff" stroke="#201526" strokeWidth="3.5" strokeLinejoin="round" /></svg>
      </div>
      <div style={{position:"absolute",left:40,right:40,top:avatarY+avatar+116,textAlign:"center",fontSize:wide?65:69,lineHeight:1.15}}>关注我</div>
      <div style={{position:"absolute",left:40,right:40,top:avatarY+avatar+208,textAlign:"center",color:subtle,fontSize:wide?37:39,lineHeight:1.3}}>点一下，跟上AI新变化</div>
    </div>
    {!silent && data.soundAsset ? <Sequence name="关注点击音效" from={clickFrame} durationInFrames={Math.ceil((data.soundDurationMs ?? 1456)*fps/1000)} layout="none">
      <Audio src={staticFile(data.soundAsset)} volume={data.soundVolume ?? .6} />
    </Sequence> : null}
  </>;
};

const PREVIEW: FollowEndingData = {version:2,startMs:0,endMs:3600,tapMs:1466.6666666667,avatarAsset:"branding/account-avatar.png",soundAsset:"sounds/follow-dingdong.wav",soundDurationMs:1456,soundVolume:.6};
export const FollowEndingPortraitPreview: React.FC = () => <AbsoluteFill><FollowEnding theme="github" data={PREVIEW} /></AbsoluteFill>;
export const FollowEndingLandscapePreview: React.FC = () => <AbsoluteFill><FollowEnding theme="github" data={PREVIEW} /></AbsoluteFill>;
