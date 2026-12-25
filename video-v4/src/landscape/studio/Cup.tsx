import {blue} from './Kit';
const coral='#de582e';
export const Cup=({i}:{i:number})=>{
 const id='cup'+i;
 return <g>
 <defs>
    {[[id,'#d2b69a','#fff6e3','#f4e4cc','#c09a7a'],[id+'b','#103f98','#3587fa','#1661d3','#123b8d'],[id+'r','#a43221','#ff8c64','#f7653a','#bd3d22'],[id+'l','#102131','#506277','#293849','#132133']].map(([k,...colors])=><linearGradient key={k} id={k}>{colors.map((c,j)=><stop stopColor={c} key={c} offset={[0,.32,.71,1][j]}/>)}</linearGradient>)}
    <radialGradient id={id+'s'}><stop stopColor="#583519" stopOpacity=".4"/><stop offset="1" stopColor="#613510" stopOpacity="0"/></radialGradient>
   </defs>
   <ellipse cx="112" cy="284" rx="116" ry="19" fill={'url(#'+id+'s)'}/>
   <path d="M19 49L43 274Q47 294 112 294Q177 294 181 274L205 49Z" fill={'url(#'+id+')'} stroke="#c6ab91" strokeWidth="2"/>
   <path d="M19 50Q112 74 205 50L201 77Q108 94 22 77Z" fill="#55300f" opacity=".15"/>
   <path d="M25 105 Q112 126 199 105L187 222 Q112 244 37 222Z" fill={'url(#'+id+(i?'r':'b')+')'}/>
   <g transform="translate(112 173) rotate(26)"><ellipse rx="27" ry="36" fill="#fff8df"/><path d="M1 -36Q-19 -15 0 2T0 36" fill="none" stroke={i?coral:blue} strokeWidth="6"/></g>
   <path d="M15 38L23 17 Q31 4 112 4T201 17L209 38Z" fill={'url(#'+id+'l)'}/>
   <ellipse cx="112" cy="18" rx="88" ry="13" fill="#3c4b5f"/><ellipse cx="112" cy="18" rx="74" ry="9" fill="#233444"/>
   <path d="M8 40Q112 59 216 40L220 59Q112 83 4 59Z" fill={'url(#'+id+'l)'}/>
   <path d="M10 40Q112 59 214 40" fill="none" stroke="#919dab" strokeWidth="3"/>
  </g>;
};
