const sc=[[0,'沿线滑行','原本亮着的直段，跟到转角'],[1.16,'停在接头','两侧亮，中间留一段暗区'],[3.4,'水平抽样','单独看一条直段，问题出画'],[6.28,'顶视推近','按实际灯槽组合两边，观察灯珠'],[9.48,'就位','磨砂罩面覆下，视线停在斜接缝'],[11.32,'退两步','完整轮廓留在视野内'],[13.88,'对准尺寸线','标出灯槽两边，再框取转角照片'],[18.25,'留看','把尺寸与角部特写放在一起']];
const cap=[[0,'灯带明明亮着'],[1.16,'怎么一到拐角'],[2.32,'就暗了一截？'],[3.4,'要是只看一段直的'],[4.68,'还真看不出来'],[6.28,'打样时'],[7.04,'让厂家照着你的灯槽'],[8.64,'做个转角'],[9.48,'盖上灯罩'],[10.44,'看看接缝'],[11.32,'再退两步'],[12.2,'看整条光顺不顺'],[13.88,'找灯带厂问样'],[15.4,'记得带上灯槽尺寸'],[16.92,'和转角照片']];
globalThis.film={width:720,height:1280,duration:24,evidence:'灯带明明亮着',audience:'按图向工厂打样的采购和设计师',goal:'把灯槽尺寸与转角照片一并发给厂家，索取转角样',motif:'一条光线在拐角中断，再换成转角样检视',limits:'不对应实测，不演示品牌性能或给出虚构尺寸',reference:'原创二维几何示意，统一顶视图，先合罩再后退',proof:'直段无法观察接缝，转角样可近看接缝、远看整条光',shots:sc.map(([at,camera,action])=>({at,camera,action,elastic:at===3.4})),marks:{fit:8.83,cap:10.05,photo:17.56},beds:[[0,24,'studio',-47]],events:[[6.53,'paper',-32,.51,-.18],['fit','clasp',-23,.19,.15],['cap','latch',-19,.25,.09],[11.58,'heel',-33,.2,-.2],[12.06,'heel',-36,.21,.18],[15.55,'pen',-31,.7,-.19],['photo','shutter',-22,.26,.24]],
draw({c,t,i,u,k,w,h,scope,reveal,box,oval,alpha,line,txt,group,ramp,gate,grad,lerp,ease}){
const ink='#f8f3df',mint='#8ee9dd',red='#ffa467',lite='#fffdeb',base='#0a181b';
box(0,0,w,h,grad(0,0,720,1280,'#14272a','#081517','#081011'));
const grid=38;for(let x=18;x<w;x+=grid)for(let y=42;y<h;y+=grid)oval(x,y,1,1,'#ffffff14');
const type=(str,x,y,size,col=ink,weight=500,align='left',sp=0)=>txt(str,x,y,size,col,weight,align,sp);
const title=['拐角为什么会暗？','拐角为什么会暗？','只看直段，够吗？','照着灯槽打样','近看接缝','退后看整条光','问样带上这两样','问样带上这两样'][i];
type('线性照明    /    选样示意',52,82,23,mint,500,'left',2);
type(('0'+[1,1,2,3,4,5,6,6][i])+'   /   06',663,82,21,mint,500,'right');
line([[52,126],[666,126]],'#59817c',1);
type(title,50,213,60,ink,700);
const beam=(p,b,glow=1)=>{
 scope(()=>{c.lineJoin='miter';c.lineCap='butt';const path=(r,col)=>{c.beginPath();p.forEach(([x,y],q)=>q?c.lineTo(x,y):c.moveTo(x,y));c.lineWidth=r;c.strokeStyle=col;c.stroke()};
 path(b+15,'#3e4847');path(b+12,'#98a09c');path(b+8,'#222f31');path(b,'#453e32');
 alpha(glow,()=>{for(const [blur,col] of [[92,'#ffb552aa'],[35,'#ffd491'],[12,'#fff4cb']]){c.shadowBlur=blur;c.shadowColor=col;path(b-1,lite)}c.shadowBlur=0;path(b-7,'#fffef6')})});
};
const dim=(x1,y1,x2,y2,k)=>{if(k<=0)return;let a=lerp(x1,x2,k),b=lerp(y1,y2,k);
 line([[x1,y1],[a,b]],mint,1.6);for(let [x,y] of [[x1,y1],[a,b]])line([[x-7,y+7],[x+7,y-7]],mint,2)};
const target=(x,y,b,col)=>{for(let s of [-1,1])for(let v of [-1,1])line([[x+s*(b-22),y+v*b],[x+s*b,y+v*b],[x+s*b,y+v*(b-22)]],col,3)};
scope(()=>{c.beginPath();c.rect(0,298,w,635);c.clip();
 if(i<2){
 let q=ramp(.15,1.52),x=885-476*q,y=590-72*q;
 group(x,y,-.19,.97+.18*q,()=>{beam([[-1200,0],[0,0],[0,640]],66,0);beam([[-1200,0],[-54,0]],66);beam([[0,60],[0,640]],66)});
 alpha(ramp(1.55,1.91),()=>{target(x-7,y+12,95,red);line([[x-101,y+108],[x-169,y+176],[x-288,y+176]],red,2,ramp(1.83,2.2));alpha(ramp(2,2.3),()=>type('暗 段',x-288,y+222,32,red,700))});
 }else if(t<6.28){
 let z=ramp(3.5,5.65);beam([[65,612],[655,612]],57);
 let x=115+490*z;line([[x,506],[x,717]],mint,2);oval(x,505,5,5,mint);type('直段样',360,784,31,mint,500,'center');
 }else{
 let zoom=ramp(8.9,10.37)*(1-ramp(11.32,12.81)),x=519-106*zoom,y=425+102*zoom;
 const dx=170*(1-ramp(7.45,8.83)),z=1+1.28*zoom,cover=ramp(9.49,10.05);
 group(x,y,0,z,()=>{
 if(t<10.1){
 const raw=(start,end)=>{beam([start,end],33,0);line([start,end],'#d8c89a',20);for(let r=17;r<370;r+=35){let a=lerp(start[0],end[0],r/380),b=lerp(start[1],end[1],r/380);box(a-6,b-6,12,12,'#fff3c1',2);box(a-4,b-4,8,8,'#eba544',1)}};
 raw([-380,0],[0,0]);raw([dx,24+dx],[dx,404+dx]);
 alpha(ramp(9.49,9.85),()=>group(-18*(1-cover),-39*(1-cover),0,1,()=>beam([[-380,0],[0,0],[0,404]],33,cover)));
 }
 if(t>=10.05)beam([[-380,0],[0,0],[0,404]],33);
 if(t>=10.04)line([[-21,21],[21,-21]],'#8d7157a0',1.3);
 });
 alpha(gate(10.23,11.86),()=>{target(x,y,82,mint);type('接缝',x-166,y+154,30,mint,700);line([[x-122,y+122],[x-53,y+86]],mint,2)});
 if(t>=13.88){let a=ramp(14.49,15.65),b=ramp(15.5,16.39);
 dim(139,343,519,343,a);dim(609,425,609,829,b);alpha(a,()=>type('灯槽尺寸',140,513,31,mint,700));
 alpha(ramp(16.89,17.47),()=>{target(519,425,74,red);line([[450,498],[380,585],[277,585]],red,2);type('转角照片',140,587,31,red,700)});
 let close=ramp(18.43,19.33);
 alpha(close,()=>group(256,759,0,.85+.15*close,()=>{
 scope(()=>{c.beginPath();c.rect(-121,-116,242,232);c.clip();box(-121,-116,242,232,'#182327');
 // 沿着灯条逐渐放大接缝，最后停留一秒，便于看清转角。
 let focus=ramp(19.4,23),r=15+29*focus;
 beam([[-160,-r],[r,-r],[r,160]],42+34*focus);
 let cut=24+16*focus;
 line([[r-cut,-r+cut],[r+cut,-r-cut]],'#78542f99',2.5)});
 target(0,0,119,red)}));
 alpha(gate(17.51,17.77,.1)*.44,()=>box(442,348,154,154,'#fff'));
 }
 }
});
if(t<18.25){type(cap.filter(a=>t>=a[0]).at(-1)[1],360,1047,44,ink,700,'center')}
else{type('带上尺寸和照片',360,997,43,ink,600,'center');type('请厂家做个转角样',360,1067,47,mint,700,'center')}
line([[54,1165],[666,1165]],'#415859',2);line([[54,1165],[666,1165]],mint,3,t/24);
type('示意图不代表实际出光效果',52,1211,19,'#95abaa',400);
}}
