'use strict'
const {createCanvas,loadImage,GlobalFonts}=require('@napi-rs/canvas');
const fs=require('fs'),path=require('path');
const blue='#1257dc',ink='#0c2346';
const font='public/fonts/SmileySans-Oblique.woff2';
const type=fs.existsSync(font)&&GlobalFonts.registerFromPath(font,'NewsDisplay')?'NewsDisplay':'Microsoft YaHei';
function gradient(g,a,b,c,d,...colors){const l=g.createLinearGradient(a,b,c,d);colors.forEach((x,i)=>l.addColorStop(i/(colors.length-1),x));return l}
function round(g,x,y,w,h,r,fill,stroke,l=2){g.beginPath();g.roundRect(x,y,w,h,r);if(fill){g.fillStyle=fill;g.fill()}if(stroke){g.strokeStyle=stroke;g.lineWidth=l;g.stroke()}}
function back(g,w,h){
 g.fillStyle=gradient(g,0,0,w*.62,h,'#f6fcff','#d5edff','#a7d1ff');g.fillRect(0,0,w,h);
 function band(y0,y1,dx,shade){
  g.beginPath();g.moveTo(-80,h*y0);g.bezierCurveTo(w*.37,h*(y0-.24),w*.69,h*(y1+.5+dx),w+80,h*y1);
  g.lineTo(w+80,h+5);g.lineTo(-80,h+5);g.closePath();
  g.fillStyle=shade;g.fill();g.lineWidth=2.5;g.strokeStyle='#ffffffae';g.stroke()
 }
 const light=g.createRadialGradient(w*.25,h*.32,0,w*.25,h*.32,w*.81);
 light.addColorStop(0,'#ffffffa6');light.addColorStop(1,'#edfbff00');g.fillStyle=light;g.fillRect(0,0,w,h);
 g.save();g.fillStyle='#386db419';for(let x=12;x<w;x+=24)for(let y=12;y<h;y+=24){g.beginPath();g.arc(x,y,1.55,0,Math.PI*2);g.fill()}g.restore();
 band(.83,.38,0,gradient(g,0,h*.5,w,h,'#f3fcff90','#bfdcff90','#6aa7ff'));
 band(.99,.56,-.09,gradient(g,0,h*.6,w*.93,h,'#e6f5ff','#8bc5ff','#397ff1'));
 band(1.12,.71,-.16,gradient(g,0,h*.9,w,h,'#ffffff79','#e5f6ffaa','#8fd1ff'));
 g.save();g.globalAlpha=.38;for(let j=0;j<4;j++){g.beginPath();g.ellipse(w*1.13,h*1.08,w*(.66+.04*j),h*(.58+.04*j),-.63,0,Math.PI*2);g.lineWidth=1.7;g.strokeStyle='#fff';g.stroke()}g.restore()
}
function brand(g,x,y){
 g.save();g.translate(x,y);g.fillStyle=blue;
 for(let i=0;i<3;i++){g.beginPath();g.roundRect(18*i,-12-8*i,12,25+8*i,6);g.fill()}
 g.font='bold 38px "Microsoft YaHei"';g.textBaseline='middle';g.fillStyle=ink;g.fillText('AI 热点',68,-7);g.restore()
}
function head(g,lines,x,y,limit,size,spacing,center=false){
 g.save();g.textBaseline='middle';g.textAlign=center?'center':'left';
 for(let i=0;i<lines.length;i++){
  const s=lines[i];let px=size*(i?1.03:1);g.font=px+'px "'+type+'"';
  const mw=g.measureText(s).width;
  if(mw>limit)px*=limit/mw;
  if(px<size*.6)throw Error('封面第 '+(i+1)+' 行过长，请保留主体和一个重点');
  g.font=px+'px "'+type+'"';g.fillStyle=i?gradient(g,x-limit*.35,y,x+limit*.72,y+spacing,'#1039bb','#1469ec'):ink;
  g.fillText(s,x,y+spacing*i)
 }
 g.restore()
}
async function readMark(file){
 if(!/\.svg$/i.test(file))return loadImage(file);
 let svg=fs.readFileSync(file,'utf8');
 if(/<!ENTITY|<script|<foreignObject|(?:href|src)\s*=\s*["'](?!#)|url\(\s*["']?(?!#)[a-z]+:/i.test(svg))throw Error('Logo 需为本地自包含 SVG');
 svg=svg.slice(svg.indexOf('<svg'));
 const view=svg.match(/viewBox\s*=\s*["']([^"']*)/i)?.[1].trim().split(/[ ,]+/).map(Number);
 if(!view||!(view[2]>0&&view[3]>0))throw Error('SVG 缺少 viewBox');
 const k=1200/Math.max(view[2],view[3]);
 svg=svg.replace(/<svg\b[^>]*>/i,x=>x.replace(/\s(?:height|width)\s*=\s*["'][^"']+["']/gi,'').replace('<svg','<svg width="'+Math.round(k*view[2])+'" height="'+Math.round(k*view[3])+'"'));
 return loadImage(Buffer.from(svg))
}
function tile(g,im,cx,cy,w,h,angle=0,photo=false){
 const x=-w/2,y=-h/2,r=Math.min(w,h)*(photo?.107:.235);
 g.save();g.translate(cx,cy);g.rotate(angle);
 g.save();g.shadowColor='#0b397da5';g.shadowBlur=56;g.shadowOffsetY=55;round(g,x+5,y+14,w-10,h,r,'#8fbdf0');g.restore();
 round(g,x-11,y-9,w+22,h+56,r+12,gradient(g,x,0,x+w,0,'#99caf8','#e6f7ff','#8dbbff','#6093e2','#b4dafe'),'#ffffffcd',3);
 round(g,x-10,y-10,w+20,h+43,r+10,gradient(g,x,y,x+.81*w,y+h,'#ffffff','#d8f4ff','#5f9ced','#c6ebff'),'#ffffffad',3);
 round(g,x-7,y-7,w+14,h+21,r+7,gradient(g,0,y,0,y+h,'#fafdff','#99c6fa'),'#c8e6ff',3);
 round(g,x,y,w,h,r,gradient(g,x,y,x+w,y+h,'#fff','#fff','#e7f3ff'),'white',5);
 const factor=Math.min(w/im.width,h/im.height)*(photo?.979:.919),iw=im.width*factor,ih=im.height*factor;
 round(g,x+3,y+3,w-6,h-6,r-2);g.clip();g.drawImage(im,-iw/2,-ih/2,iw,ih);
 g.restore()
}
function draw(w,h,lines,marks,photo=false){
 const c=createCanvas(w,h),g=c.getContext('2d'),portrait=h>w,wide=marks.length===1&&marks[0].width/marks[0].height>2.15;
 back(g,w,h);brand(g,portrait?86:79,portrait?116:103);
 g.font='151px "'+type+'"';
 const stacked=portrait||wide||marks.length===2||lines.some(x=>g.measureText(x).width>957);
 if(photo){
  const pic=marks[0],ratio=pic.width/pic.height;
  if(portrait||ratio>1.34){
   head(g,lines,w/2,portrait?288:219,portrait?934:1128,portrait?147:118,portrait?164:134,true);
   const scale=Math.min((portrait?909:1040)/pic.width,(portrait?736:405)/pic.height);
   tile(g,pic,w/2,portrait?934:650,pic.width*scale,pic.height*scale,-.048,true)
  }else{
   head(g,lines,71,380,572,140,170);
   const scale=Math.min(495/pic.width,667/pic.height);
   tile(g,pic,950,457,pic.width*scale,pic.height*scale,-.068,true)
  }
  return c
 }
 if(!stacked){
  head(g,lines,68,378,597,144,178);
  tile(g,marks[0],961,456,484,484,-.075,photo)
 }else{
  head(g,lines,w/2,portrait?300:231,portrait?935:1130,portrait?159:145,portrait?176:145,true);
  const mid=portrait?945:675;
  if(wide)tile(g,marks[0],w/2,mid,portrait?899:980,portrait?298:261,-.032);
  else if(marks.length===1)tile(g,marks[0],w/2,mid,portrait?670:385,portrait?670:385,-.055,photo);
  else{
   let size=portrait?414:331,dx=size*.61;
   tile(g,marks[0],w/2-dx,mid-8,size,size,-.086);
   tile(g,marks[1],w/2+dx,mid+8,size,size,.079)
  }
 }
 return c
}
async function render(plan,input,wide,tall){
 const logos=plan.coverLogos||[];
 let names=logos.length?logos:[plan.coverSubject||plan.coverFocus?.source||plan.cover||plan.shots.find(x=>x.images?.length)?.images[0]];
 const files=fs.readdirSync(input,{withFileTypes:true}).filter(x=>x.isFile()).map(x=>x.name);
 if(names.length>2||!logos.length&&!names.every(f=>files.includes(f)&&/\.(png|jpe?g|webp|svg)$/i.test(f)))throw Error('封面需提供本期一至两个标识或一张主体图');
 const marks=await Promise.all(names.map(f=>readMark(logos.length?require('./titles.cjs').logoPath(input,f):path.join(input,f))));
 const rect=plan.coverRect||plan.coverFocus?.rect;
 if(!logos.length&&rect){
  const a=marks[0], [x,y,w,h]=rect,cv=createCanvas(Math.max(1,Math.round(a.width*w)),Math.max(1,Math.round(a.height*h)));
  cv.getContext('2d').drawImage(a,-x*a.width,-y*a.height);marks[0]=cv
 }
 const lines=plan.coverTitle||plan.title;
 for(const [w,h,file] of [[1280,960,wide],[1080,1440,tall]])fs.writeFileSync(file,draw(w,h,lines,marks,!logos.length).toBuffer('image/png'));
 return {layout:'sky-44',lines,assets:names}
}
module.exports={draw,readMark,render};
