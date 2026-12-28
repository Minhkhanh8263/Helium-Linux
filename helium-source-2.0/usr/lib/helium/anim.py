# Window open / close / minimise / snap motion, driven over sway IPC (sway has none built in).
import os, json, socket, struct, select
from common import *
class Ipc:
    def __init__(self):
        self.s=socket.socket(socket.AF_UNIX); self.s.connect(os.environ['SWAYSOCK']); self.s.settimeout(4)
    def _n(self,n):
        b=b''
        while len(b)<n:
            c=self.s.recv(n-len(b))
            if not c: raise OSError('sway closed')
            b+=c
        return b
    def send(self,payload='',kind=0):
        p=payload.encode(); self.s.sendall(b'i3-ipc'+struct.pack('<II',len(p),kind)+p)
    def recv(self):
        n,k=struct.unpack('<II',self._n(14)[6:]); return k,json.loads(self._n(n))
    def call(self,payload='',kind=0):
        self.send(payload,kind); return self.recv()[1]
RISE=28
class Windows:
    def __init__(self,shell):
        self.shell=shell; self.ipc=Ipc(); self.springs={}; self.home={}; self.known=set(); self.saved={}; self.alpha={}
        self.cmd('[app_id=".*"] opacity 1'); self.cmd('[class=".*"] opacity 1')
        for n,_ in self.list(): self.known.add(n['id'])
        # new windows are born transparent, so there is no flash before the fade starts
        self.cmd('for_window [app_id=".*"] opacity 0'); self.cmd('for_window [class=".*"] opacity 0')
        self.ev=Ipc(); self.ev.call('["window"]',2); self.ev.s.settimeout(4)
        GLib.io_add_watch(self.ev.s.fileno(),GLib.IO_IN,self.on_event)
    def cmd(self,c):
        try: return self.ipc.call(c)
        except OSError: return None
    def list(self):
        found=[]
        def walk(n,hidden=False):
            hidden=hidden or n.get('name')=='__i3_scratch'
            if n.get('pid') and not n.get('nodes'): found.append((n,hidden))
            for c in n.get('nodes',[])+n.get('floating_nodes',[]): walk(c,hidden)
        walk(self.ipc.call('',4)); return found
    def geom(self,i):
        for n,_ in self.list():
            if n['id']==i:
                r,d=n['rect'],n.get('deco_rect',{}).get('height',0)
                return dict(x=r['x'],y=r['y']-d,w=r['width'],h=r['height']+d,floating=n['type']=='floating_con')
    def on_event(self,*_):
        while select.select([self.ev.s],[],[],0)[0]:
            _,e=self.ev.recv(); i=e.get('container',{}).get('id')
            if e.get('change')=='new': GLib.timeout_add(30,lambda i=i:(self.open(i),False)[1])
            elif e.get('change')=='close': self.springs.pop(i,None); self.known.discard(i)
        self.shell.refresh(); return True
    def spring(self,i,g,rise,x):
        old=self.springs.get(i)
        if old: x=old.x
        def apply(p):
            c=f'[con_id={i}] opacity {max(0,min(1,p))*self.alpha.get(i,1.0):.3f}'
            if g and g['floating']: c+=f", move absolute position {g['x']} px {int(g['y']+(1-p)*rise)} px"
            self.cmd(c)
        s=Spring(apply,x); s.v=old.v if old else 0.0
        if old and old.id: GLib.source_remove(old.id); old.id=0
        self.springs[i]=s; apply(x); return s
    def reduce(self): return self.shell.s['reduce']
    def open(self,i):
        if i in self.known: return
        g=self.geom(i)
        if not g: return
        self.known.add(i)
        app=next((n.get('app_id') for n,_ in self.list() if n['id']==i),None)
        if app=='thunar' and not NOFX and effective(self.shell.s)[1]: self.alpha[i]=0.90
        self.spring(i,g,RISE,0.0).to(1,reduce=self.reduce())
    def close(self,i):
        g=self.geom(i)
        if not g: return
        def gone():
            self.cmd(f'[con_id={i}] kill')
            def survived():   # e.g. a "save changes?" prompt: bring the window back
                if self.geom(i): self.spring(i,g,RISE,0.0).to(1,reduce=self.reduce())
                return False
            GLib.timeout_add(500,survived)
        self.spring(i,g,RISE,1.0).to(0,gone,self.reduce())
    def minimize(self,i):
        g=self.geom(i)
        if not g: return
        self.home[i]=g
        def gone(): self.cmd(f'[con_id={i}] move scratchpad'); self.cmd(f'[con_id={i}] opacity 1')
        self.spring(i,g,110,1.0).to(0,gone,self.reduce())
    def restore(self,i):
        self.cmd(f'[con_id={i}] opacity 0, scratchpad show')
        g=self.home.get(i) or self.geom(i)
        self.spring(i,g,110,0.0).to(1,reduce=self.reduce())
    def move_to(self,i,x,y,w,h):
        a=self.geom(i)
        if not a: return
        if not a['floating']: self.cmd(f'[con_id={i}] floating enable'); a=self.geom(i)
        def apply(p):
            v={k:int(a[k]+(t-a[k])*p) for k,t in (('x',x),('y',y),('w',w),('h',h))}
            self.cmd(f"[con_id={i}] resize set {v['w']} px {v['h']} px, move absolute position {v['x']} px {v['y']} px")
        if self.reduce(): return apply(1.0)
        s=Spring(apply,0.0); s.to(1.0)
    def toggle_max(self,i):
        W,H=screen(); a=self.geom(i)
        if not a: return
        full=(0,0,W,H-self.shell.bar_h)
        if i in self.saved and abs(a['w']-W)<8:
            self.move_to(i,*self.saved.pop(i))
        else:
            self.saved[i]=(a['x'],a['y'],a['w'],a['h']); self.move_to(i,*full)
    def is_max(self,i): return i in self.saved
