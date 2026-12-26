const {createCanvas}=require('@napi-rs/canvas'),fs=require('fs');
module.exports=()=>{
for(const [f,body] of Object.entries({'script.txt':"同一张图，怎么让人一眼看懂重点？先看完整的画面，再把需要比较的数字放在一起。最后看这两张卡片，翻过去的时候，只响一次。",'board.json':fs.readFileSync('example.json')}))if(!fs.existsSync('tests/input/'+f))fs.writeFileSync('tests/input/'+f,body);
let sets=['横向对比','方案甲','方案乙','方案丙'];
for(let [i,name] of sets.entries()){
 let cv=createCanvas(1024,700),c=cv.getContext('2d'),colors=['#164def','#24aa96','#5956cc','#2c6692'];
 c.fillStyle='#eff5ff';c.fillRect(0,0,1024,700);
 c.fillStyle=colors[i];c.fillRect(0,0,1024,136);c.fillStyle='#ffffff';c.font='bold 54px "Microsoft YaHei"';c.fillText(name+'   /   演示数据',52,89);
 c.fillStyle='#13233b';c.font='bold 48px "Microsoft YaHei"';c.fillText('同一条件下，比较三组任务完成率。',46,221);
 c.font='bold 40px "Microsoft YaHei"';c.fillText('完成率 (%)',44,306);
 [30,50,80].forEach((v,j)=>{let h=v*3.1,x=232+j*260;c.fillStyle=colors[i];c.fillRect(x,604-h,127,h);c.fillStyle='#13233b';c.fillText(v+'%',x+25,585-h);c.fillText(sets[j+1],x,664)});
 c.fillRect(153,344,3,263);c.fillRect(153,604,779,3);fs.writeFileSync('tests/input/'+i+'.png',cv.toBuffer('image/png'))
}
}
