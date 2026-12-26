// All positions use the existing 1080-wide content space. The outer camera preserves the title and subtitles.
function excerptStage(s,a,k,u){
 const q=fitPic(a,540,515-265*k,1034,1100-550*k);
 mark(area(q,s.rect),sm(sat((u-.13)/.25)));
 const z=sm(sat((u-.26)/.23)),r=area(q,s.rect);
 if(z>0)alpha(z,()=>at(lerp(r[0]+r[2]/2,540,z),lerp(r[1]+r[3]/2,806,z),.48+.52*z,-.015*(1-z),()=>{
  fitPic(a,0,0,1030,401,30,true,s.rect)
 }))
}
function sheetArt(w,h,ink,cover=false){
 glossy(-w/2,-h/2,w,h,26,cover?lin(-w/2,-h/2,w/2,h/2,'#6094ff',B,'#1832ad'):W,.72);
 if(cover){
  box(-w/2+27,-h/2,14,h,6,'#1027827a');box(-w/2+47,-h/2,4,h,2,'#ffffff75');
  glyph(7,0,-34,87,W);box(-w*.23,79,w*.46,12,6,'#ffffffcf');box(-w*.14,111,w*.28,9,5,C)
 }else{
  box(-w*.39,-h*.38,w*.32,h*.055,6,ink);
  for(let i=0;i<7;i++)box(-w*.39,h*(-.24+.088*i),w*[.72,.78,.48,.73,.66,.76,.42][i],h*.026,5,i===3?ink:'#c5d2ec')
 }
}
function extraStage(s){
 const u=t/D,m=s.items,e=(a,b)=>sm(sat((u-a)/(b-a))),rise=e(0,.18);
 const pad=(txt,x,y,w=400,c=I)=>tag(txt,x,y,w,c,W,38);
 const dot=(x,y,c)=>{halo(x,y,56,c+'55');ball(x,y,13,c,W,4)};
 const step=(y,labels,sel)=>{
  const w=944/labels.length;
  labels.forEach((v,i)=>{
   let x=540+(i-(labels.length-1)/2)*w,z=1-sm(sat(abs(i-sel)));
   box(x-w*.477,y-49,w*.954,98,28,'#ffffffd4');alpha(z,()=>box(x-w*.477,y-49,w*.954,98,28,B));
   label(v,x,y,39,z>.5?W:I,700,w-50)
  })
 };
 if(N===38){
  const reverse=s.mode==='assemble',v=reverse?1-u:u,k=sm(sat((v-.24)/.56)),cut=sm(sat((v-.22)/.22));
  const surface=memo('cover38',428,500,()=>at(214,250,1,0,()=>sheetArt(418,490,B,true)));
  const page=memo('page38',424,494,()=>at(212,247,1,0,()=>sheetArt(414,484,B)));
  at(540,473+(1-rise)*86,.92+.08*rise,-.09-.09*k,()=>{
   for(let i=0;i<9;i++){
    const v=i/8,dx=lerp(-18+36*v,-219+438*v,k),dy=lerp(32-64*v,96-192*v,k);
    at(dx,dy,1,lerp(-.02,.48*(v-.5),k),()=>{
     shade(.45,()=>box(-202,-240,407,484,26,'#18366b54'));
     plane(i===8?surface:page,-.35-.28*k,0)
    })
   }
   at(-202-142*cut,-14+150*cut,.96,-.35*cut,()=>{glossy(-23,-231,46,462,13,lin(-23,0,23,0,'#142f90',B,'#619dff'));for(let j of [-160,151])box(-20,j,40,6,3,A)});
   if(cut>0&&cut<1){line([[-166,-248],[-166,-248+480*cut]],A,7);dot(-166,-248+480*cut,A)}
  });
  step(968,m,e(.21,.39)+e(.51,.76))
 }
 if(N===39){
  const scan=e(.14,.73),split=e(.63,.91);
  at(540-184*split,468+38*(1-rise),.9+.1*rise-.26*split,-.085*split,()=>{
   sheetArt(546,646,'#7089ad');
   clip(-273,-323,546,646,24,()=>{
    clip(-273,-323,546,Math.max(.01,646*scan),0,()=>{sheetArt(546,646,B);box(-273,-323,546,646,20,'#5acbff1a')});
    let y=-323+646*scan;
    if(scan>0&&scan<1){box(-273,y-140,546,140,0,lin(0,y-140,0,y,'#39e8ff00','#36d8ffae'));box(-273,y-5,546,9,3,'#118fc5')}
   })
  });
  alpha(1-split,()=>{for(let i of [-1,1])for(let j of [-1,1])line([[540+i*244,468+j*364],[540+i*313,468+j*364],[540+i*313,468+j*293]],B,9)});
  alpha(split,()=>at(794+96*(1-split),480,.84+.16*split,.038,()=>{glossy(-181,-221,362,442,36,W);app(1,0,-74,148);label('Aa',0,97,95,B,800,260);lightSweep(-180,-220,360,440,e(.71,.99))}));
  step(968,m,e(.09,.27)+e(.61,.81))
 }
 if(N===40){
  const left=228,right=852;
  for(let j=-2;j<=2;j++){
   const wire=cubic([left,465],[372,465+j*126],[715,465+j*126],[right,465]);
   path(wire,1,'#adc7f1',5);
   for(let i=0;i<3;i++){
    let z=(u*1.32+i/3+j*.042+1)%1;
    path(wire,z,j===0?B:'#4b88fb',8,false,max(0,z-.127));
    const [x,y]=wire(z);dot(x,y,j===0?B:'#4887ff')
   }
  }
  for(let i=0;i<2;i++){
   const x=i?right:left,y=465,r=e(i*.08,.2+i*.08);
   at(x,y+48*(1-r),.78+.22*r,0,()=>{
    glossy(-118,-125,236,250,55,W);app(i?7:0,0,0,172,i?'#00a99b':B)
   });
   pad(m[i],x,764,395,i?'#087968':I)
  }
 }
 if(N===41){
  const lock=e(.2,.39),unlock=e(.56,.74),x=540;
  for(let j of [0,1]){
   let y=265+j*409,k=j?unlock:lock,col=j?'#0a9a7d':'#e4614e';
   glossy(60,y-137,960,274,42,W,.62);
   label(m[j],243,y,49,I,800,302);
   line([[412,y],[929,y]],'#dae4f5',8);
   let z=j?e(.4,.87):e(.06,.29)*.41;
   if(z>0)line([[412,y],[412+517*z,y]],col,8);
   dot(412+517*z,y,col);
   at(x+115,y,1,0,()=>{
    box(-12,-92,24,184,12,'#e3edff');
    for(let d of [-1,1])box(-13,d<0?-95:70*(j?k:0),26,95-70*(j?k:0),12,col)
   });
   alpha(k,()=>at(926,y,1,0,()=>{ball(0,0,49,col);if(j)glyph(3,0,0,33,W);else for(let d of [-1,1])line([[-18,d*18],[18,-d*18]],W,8)}))
  }
  glyph(6,340,954,48,B);label(m[2],601,954,55,I,800,401)
 }
 if(N===42){
  const reduce=s.mode==='reduce',merge=reduce?e(.32,.82):1-e(.09,.76);
  const page=memo('duplicate42',200,242,()=>at(100,121,1,0,()=>sheetArt(190,232,B)));
  for(const j of [0,3,4,7,8,11,1,2,9,10,5,6]){
   let col=j%4,row=floor(j/4),v=sm(sat(merge*1.4-.4*rand(j+3)));
   let x=540+(col-1.5)*235*(1-v),y=472+(row-1)*267*(1-v);
   at(x,y,1+v*1.23,(col-1.5)*.023*(1-v),()=>{shade(.56,()=>box(-88,-104,176,227,20,'#13275655'));g.drawImage(page,-100,-121)})
  }
  if(reduce){let a=e(.74,.92);alpha(a,()=>{ball(715,653,58*a,S,W,6);glyph(3,715,653,36,W)})}
  step(977,m,reduce?e(.41,.75):e(.27,.64))
 }
 if(N===43){
  for(let j of [0,1]){
   let k=j?e(.28,.52):.68+.32*rise,x=283+j*514;
   alpha(k,()=>at(x,511+102*(1-k),.94+.06*k,0,()=>{
    glossy(-239,-331,478,662,48,j?lin(0,-330,0,330,'#5086ff',B,'#123bb4'):W);
    label(m[j*2],0,-229,46,j?W:'#475574',700,390);
    const color=j?W:B;
    if(s.variant==='search'){
     if(!j){for(let i=-2;i<=2;i++)at(i*24,8,.67,i*.19,()=>sheetArt(193,248,B))}
     else{glyph(1,14*cos(u*T),10*sin(u*T),110,color);star(92,-67,24,A)}
    }else{
     glyph(j?6:0,0,0,105,color);arc(0,0,128,-PI/2,-PI/2+T*.91*k,j?C:'#94b2ff',6)
    }
    label(m[j*2+1],0,221,55,j?W:I,800,416);
    lightSweep(-236,-330,472,660,e(.32*j,.47+.32*j))
   }))
  }
  alpha(e(.27,.5),()=>{ball(540,512,52,I,W,5);line([[523,512],[555,512],[543,500],[555,512],[543,524]],W,7)})
 }
 if(N===44){
  let k=e(.12,.42),a=imgs[0],q=fitPic(a,540,515-321*k,1030,1078-650*k);
  s.rects.forEach((r,i)=>{
   let h=area(q,r),progress=e(.19+i*.29,.45+i*.29);
   mark(h,e(.09+i*.29,.26+i*.29),i===1);
   if(!progress)return;
   let cy=594+319*i,x=540;
   alpha(sm(sat((progress-.62)/.38)),()=>at(x,cy+40*(1-progress),.88+.12*progress,.025*(1-progress),()=>{
    glossy(-513,-140,1026,280,37,W,.74);
    box(-481,-101,10,202,5,i?S:B);
    const height=min(170,792*r[3]*a.height/(r[2]*a.width));
    if(height>=46&&m[i].length<22){
     fitPic(a,30,0,821,203,13,false,r);
    }else{
     const lines=planner.lines(m[i],14);
     lines.forEach((c,j)=>label(c.text,35,(j-(lines.length-1)/2)*64,49,i?'#087968':I,800,824))
    }
    ball(-415,0,30,i?S:B);num(i+1,-415,0,33,W);lightSweep(-510,-137,1020,274,e(.32+i*.29,.54+i*.29))
   }))
  })
 }
}
