/* 独立 Canvas / Remotion 共用绘制接口。所有运动由绝对帧计算。 */
(function(G){
const clamp=x=>Math.min(1,Math.max(0,x)),ease=x=>1-(1-clamp(x))**3,sm=x=>clamp(x)**2*(3-2*clamp(x)),lerp=(a,b,k)=>a+(b-a)*k;
function draw(c,p,frame,media={}){
 const {width:w,height:h}=p,t=frame/24,i=p.shots.findLastIndex(s=>s.at<=t),s=p.shots[i],u=t-s.at,d=(p.shots[i+1]?.at??p.duration)-s.at;
 const ramp=(a,b,x=t)=>sm((x-a)/(b-a)),gate=(a,b,r=.22)=>ramp(a,a+r)*(1-ramp(b-r,b));
 function scope(fn){c.save();try{fn()}finally{c.restore()}}
 function group(x,y,r,z,fn){scope(()=>{c.translate(x,y);c.rotate(r);c.scale(z,z);fn()})}
 function alpha(a,fn){if(a>0)scope(()=>{c.globalAlpha*=clamp(a);fn()})}
 function box(x,y,W,H,color,round=0){c.fillStyle=color;c.beginPath();c.roundRect(x,y,W,H,round);c.fill()}
 function oval(x,y,r,b,color,rot=0){c.fillStyle=color;c.beginPath();c.ellipse(x,y,r,b,rot,0,Math.PI*2);c.fill()}
 function line(ps,col,width=2,progress=1){if(progress<=0||ps.length<2)return;
  let left=clamp(progress)*(ps.length-1);c.beginPath();c.moveTo(...ps[0]);
  for(let j=1;j<ps.length&&left>0;j++,left--){let k=clamp(left);c.lineTo(lerp(ps[j-1][0],ps[j][0],k),lerp(ps[j-1][1],ps[j][1],k))}
  c.lineCap='round';c.lineJoin='round';c.strokeStyle=col;c.lineWidth=width;c.stroke()}
 const sans='"Microsoft YaHei","Noto Sans SC","PingFang SC",sans-serif';
 function txt(str,x,y,size,col='#fff',weight=700,align='left',spacing=0,font=sans){
  c.font=weight+' '+size+'px '+font;c.textAlign=align;c.textBaseline='middle';c.letterSpacing=spacing+'px';c.fillStyle=col;c.fillText(str,x,y)}
 function reveal(k,x,y,W,H,fn,dir='x'){if(k<=0)return;scope(()=>{c.beginPath();c.rect(x,y,W*(dir==='x'?clamp(k):1),H*(dir==='y'?clamp(k):1));c.clip();fn()})}
 function grad(x,y,a,b,...stops){let g=c.createLinearGradient(x,y,a,b);stops.forEach((s,j)=>g.addColorStop(j/(stops.length-1),s));return g}
 function cover(id,x=0,y=0,W=w,H=h,z=1,fx=.5,fy=.5,r=0){
  let m=media[id];if(!m)throw Error('缺画面 '+id);let a=m.videoWidth||m.width,b=m.videoHeight||m.height,scale=Math.max(W/a,H/b)*Math.max(1,z);
  scope(()=>{c.beginPath();c.roundRect(x,y,W,H,r);c.clip();c.drawImage(m,x+(W-a*scale)*clamp(fx),y+(H-b*scale)*clamp(fy),a*scale,b*scale)})}
 function focus(id,x,y,W,H,depth=1){scope(()=>{c.filter='blur(8px) brightness(.46)';cover(id,-16,-16,w+32,h+32)});scope(()=>{c.beginPath();c.roundRect(x,y,W,H,16);c.clip();cover(id,0,0,w,h,depth,(x+W/2)/w,(y+H/2)/h)})}
 const api={c,t,w,h,i,s,u,d,k:sm(u/d),frame,scope,group,alpha,box,oval,line,txt,reveal,grad,cover,focus,clamp,sm,ease,lerp,ramp,gate,media};
 c.save();c.setTransform(1,0,0,1,0,0);c.fillStyle='#101212';c.fillRect(0,0,w,h);p.draw(api);c.restore();
 c.save();c.fillStyle='rgba(15,19,23,.56)';c.font='500 16px '+sans;c.textAlign='right';c.textBaseline='middle';c.letterSpacing='1px';c.beginPath();c.roundRect(w-118,h-45,97,28,6);c.fill();c.fillStyle='#fff';c.fillText('概念样片',w-131+97,h-31);c.restore();
}
G.directorFrame=draw
})(globalThis);
