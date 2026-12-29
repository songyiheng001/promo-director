import cv2,numpy as np,subprocess as sp,math,time,sys,functools,json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
cv2.setNumThreads(2)
W,H=1280,720
fonts={}
def init_fonts(regular,bold,serif,latin):
 global fonts
 fonts=dict(ser=serif,cn=regular,zh=bold,blk=bold,en=latin,it=latin,num=latin,e=latin)
 font.cache_clear()
@functools.lru_cache(None)
def font(f,z):return ImageFont.truetype(fonts[f],z)
def cl(x):return min(1,max(x,0))
def sm(x):x=cl(x);return x*x*(3-2*x)
def ease(x):return 1-(1-cl(x))**4
def mix(a,b,k):return a+(b-a)*k
def fade(n,a,b,inl=10,out=7):return sm((n-a)/inl)*sm((b-n)/out)
def col(c,a=1):return tuple(bytes.fromhex(c))+(round(cl(a)*255),)
iv='FFF6DA';warm='FFCA82';white='FFFFFF';green='C4FE77';navy='0D2040';blue='254CDD'
def label(s,x,y,z=24,f='cn',c=white,a=1,anchor='mm',spc=0,shade=0):
 if a<=0:return
 ft=font(f,z)
 if spc:
  total=sum(ft.getlength(ch) for ch in s)+spc*(len(s)-1)
  if anchor[0]=='m':x-=total/2
  elif anchor[0]=='r':x-=total
  for char in s:
   label(char,x,y,z,f,c,a,'lm',0,shade);x+=ft.getlength(char)+spc
  return
 if shade:dr.text((x+1,y+2),s,font=ft,fill=col('101718',a*.5),anchor=anchor,stroke_width=1)
 dr.text((x,y),s,fill=col(c,a),font=ft,anchor=anchor)
def ln(pts,c=white,a=1,w=2):dr.line(pts,fill=col(c,a),width=w,joint='curve')
def circ(x,y,r,c,a=1,w=0):
 if w:dr.ellipse((x-r,y-r,x+r,y+r),outline=col(c,a),width=w)
 else:dr.ellipse((x-r,y-r,x+r,y+r),fill=col(c,a))
def hero(s,x,y,z,f,n,a,b,c=iv,gap=6,center=False):
 x=x-(len(s)-1)*(z+gap)/2 if center else x
 for j,ch in enumerate(s):
  u=ease((n-a-2*j)/14);v=sm((b-n)/8)
  label(ch,x+(z+gap)*j,y+(1-u)*28,z,f,c,u*v,shade=1)
def mountainicon(x,y,r,a):
 ln([(x-r,y+r*.42),(x-r*.21,y-r*.56),(x+r*.55,y+r*.42)],iv,a,3)
 ln([(x-r*.10,y+r*.42),(x+r*.46,y-r*.27),(x+r,y+r*.42)],iv,a,3)
 circ(x+.63*r,y-.51*r,r*.105,iv,a)
def tiny(name,c,a=1):
 label(name,1225,53,15,'cn',c,.78*a,'rm',2,1 if c!=navy else 0)
def corner(n,s,c):
 if n<3:return
 label(s,56,51,15,'en',c,sm(n/10)*.92,'lm',3,1)
