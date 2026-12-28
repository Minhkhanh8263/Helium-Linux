import gi, json, os, subprocess, re, glob, threading
gi.require_version('Gtk','3.0'); gi.require_version('GtkLayerShell','0.1')
from gi.repository import Gtk, Gdk, GLib, GdkPixbuf, Pango, GtkLayerShell as LS
import cairo, theme as T
CONF=os.path.expanduser('~/.config/helium'); SHARE='/usr/share/helium'; PUB='/var/lib/helium'
LIVE='boot=live' in open('/proc/cmdline').read()
NOFX=bool(os.environ.get('HELIUM_NOFX'))
DEFAULT_LAYOUT=[{'type':'clock','col':0,'x':48,'y':24},{'type':'calendar','col':0,'x':48,'y':208},{'type':'tip','col':0,'x':48,'y':440},
                {'type':'weather','col':1,'x':332,'y':208},{'type':'audio','col':1,'x':332,'y':328}]
DEFAULTS={'theme':'light','autohide':True,'blur':True,'transparency':True,'contrast':False,'reduce':False,'night':False,'dnd':False,
          'wallpaper':'dunes','solid':'#e8e1d0','accent':'#a8503a','widgets':True,'layout':DEFAULT_LAYOUT,'dim':100,'density':'comfortable',
          'pins':['files','web','terminal','editor'],'outputs':{},'city':'Ho Chi Minh City'}
# id: (name, command, icon, tile colour, window app_id)
APPS={'files':('Files','thunar','folder','#a86d14','thunar'),'web':('Web','epiphany-browser','globe','#2b64ad','org.gnome.epiphany'),
      'terminal':('Terminal','foot','square-terminal','#2d3340','foot'),'editor':('Editor','mousepad','file-text','#276f70','mousepad'),
      'images':('Photos','ristretto','image','#665691','ristretto'),'music':('Media','mpv --player-operation-mode=pseudo-gui','music','#9c4668','mpv'),
      'settings':('Settings','helium-ctl settings','settings','#545e6f','helium-settings')}
if LIVE: APPS['install']=('Install Helium','helium-install','hard-drive','#a8503a','helium-install')
def load():
    s=json.loads(json.dumps(DEFAULTS))
    try: s.update(json.load(open(CONF+'/settings.json')))
    except Exception: pass
    return s
def save(s):
    os.makedirs(CONF,exist_ok=True); json.dump(s,open(CONF+'/settings.json','w'))
def sh(c,t=8):
    try: return subprocess.run(c,shell=True,capture_output=True,text=True,timeout=t).stdout.strip()
    except Exception: return ''
def run(c): subprocess.Popen(c,shell=True,start_new_session=True)
def bg(work,done=None):
    """run blocking work off the UI thread, hand the result back on it"""
    def go():
        try: r=work()
        except Exception as e: r=e
        if done: GLib.idle_add(lambda:(done(r),False)[1])
    threading.Thread(target=go,daemon=True).start()
def battery():
    for b in glob.glob('/sys/class/power_supply/BAT*'):
        try: return int(open(b+'/capacity').read()), open(b+'/status').read().strip()
        except Exception: pass
def effective(s):
    b=battery(); low=bool(b and b[1]=='Discharging' and b[0]<=20)
    glass=s['transparency'] and not s['contrast'] and not low
    return glass, glass and s['blur']
def screen():
    d=Gdk.Display.get_default(); m=d.get_primary_monitor() or d.get_monitor(0); g=m.get_geometry(); return g.width,g.height
def wall_path(s,theme=None):
    w=s['wallpaper']; theme=theme or s['theme']
    if w=='solid':
        p=f"{CONF}/solid-{s['solid'][1:]}.png"
        if not os.path.exists(p):
            os.makedirs(CONF,exist_ok=True); pb=GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB,False,8,64,36)
            pb.fill(int(s['solid'][1:],16)<<8|255); pb.savev(p,'png',[],[])
        return p
    if w.startswith('/') and os.path.exists(w): return w
    if w not in ('dunes','orbit','element','plain'): w='dunes'
    return f'{SHARE}/wall-{w}-{theme}.png'