class Buttons:
    """minimise / maximise / close on every visible title bar (sway has none of its own)"""
    W,H=84,22
    def __init__(self,shell):
        self.shell,self.win,self.layers=shell,shell.win,{}
        GLib.timeout_add(150,self.sync)
    def make(self,i,maxed):
        w=layer('helium-winbtn',('TOP','LEFT'),LS.Layer.TOP); LS.set_exclusive_zone(w,-1)
        row=Gtk.Box(spacing=0,homogeneous=True); cls(row,'winbtns'); row.set_size_request(self.W,self.H)
        for icon,tip,fn,c in (('minus','Minimize',lambda:self.win.minimize(i),''),('copy' if maxed else 'square','Restore' if maxed else 'Maximize',lambda:self.win.toggle_max(i),''),('x','Close',lambda:self.win.close(i),'close')):
            row.pack_start(button(img(icon,12),fn,tip,('winbtn '+c).strip()),True,True,0)
        w.add(row); w.show_all(); return w
    def sync(self):
        try: found=self.win.list()
        except (OSError,ValueError): return True
        floats=[n for n,h in found if not h and n.get('visible') and n.get('deco_rect',{}).get('height',0)>0]
        boxes=[(n['rect']['x'],n['rect']['y']-n['deco_rect']['height'],n['rect']['width'],n['rect']['height']+n['deco_rect']['height']) for n in floats]
        want={}
        for k,(n,(x,y,w,h)) in enumerate(zip(floats,boxes)):
            sp=self.win.springs.get(n['id'])
            if sp and sp.id: continue                                    # mid-animation
            px,py=x+w-self.W-6,y+(n['deco_rect']['height']-self.H)//2
            if any(a<px+self.W and px<a+c and b<py+self.H and py<b+d for a,b,c,d in boxes[k+1:]): continue   # covered
            want[n['id']]=(int(px),int(max(0,py)),self.win.is_max(n['id']))
        for i in list(self.layers):
            if i not in want or want[i][2]!=self.layers[i][1][2]: self.layers.pop(i)[0].destroy()
        for i,v in want.items():
            if i not in self.layers: self.layers[i]=[self.make(i,v[2]),None]
            if self.layers[i][1]!=v:
                LS.set_margin(self.layers[i][0],LS.Edge.LEFT,v[0]); LS.set_margin(self.layers[i][0],LS.Edge.TOP,v[1]); self.layers[i][1]=v
        return True
