// 接住金鱼。点一下水面就能把网移到那一行。蓝鱼只是过客。按固定步长推进。
function pond(canvas,count=5000) {
 const ctx=canvas.getContext("2d"), w=canvas.width,h=canvas.height,span=24*count+640
 let tick=0,net=52,score=0,calls=0
 const fish=Array.from({length:count},(_,i)=>({x:i?(i*283)%span:560,y:i?26+(i*79)%(h-60):128,dx:i?1+(i%3):4,gold:i===0}))
 function move(f) {
   f.x-=f.dx
   if(f.x < -24)f.x+=span
   if(f.gold&&f.x===80&&Math.abs(f.y-net)<15)score++
 }
 function paint(f) {
   calls++
   const x=f.x,y=f.y+Math.round(2*Math.sin(tick*.11+f.y)),gold=f.gold
   ctx.fillStyle=gold?'#b34415':'#205567'
   ctx.beginPath();ctx.ellipse(x,y,15,9,0,0,7);ctx.fill()
   ctx.beginPath();ctx.moveTo(x+8,y);ctx.lineTo(x+21,y-8);ctx.lineTo(x+20,y+8);ctx.closePath();ctx.fill()
   ctx.fillStyle=gold?'#ffb62f':'#5ca6b2'
   ctx.beginPath();ctx.ellipse(x,y-1,13,7,0,0,7);ctx.fill()
   ctx.fillStyle=gold?'#fc672d':'#3b7c93'
   ctx.beginPath();ctx.ellipse(x+3,y+3,6,2,.4,0,7);ctx.fill()
   ctx.fillStyle='#fff';ctx.fillRect(x-10,y-5,6,6)
   ctx.fillStyle='#162e36';ctx.fillRect(x-10,y-4,4,4)
 }
 function step(n=1) {
   while(n-->0) { tick++; for(const f of fish) move(f) }
 }
 function draw() {
   calls=0
   ctx.fillStyle='#d7f2f1';ctx.fillRect(0,0,w,h)
   ctx.strokeStyle='#accfd2';ctx.lineWidth=2
   for(let i=0;i<21;i++) {let x=(i*137+tick*.35)%w,y=13+(i*47)%(h-25);ctx.beginPath();ctx.moveTo(x,y);ctx.quadraticCurveTo(x+6,y-4,x+14,y);ctx.stroke()}
   for(const f of fish) paint(f)
   ctx.lineWidth=5;ctx.strokeStyle='#a44e36';ctx.beginPath();ctx.moveTo(2,net+24);ctx.lineTo(55,net+6);ctx.stroke()
   ctx.fillStyle='#ffffff55';ctx.beginPath();ctx.arc(80,net,26,0,7);ctx.fill();ctx.stroke()
 }
 const aim=y=>{net=Math.max(8,Math.min(h-8,y))}
 canvas.onpointerdown=e=>aim((e.clientY-canvas.getBoundingClientRect().top)*h/canvas.getBoundingClientRect().height)
 return {step,draw,aim,info:()=>({tick,score,calls,x:fish[0].x,net})}
}