def zoom(a,z,x=.5,y=.5):
 if z<=1.002:return a
 return cv2.warpAffine(a,np.float32([[z,0,(1-z)*x*W],[0,z,(1-z)*y*H]]),(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)
Y,X=np.mgrid[0:H,0:W].astype(np.float32);X/=W;Y/=H
vign=np.clip(((X-.5)**2+(Y-.5)**2)*.48,0,1)
def luts(kind):
 pts=[[0,22,70,124,195,246,255],[6,23,65,125,203,245,250],[13,30,78,134,194,231,240],[13,30,70,120,190,223,235]] if kind=='mountain' else [[0,22,70,124,195,246,255],[9,24,85,151,220,248,255],[6,17,57,113,188,233,239],[7,15,40,83,141,197,209]]
 return np.array([np.interp(np.arange(256),pts[0],v) for v in pts[1:]],dtype=np.uint8).T.reshape(1,256,3)
def grade(src,n,kind):
 a=cv2.LUT(cv2.cvtColor(src,cv2.COLOR_BGR2RGB),lut)
 if kind=='mountain':
  val=1-.72*vign-.25*(1-X)**2-.15*Y**3-.12*(1-Y)**4
  if n>=160 and n<212:val-=.14
  if n>=212 and n<288:val-=.1
  if n>=288:val-=.18
 else:
  val=1-vign-.10*(1-Y)**3-.16*Y**3
  if n<30:val-=.18
  if n>=224:val-=.22
 return np.clip(a*val[:,:,None],0,255).astype('uint8')
def pointer(x,y):
 p=[(x,y),(x+3,y+35),(x+12,y+26),(x+19,y+41),(x+26,y+38),(x+19,y+23),(x+32,y+23)]
 dr.polygon(p,fill=col('102042'),outline=col('FFFFFF'),width=2)
def mark(x,y,k=1,r=30):
 dr.polygon([(x-r,y-r*.4),(x,y-r*.92),(x+r,y-r*.4),(x,y+r*.12)],fill=col(green,k))
 for a in (0,.39):
  ln([(x-r,y+a*r),(x,y+(a+.53)*r),(x+r,y+a*r)],green,k,round(r*.16))
def flow(a,n):
 base=np.empty((720,1280,3),dtype='uint8')
 if n<39 or n>=229:
  u=n if n<39 else n-229
  base[:]=bluebg
  if n<39:
   for j in range(2):
    x=640; y=249+j*142
    k=fade(n,-3+3*j,42,9,5)
    label('DD-0215',x+(1-ease((u+3-j*3)/17))*310,y,134,'num',white if j==0 else green,k,'mm',2)
   label('同一笔订单，别算两遍。',640,557,36,'zh',white,sm((n-6)/8),'mm',2)
   label('叠 单    /    ORDER CHECK',68,59,20,'zh',white,1,'lm')
  else:
   k=ease((u+1)/16);mark(512,283+47*(1-k),k,55)
   label('叠单',700,274+48*(1-k),108,'blk',white,k,'mm',6)
   label('每笔订单，只算一次。',640,430,41,'zh',green,sm((u-6)/12),'mm',4)
   label('按订单号去重     /     保留首次记录',640,510,22,'cn',white,sm((u-12)/10),'mm',2)
  tiny('演示产品   /   虚构数据',white)
  return base
 base[:]=softbg
 stage=0 if n<107 else 1 if n<165 else 2
 z=0.84+.08*ease((n-39)/13)
 u=sm((n-76)/21)-sm((n-108)/14)+sm((n-143)/17)-sm((n-165)/13)
 # 以真实按钮为定位锚点，移近再回到整张表。
 z+=.46*u
 x=int(mix((1280-1080*z)/2,1190-1043*z,u));y=int(25+(1-ease((n-39)/12))*220-u*54)
 if stage==2:
  zoom2=sm((n-178)/17)
  z+=.20*zoom2;x=int(640-540*z);y-=int(zoom2*85)
 h=round(690*z);w=round(1080*z)
 img=cv2.resize(states[stage],(w,h),interpolation=cv2.INTER_AREA)
 top=max(0,y);bottom=min(H,y+h);left=max(0,x);right=min(W,x+w)
 if bottom>top and right>left:
  base[top:bottom,left:right]=img[top-y:bottom-y,left-x:right-x]
 if n<171:
  btnx=x+z*(977 if stage==0 else 962);btny=y+z*122
  ratio=sm((n-68)/34) if n<107 else sm((n-133)/27)
  xx=mix(x+280*z,btnx,ratio);yy=mix(y+342*z,btny,ratio)
  if n>=107 and n<133:
   v=sm((n-108)/22);xx=mix(btnx,x+280*z,v);yy=mix(btny,y+342*z,v)
  for click in (106,164):
   if 0<=n-click<11:circ(btnx,btny,10+(n-click)*4,blue,1-(n-click)/11,4)
  pointer(xx,yy)
 if 50<=n<78:
  for j,idx in enumerate([3,5,7]):
   v=cl((n-50-5*j)/5);rowy=y+(237+48*idx)*z
   if v>0:
    dr.rounded_rectangle((x+103*z,rowy-16*z,x+(103+128*ease(v))*z,rowy+16*z),radius=6,outline=col('365CEB',v*sm((78-n)/6)),width=3)
 if 115<=n<145:
  k=fade(n,114,145,6,4)
  for j,id in enumerate([3,5,7]):
   y0=y+(210+48*id)*z
   ln([(x+5,y0),(x+5,y0+43*z*ease((n-115-3*j)/5))],'EF6430',k,7)
 if n<107:s='按订单号，找到重复项'
 elif n<165:s='8 条记录里，有 3 条重复'
 else:s='保留首次记录，剩下 5 条'
 dr.rounded_rectangle([365,624,915,696],radius=36,fill=col(navy))
 label(s,640,658,30,'zh',white)
 return base
