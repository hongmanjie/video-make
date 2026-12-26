let imgs=[],shot,avatar,poster,sceneKey,wallImage,wallSession,backgroundName;
const walls=require('./background.cjs');
async function wallpaper(frame){wallImage=await wallSession.shot(backgroundName,frame)}
const lightWall=()=>backgroundName?.startsWith('mac-');
function paintWall(){if(wallImage)g.drawImage(wallImage,0,0,1080,1920);else bg()}
function fitPic(pic,cx,cy,mw,mh,r=26,shadow=true,crop=null){
 let [a,b,v,h]=crop||[0,0,1,1],sw=v*pic.width,sh=h*pic.height,k=min((mw-24)/sw,(mh-24)/sh),w=sw*k,z=sh*k,x=cx-w/2,y=cy-z/2;
 if(shadow)glossy(x-12,y-12,w+24,z+24,r+12,W,.86);
 // Contain the full source. Limit corner rounding on dense excerpts.
 clip(x,y,w,z,min(14,r),()=>g.drawImage(pic,a*pic.width,b*pic.height,sw,sh,x,y,w,z));return [x,y,w,z]
}
imageCard=(i,w=840,h=600)=>memo('card'+i+w+h,w,h,()=>{box(0,0,w,h,38,W);fitPic(imgs[i%imgs.length],w/2,h/2,w-16,h-16,20,false)});
sourceCard=()=>imageCard(0,860,660);
function area(rect,r){return [rect[0]+r[0]*rect[2],rect[1]+r[1]*rect[3],r[2]*rect[2],r[3]*rect[3]]}
function mark(q,u,outline=false){let [x,y,w,h]=q;if(u<=.001)return;save(()=>{g.globalCompositeOperation='multiply';box(x,y,w*u,h,min(9,h*.19),outline?'#2669e817':'#ffdc65bc',outline?B:null,3)})}
function evidenceStage(s){
 const u=t/D,k=sm(sat((u-.17)/.26)),l=sm(sat((u-.4)/.21)),a=imgs[0],w=1036,h=1110;
 if(N===12&&s.rect){excerptStage(s,a,k,u);return}
 if(N===9||N===12){
  let v=out(0,.78),sc=.96+.04*v;
  at(540,515+52*(1-v),sc,0,()=>{let q=fitPic(a,0,0,1054,h);if(s.rect)mark(area(q,s.rect),sm(sat((u-.34)/.28)))});
 }else if([10,11,37].includes(N)){
  let tri=N===11;let move=tri?l:0;
  at(540,515-275*k-59*move,1,-.014*k,()=>fitPic(a,0,0,w-70*k,h-596*k-120*move));
  imgs.slice(1).forEach((im,j)=>{let v=j?l:k,cy=tri?(j?902:550+180*(1-l)):795;
   alpha(v,()=>at(540,cy+140*(1-v),.91+.09*v,j?-.014:.013,()=>{
    fitPic(im,0,0,w,tri?315:444);
    if(s.items)tag(s.items[j+(tri?0:1)],0,tri?-159:-227,325,B,W,34)
   }))});
  if(N===37)alpha(k,()=>tag(s.items[0],540,-23,325,I,W,34))
 }else{
  let q;
  if(s.independent&&s.scopeImages?.length>1){alpha(1-k,()=>{q=fitPic(a,540,515-k*300,w-46*k,h-635*k)})}
  else q=fitPic(a,540,515-k*300,w-46*k,h-635*k);
  if(s.independent&&s.scopeImages?.length>1){
   alpha(k,()=>{
    const n=s.scopeImages.length,cw=1010/n;
    s.scopeImages.forEach((im,i)=>{const x=540+(i-(n-1)/2)*cw;
     fitPic(im,x,215,cw-8,446,20);
     ball(x,430,23,I);num(i+1,x,430,27,W)
    })
   })
  }
  if(s.rect&&q)mark(area(q,s.rect),sm(sat((u-.14)/.17)),N===36);
  if(!k)return;
  let entry=sm(sat((u-.32)/.16));alpha(entry,()=>at(540,790+144*(1-entry),.95+.05*entry,0,()=>{
   if(N===33){
    const items=planner.lines(s.quote,15);
    let height=items.length*77+82;
    fitPic(a,0,-215,994,148,16,true,s.rect);
    glossy(-505,-64,1010,height,39,W);box(-473,-20,9,height-88,4,B);
    items.forEach((x,i)=>label(x.text,-429,13+i*77,57,I,700,890,'left'))
   }
   if(N===36){
    fitPic(a,0,-51,1010,445,25,true,s.rect);
    tag('横轴  '+s.xAxis,-255,232,487,I,W,32);tag('纵轴  '+s.yAxis,255,232,487,B,W,32)
   }
   if(N===34||N===35){
    let top=-289,dy=469/s.rows.length,mx=N===34?max(...s.rows.map(r=>r[1])):0;
    glossy(-516,top,1032,588,40,W,.9);
    tag(s.unit,0,top+51,570,I,W,39);
    s.rows.forEach(([name,val],i)=>{
     let yy=top+110+dy*i,progress=sm(sat((u-.32-i*.085)/.22)),accent=N===34?val===mx:i===(s.emphasis??0);
     alpha(progress,()=>{if(N===35)box(-488,yy+6,976,dy-12,15,accent?'#e2eaff':'#f3f6fc');
      let y=yy+dy*(N===34?.31:.5);
      if(s.independent){y-=19;label((s.scopeImages?.length>1?'['+(s.fileIndex[i]+1)+']  ':'')+s.scopes[i],-448,y+46,30,'#415a82',600,895,'left')}
      label(name,-448,y,44,I,700,625,'left');label(String(val),448,y,48,accent?B:I,800,254,'right');
      if(N===34){box(-448,yy+dy*.69,896,dy*.19,12,'#e4ecfa');if(val>0)box(-448,yy+dy*.69,896*progress*val/mx,dy*.19,12,accent?B:'#87abfa')}
     })
    })
   }
  }))
 }
}
function ratioStage(s){
 let u=raw(.16,2.18),k=sm(u);
 seq(100,i=>{let x=176+(i%10)*80,y=108+floor(i/10)*71,v=sat(u*1.4-i*.004);
 human(x,y+23*(1-v),49,i<round(k*s.percent)?B:'#c4d3ee')});
 [s.percent,100-s.percent].forEach((v,i)=>{num(round(v*k)+'%',287+506*i,882,92,i?I:B,425);label(s.items[i],287+506*i,983,44,I,700,417)})
}
function dates(m){
 for(let i=0;i<3;i++){
 let y=179+i*328,k=out(.1+i*1.12,.77);
 if(i<2)line([[138,y],[138,y+328*p(.42+i*1.12,.93)]],C,6);
 alpha(k,()=>{ball(138,y,28*k,C);ball(138,y,13,I);
 at(589+135*(1-k),y,1,0,()=>{glossy(-353,-127,731,254,36,W);label(m[i*2],-289,-54,41,B,700,568,'left');label(m[i*2+1],-289,40,61,I,800,637,'left')})})
 }
}
function runScene(s){
 if(N>=38)extraStage(s);else if(N<=4)numbers();else if(N<=8)pictures();else if(N<=12||N>=33)evidenceStage(s);
 else if(N===13)ratioStage(s);else if(N<=16)charts();else if(N<=20)rounds(N,s.items);
 else if(N<=24||N===32)wave(N,s.items);else if(N<=28)space();else if(N===30)dates(s.items);else concept();
}
const anchors={1:.67,2:.19,4:.48,5:.337,6:.235,8:.39,9:.11,10:.428,12:.34,14:.597,16:.68,18:.699,22:.54,24:.72,25:.18,27:.22,29:.64,31:.81,33:.14,34:.64,35:.37,37:.27,38:.42,39:.5,40:.55,41:.67,42:.63,43:.49,44:.32};
function timing(s){let anchor=anchors[s.type]??.5;if(s.type===34)anchor=.52+.085*s.rows.findIndex(r=>r[1]===max(...s.rows.map(x=>x[1])));let target=s.focus==null?anchor:min(.91,max(.09,s.focus/s.frames));return {anchor,target}}
function picture(s,j){
 N=s.type;D=N<=32?list[N-1].duration:4;
 let u=j/s.frames,{anchor,target}=timing(s);
 t=D*(u<target?u*anchor/target:anchor+(u-target)*(1-anchor)/(1-target));
 dark=[1,2,3,4,8,15,20,21,22,24,28,29,30,31,32].includes(N);
 fg=dark?W:I;dim=dark?'#abc0e6':'#526787';edge=dark?'#ffffff32':'#193b8127';main=dark?C:B;
 paintWall();
 const frontLight=wallImage?lightWall():!dark;
 let gap=project.plan.title.length===1?0:1;
 project.plan.title.forEach((x,i)=>label(x,540,262-gap*52+i*109,i?77:82,i?(frontLight?I:W):(frontLight?B:C),800,888));
 const panel=wallImage&&frontLight===dark&&![2,5,6,7,8,9,10,11,12,25,26,27,28,33,34,35,36,37].includes(N);
 if(panel)shade(1,()=>box(90,461,900,938,53,dark?lin(90,461,990,1399,'#101c43','#0c1740','#09132a'):'#f8fbfff5'));
 save(()=>{g.translate(540,932);const scale=panel?.775:.837;g.scale(scale,scale);g.translate(-540,-518);
 if(panel){g.beginPath();g.roundRect(-40,-90,1160,1210,68);g.clip()}runScene(s)});
 if([15,24,31].includes(N))label('示意图',540,1430,31,frontLight?'#456385':'#b4c4e6',600,300);
 const cap=project.caps.find(c=>c.start<=s.start+j&&c.end>s.start+j);
 if(cap){
 let h=cap.lines.length*70+38;g.font='700 54px "Microsoft YaHei"';
 let w=min(904,max(325,...cap.lines.map(x=>g.measureText(x).width+90)));
 shade(.6,()=>box(540-w/2,1571-h/2,w,h,31,frontLight?I:'#f9fbff'));
 cap.lines.forEach((x,i)=>label(x,540,1571+70*(i-(cap.lines.length-1)/2),54,frontLight?W:I,700,w-69))
 }
}
function ending(j){
 dark=false;paintWall();const u=j/30,k=pop(.04,.67,u)*(1-p(3.19,.4,u)),q=p(1.51,.22,u);
 at(540,944,k,0,()=>{glossy(-419,-129,838,258,86,'#eceaff',1.2);
 clip(-376,-86,172,172,86,()=>g.drawImage(avatar,-376,-86,172,172));
 label('关注我',-161,-36,69,I,800,370,'left');label('点一下，跟上AI新变化',-164,51,38,I,700,390,'left');
 let z=1-.16*sin(PI*raw(1.39,.3,u));at(305,0,z,0,()=>{ball(0,0,66,q>.5?S:B);if(q<.5){line([[-26,0],[26,0]],W,9);line([[0,-26],[0,26]],W,9)}else line([[-26,1],[-6,19],[28,-20]],W,9)});
 let a=p(1.49,.59,u);alpha(1-a,()=>arc(305,0,65+90*a,0,T,C,7));
 let click=p(.65,.81,u)-p(1.58,.68,u);
 alpha(click,()=>at(305+64*(1-click),226*(1-click),1,-.3,()=>{let pts=[[0,0],[8,79],[29,57],[54,107],[71,99],[47,50],[75,46],[0,0]];line(pts,W,11);line(pts,I,1,true)}))
 })
}
