const {createCanvas,loadImage}=require('@napi-rs/canvas'),{files,write}=require('./plan.cjs'),fs=require('fs');
module.exports=async home=>{
 const dir=home+'/qa/',names=files(home),data=[];
 if(!names.length)throw Error('input 缺少 PNG/JPG/WebP 图片');
 for(const [i,name] of names.entries()){
 const im=await loadImage(home+'/input/'+name);
 const scale=Math.min(1,1600/im.width,2300/im.height),w=Math.round(im.width*scale),h=Math.round(im.height*scale);
 const cv=createCanvas(w+108,h+108),g=cv.getContext('2d');
 g.fillStyle='#132345';g.fillRect(0,0,w+108,h+108);g.translate(54,54);g.drawImage(im,0,0,w,h);
 g.font='bold 15px Arial';g.textAlign='center';g.textBaseline='middle';g.fillStyle='#ffffff';
 for(let j=0;j<=10;j++){
  let x=w*j/10,y=h*j/10;
  g.fillText(j*10+'%',x,-20);g.fillText(j*10+'%',x,h+24);
  g.fillText(j*10+'%',-26,y);g.fillText(j*10+'%',w+26,y);
  g.strokeStyle='#0961c672';g.setLineDash([5,5]);g.beginPath();g.moveTo(x,0);g.lineTo(x,h);g.moveTo(0,y);g.lineTo(w,y);g.stroke()
 }
 let proof='grid-'+(i+1)+'.png';fs.writeFileSync(dir+proof,cv.toBuffer('image/png'));
 data.push({name,width:im.width,height:im.height,proof})
 }
 write(dir+'images.json',data);require('./director.cjs').inspect(home,names);console.log(data)
}