def cover(path,W,H):
    """same crop as the compositor's `fill` mode"""
    p=GdkPixbuf.Pixbuf.new_from_file(path); k=max(W/p.get_width(),H/p.get_height())
    q=p.scale_simple(max(W,round(p.get_width()*k)),max(H,round(p.get_height()*k)),GdkPixbuf.InterpType.BILINEAR)
    return q.new_subpixbuf((q.get_width()-W)//2,(q.get_height()-H)//2,W,H).copy()
_blur={}
def blurred(path,W,H):
    k=(path,W,H)
    if k not in _blur:
        p=cover(path,W,H); I=GdkPixbuf.InterpType.BILINEAR
        for d in (8,16,32): p=p.scale_simple(max(1,W//d),max(1,H//d),I)
        for d in (16,8,4,1): p=p.scale_simple(W//d,H//d,I)
        _blur.clear(); _blur[k]=p
    return _blur[k]
def rounded(cr,x,y,w,h,r):
    import math
    cr.new_sub_path(); cr.arc(x+w-r,y+r,r,-math.pi/2,0); cr.arc(x+w-r,y+h-r,r,0,math.pi/2)
    cr.arc(x+r,y+h-r,r,math.pi/2,math.pi); cr.arc(x+r,y+r,r,math.pi,1.5*math.pi); cr.close_path()
def frost(win,pos,state,radius=12):
    """frosted glass without a GPU: paint the blurred wallpaper under a translucent panel.
       With SwayFX the compositor blurs for real, so nothing is painted."""
    def draw(w,cr):
        s=state()
        if not (NOFX and effective(s)[1]) or not w.get_children(): return False
        c=w.get_children()[0]; a=c.get_allocation(); W,H=screen(); x,y=pos(a.width,a.height)
        cr.save(); rounded(cr,a.x,a.y,a.width,a.height,radius); cr.clip()
        Gdk.cairo_set_source_pixbuf(cr,blurred(wall_path(s),W,H),a.x-x,a.y-y); cr.paint_with_alpha(c.get_opacity()); cr.restore()
        return False
    win.connect('draw',draw)
def tint(s):
    try: p=cover(wall_path(s),32,18).scale_simple(1,1,GdkPixbuf.InterpType.TILES); return T.hexs(p.get_pixels()[:3])
    except Exception: return None
_prov=Gtk.CssProvider()
def style(s):
    T.set_accent(s['accent']); t=T.tokens(s['theme'],tint(s),s['contrast'])
    _prov.load_from_data(T.shell_css(t,effective(s)[0]).encode())
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),_prov,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    Icon.color=t['text']
    return t
def svg_pix(svg,size):
    l=GdkPixbuf.PixbufLoader.new_with_type('svg'); l.set_size(size,size); l.write(svg.encode()); l.close(); return l.get_pixbuf()
def glyph(name):
    return re.search(r'<svg[^>]*>(.*)</svg>',open(f'{SHARE}/lucide/{name}.svg').read(),re.S).group(1)
class Icon:
    color='#171b22'
def img(name,size=16,color=None):
    s=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color or Icon.color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{glyph(name)}</svg>'
    return Gtk.Image.new_from_pixbuf(svg_pix(s,size))
def appicon(key,size=32):
    if key=='start':
        s='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48"><rect x="3" y="3" width="42" height="42" rx="11" fill="#26344d"/><circle cx="19" cy="24" r="7" fill="#fff"/><circle cx="29" cy="24" r="7" fill="#e58060"/></svg>'
    else:
        a=APPS.get(key); g,c=(a[2],a[3]) if a else ('app-window','#545e6f')
        s=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48"><rect x="3" y="3" width="42" height="42" rx="11" fill="{c}"/><g transform="translate(12 12)" fill="none" stroke="#fff" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{glyph(g)}</g></svg>'
    return Gtk.Image.new_from_pixbuf(svg_pix(s,size))
def layer(ns,edges=(),layer_=LS.Layer.OVERLAY,keyboard=False,opaque=False):
    w=Gtk.Window(); vis=w.get_screen().get_rgba_visual()
    if vis: w.set_visual(vis)
    w.set_app_paintable(not opaque)
    LS.init_for_window(w); LS.set_namespace(w,ns); LS.set_layer(w,layer_)
    for e in edges: LS.set_anchor(w,getattr(LS.Edge,e),True)
    if keyboard: LS.set_keyboard_mode(w,LS.KeyboardMode.EXCLUSIVE)
    return w
def cls(w,*c):
    for x in c: w.get_style_context().add_class(x)
    return w
def box(v=False,sp=8,c=None,*kids):
    b=Gtk.Box(orientation=Gtk.Orientation.VERTICAL if v else Gtk.Orientation.HORIZONTAL,spacing=sp)
    if c: cls(b,*c.split())
    for k in kids: b.pack_start(k,False,False,0)
    return b
def label(t,c=None,x=0.0,wrap=0):
    l=Gtk.Label(label=t,xalign=x)
    if c: cls(l,*c.split())
    if wrap: l.set_line_wrap(True); l.set_max_width_chars(wrap); l.set_width_chars(min(wrap,12))
    return l
def button(child,cb=None,tip=None,c=None):
    b=Gtk.Button(); b.add(Gtk.Label(label=child) if isinstance(child,str) else child)
    if cb: b.connect('clicked',lambda *_:cb())
    if tip: b.set_tooltip_text(tip)
    if c: cls(b,*c.split())
    return b
class Spring:
    """velocity-preserving spring; retargeting mid-flight keeps the current speed"""
    def __init__(self,apply,x=0.0,k=380.0,c=32.0,m=0.9):
        self.apply,self.x,self.v,self.t,self.id,self.done,self.reduce=apply,x,0.0,x,0,None,False
        self.k,self.c,self.m=k,c,m
    def to(self,target,done=None,reduce=False):
        self.t,self.done,self.reduce=target,done,reduce
        if not self.id:
            self.last=GLib.get_monotonic_time(); self.id=GLib.timeout_add(16,self.step)
    def step(self):
        now=GLib.get_monotonic_time(); dt=min((now-self.last)/1e6,0.064); self.last=now
        if self.reduce:
            d=self.t-self.x; self.x+=max(-dt/0.09,min(dt/0.09,d)); self.v=0
        else:
            while dt>0:
                h=min(dt,0.004); self.v+=(-self.k*(self.x-self.t)-self.c*self.v)/self.m*h; self.x+=self.v*h; dt-=h
        done=abs(self.x-self.t)<0.003 and abs(self.v)<0.05
        if done: self.x,self.v=self.t,0.0
        self.apply(self.x)
        if done:
            self.id=0; f,self.done=self.done,None
            if f: f()
            return False
        return True
