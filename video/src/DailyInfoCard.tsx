import React from 'react';

const PALETTES = [
  {ink:'#398ECC', wash:'#E8F3FD', edge:'#BED9ED'},
  {ink:'#4D958B', wash:'#E8F5F0', edge:'#C0DDD5'},
  {ink:'#8874B6', wash:'#F0EAF9', edge:'#D8CCEC'},
  {ink:'#AE875E', wash:'#FAF0E3', edge:'#E8D6BF'},
  {ink:'#A87891', wash:'#F8ECF2', edge:'#E6CDDA'},
];
const PATTERNS = ['dots','diagonal','crosses'] as const;

function texture(index:number) {
  const chapterIndex=Math.max(0,Math.floor(index));
  const palette=PALETTES[chapterIndex%PALETTES.length];
  const pattern=PATTERNS[chapterIndex%PATTERNS.length];
  const mark=pattern==='dots'
    ? `<circle cx="12" cy="12" r="1.5" fill="${palette.ink}"/>`
    : pattern==='diagonal'
      ? `<path d="M-6 6 6-6M0 24 24 0M18 30 30 18" fill="none" stroke="${palette.ink}" stroke-width="1.15"/>`
      : `<path d="m8 8 8 8m0-8-8 8" fill="none" stroke="${palette.ink}" stroke-width="1.35" stroke-linecap="round"/>`;
  const svg=`<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24">${mark}</svg>`;
  return {palette,pattern,url:`url("data:image/svg+xml,${encodeURIComponent(svg)}")`};
}

/** One regular pattern per chapter; real source evidence never receives it. */
export const DailyInfoCard:React.FC<{
  children:React.ReactNode; toneIndex?:number; kind?:'overview'|'summary';
  active?:boolean; style?:React.CSSProperties; contentStyle?:React.CSSProperties;
  chapter?:string;
}> = ({children,toneIndex=0,kind='summary',active=false,style,contentStyle,chapter}) => {
  const {palette:p,pattern,url}=texture(toneIndex);
  return <div data-daily-info-card={kind} data-overview-chapter={chapter} data-card-pattern={pattern} style={{
    position:'relative',isolation:'isolate',overflow:'hidden',borderRadius:16,
    border:`1px solid ${p.edge}`,boxShadow:active?'0 10px 28px #3259770c':'0 8px 24px #32597708',...style,
    backgroundColor:p.wash,
  }}>
    <div aria-hidden style={{position:'absolute',inset:0,pointerEvents:'none',zIndex:0,
      backgroundImage:url,backgroundSize:'24px 24px',opacity:kind==='overview'?.13:.09}}/>
    <div style={{position:'relative',zIndex:1,minWidth:0,...contentStyle}}>{children}</div>
  </div>;
};
