import math, os
from PIL import Image, ImageDraw, ImageFont
R='/home/claude/he/root/usr/share'
TH=R+'/plymouth/themes/helium'; BG=R+'/helium'; IC=R+'/helium/icons'
for d in (TH,BG,IC): os.makedirs(d,exist_ok=True)
F=os.popen("fc-match -f '%{file}' 'Inter:bold'").read(); YEL=(224,128,96,255); W=(255,255,255,255)
def font(s):
    f=ImageFont.truetype(F,s)
    try: f.set_variation_by_name('Bold')
    except Exception: pass
    return f
# boot logo: helium atom (2 electrons on orbits) above element text
for i in range(48):
    S=3; im=Image.new('RGBA',(360*S,440*S)); d=ImageDraw.Draw(im); c=(180*S,170*S)
    a=i/48*2*math.pi
    for k,tilt in enumerate((35,-35)):
        o=Image.new('RGBA',im.size); od=ImageDraw.Draw(o)
        od.ellipse([c[0]-165*S,c[1]-62*S,c[0]+165*S,c[1]+62*S],outline=(255,255,255,105),width=3*S)
        t=a+k*math.pi; x=c[0]+165*S*math.cos(t); y=c[1]+62*S*math.sin(t)
        od.ellipse([x-12*S,y-12*S,x+12*S,y+12*S],fill=YEL)
        im.alpha_composite(o.rotate(tilt,center=c,resample=Image.BICUBIC))
    d=ImageDraw.Draw(im)
    for dx,col in ((-17,W),(17,YEL)):
        d.ellipse([c[0]+(dx-24)*S,c[1]-24*S,c[0]+(dx+24)*S,c[1]+24*S],fill=col)
    d.text((180*S,345*S),"He",font=font(80*S),fill=W,anchor='mm')
    d.text((180*S,412*S),"2   Helium   4.0026",font=font(21*S),fill=(255,255,255,190),anchor='mm')
    im.resize((360,440),Image.LANCZOS).save(f'{TH}/atom{i}.png')
# Windows-like cut ring: arc whose length breathes while it spins
for i in range(72):
    S=4; im=Image.new('RGBA',(56*S,56*S)); d=ImageDraw.Draw(im); p=i/72
    head=p*360*2 + 60*math.sin(2*math.pi*p); length=170+110*math.sin(2*math.pi*p)
    d.arc([6*S,6*S,50*S,50*S],head-length,head,fill=W,width=5*S)
    for ang in (head-length,head):
        x=28*S+19.5*S*math.cos(math.radians(ang)); y=28*S+19.5*S*math.sin(math.radians(ang))
        d.ellipse([x-2.5*S,y-2.5*S,x+2.5*S,y+2.5*S],fill=W)
    im.resize((56,56),Image.LANCZOS).save(f'{TH}/ring{i}.png')
Image.new('RGBA',(10,10),W).save(f'{TH}/dot.png')
open(TH+'/helium.plymouth','w').write("[Plymouth Theme]\nName=Helium\nModuleName=script\n\n[script]\nImageDir=/usr/share/plymouth/themes/helium\nScriptFile=/usr/share/plymouth/themes/helium/helium.script\n")
open(TH+'/helium.script','w').write('''Window.SetBackgroundTopColor(0,0,0); Window.SetBackgroundBottomColor(0,0,0);
for(i=0;i<48;i++) atom[i]=Image("atom"+i+".png");
for(i=0;i<72;i++) ring[i]=Image("ring"+i+".png");
logo=Sprite(); spin=Sprite(); t=0; W=Window.GetWidth(); H=Window.GetHeight();
fun refresh(){
  t++;
  # 0-2.4s large atom, then 0.8s ease to a smaller, higher logo
  p=(t-120)/40; if(p<0)p=0; if(p>1)p=1; p=p*p*(3-2*p);
  s=1-0.45*p; fade=t/25; if(fade>1)fade=1;
  img=atom[Math.Int(t/2)%48].Scale(360*s,440*s);
  logo.SetImage(img); logo.SetOpacity(fade);
  logo.SetX(W/2-180*s); logo.SetY(H/2-220*s - H*0.10*p);
  if(t>160){
    spin.SetImage(ring[Math.Int(t-160)%72]); spin.SetX(W/2-28); spin.SetY(H*0.74);
    o=(t-160)/20; if(o>1)o=1; spin.SetOpacity(o);
  } else spin.SetOpacity(0);
}
Plymouth.SetRefreshFunction(refresh);
msg=Sprite();
fun message(text){ m=Image.Text(text,0.7,0.7,0.7); msg.SetImage(m); msg.SetX(W/2-m.GetWidth()/2); msg.SetY(H*0.9); }
Plymouth.SetMessageFunction(message);
''')
# wallpapers: one neutral tone, hairline line work
for name,bg,line,soft,dot in (('light',(198,207,220),(166,178,197),(214,221,231),(196,152,20)),('dark',(27,32,42),(52,61,78),(35,41,53),(214,176,56))):
    for style_ in ('orbit','element','plain'):
        S=2; w,h=1920,1080; im=Image.new('RGBA',(w*S,h*S),bg+(255,)); d=ImageDraw.Draw(im)
        if style_=='orbit':
            c=(1350*S,500*S)
            for tilt in (30,-30,90):
                o=Image.new('RGBA',im.size); od=ImageDraw.Draw(o); rx,ry=540*S,190*S
                od.ellipse([c[0]-rx,c[1]-ry,c[0]+rx,c[1]+ry],outline=line+(255,),width=3*S)
                od.ellipse([c[0]+rx-9*S,c[1]-9*S,c[0]+rx+9*S,c[1]+9*S],fill=dot+(255,))
                im.alpha_composite(o.rotate(tilt,center=c,resample=Image.BICUBIC))
            d=ImageDraw.Draw(im); d.ellipse([c[0]-34*S,c[1]-34*S,c[0]+34*S,c[1]+34*S],fill=line+(255,))
        if style_=='element':
            x,y=1180*S,270*S
            d.rounded_rectangle([x,y,x+440*S,y+500*S],radius=16*S,fill=soft+(255,),outline=line+(255,),width=3*S)
            d.text((x+36*S,y+32*S),'2',font=font(48*S),fill=line); d.text((x+220*S,y+240*S),'He',font=font(200*S),fill=line,anchor='mm')
            d.text((x+220*S,y+410*S),'4.0026',font=font(40*S),fill=line,anchor='mm')
        im.resize((w,h),Image.LANCZOS).convert('RGB').save(f'{BG}/wall-{style_}-{name}.png')
