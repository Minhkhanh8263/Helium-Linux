import math, time, calendar, shutil, os
import gi
gi.require_version('PangoCairo','1.0')
from gi.repository import Pango, PangoCairo
import cairo
from common import *
import services
SERIF='Source Serif 4'
def rgbf(h): return tuple(v/255 for v in T.rgb(h))
class ClockFace(Gtk.DrawingArea):
    """serif clock; a digit that changes blurs away upward, the new one rises in quickly"""
    DUR=0.55
    def __init__(self,size,color,center=False,weight='Semibold',reduce=False,fmt='%H:%M'):
        super().__init__(); self.size,self.color,self.center,self.reduce,self.fmt=size,color,center,reduce,fmt
        self.font=Pango.FontDescription(f'{SERIF} {weight}'); self.font.set_absolute_size(size*Pango.SCALE)
        self.new=time.strftime(fmt); self.old=self.new; self.t0=0; self.anim=0
        self.cw=self.measure('0')[0]; self.colon=self.measure(':')[0]; self.lh=self.measure('0')[1]
        self.set_size_request(int(self.cw*4+self.colon+8),int(self.lh*1.05))
        self.connect('draw',self.draw)
        self.timer=GLib.timeout_add(1000,self.tick); self.connect('destroy',lambda *_:self.stop())
    def stop(self):
        for t in (self.timer,self.anim):
            if t: GLib.source_remove(t)
        self.timer=self.anim=0
    def measure(self,s):
        l=self.create_pango_layout(s); l.set_font_description(self.font); return l.get_pixel_size()
    def tick(self):
        self.set_time(time.strftime(self.fmt)); return True
    def set_time(self,t):
        if t==self.new: return
        self.old,self.new=self.new,t
        if self.reduce: self.queue_draw(); return
        self.t0=GLib.get_monotonic_time()
        if not self.anim: self.anim=GLib.timeout_add(16,self.frame)
    def frame(self):
        self.queue_draw()
        if (GLib.get_monotonic_time()-self.t0)/1e6<self.DUR: return True
        self.old=self.new; self.anim=0; return False
    def glyph(self,cr,ch,x,y,alpha,blur=0.0):
        l=self.create_pango_layout(ch); l.set_font_description(self.font)
        w=self.colon if ch==':' else self.cw; x+=(w-l.get_pixel_size()[0])/2
        offs=[(0,0)] if blur<0.6 else [(0,0),(0,-blur),(0,blur),(-blur,0),(blur,0)]
        for dx,dy in offs:
            cr.set_source_rgba(*rgbf(self.color),alpha/len(offs)**0.75); cr.move_to(x+dx,y+dy); PangoCairo.show_layout(cr,l)
    def draw(self,_,cr):
        p=min(1,(GLib.get_monotonic_time()-self.t0)/1e6/self.DUR)
        total=self.cw*4+self.colon
        if self.center: x=(self.get_allocated_width()-total)/2      # the colon sits exactly in the middle
        else:                                                        # first digit's ink flush with the text below it
            l=self.create_pango_layout(self.new[0]); l.set_font_description(self.font)
            x=-((self.cw-l.get_pixel_size()[0])/2+l.get_pixel_extents()[0].x)
        for a,b in zip(self.old,self.new):
            if a==b or self.old==self.new: self.glyph(cr,b,x,0,1)
            else:
                if p<0.45: q=p/0.45; self.glyph(cr,a,x,-self.size*0.18*q,1-q,q*self.size*0.05)
                if p>0.3:
                    q=(p-0.3)/0.7; e=1-(1-q)**3; self.glyph(cr,b,x,self.size*0.22*(1-e),e,(1-e)*self.size*0.04)
            x+=self.colon if b==':' else self.cw
class PillSlider(Gtk.DrawingArea):
    """thick iOS-like slider: drag anywhere on it"""
    def __init__(self,icon,value,tok,changed,lo=0):
        super().__init__(); self.icon,self.value,self.tok,self.changed,self.lo=icon,value,tok,changed,lo
        self.set_size_request(-1,44); self.set_hexpand(True)
        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK|Gdk.EventMask.BUTTON1_MOTION_MASK|Gdk.EventMask.SCROLL_MASK)
        self.connect('draw',self.draw)
        for s in ('button-press-event','motion-notify-event'): self.connect(s,lambda w,e:self.put(e.x/w.get_allocated_width()*100) or True)
        self.connect('scroll-event',lambda w,e:self.put(self.value+(5 if e.direction==Gdk.ScrollDirection.UP else -5)) or True)
    def put(self,v):
        v=max(self.lo,min(100,int(round(v))))
        if v!=self.value: self.value=v; self.queue_draw(); self.changed(v)
    def draw(self,_,cr):
        w,h=self.get_allocated_width(),self.get_allocated_height(); r=h/2
        def pill():
            cr.new_sub_path(); cr.arc(w-r,r,r,-math.pi/2,math.pi/2); cr.arc(r,r,r,math.pi/2,3*math.pi/2); cr.close_path()
        pill(); cr.set_source_rgba(*rgbf(self.tok['line']),0.12); cr.fill()
        cr.save(); pill(); cr.clip(); fw=max(h,w*self.value/100); cr.set_source_rgb(*rgbf(T.ACCENT)); cr.rectangle(0,0,fw,h); cr.fill(); cr.restore()
        pb=img(self.icon,20,T.ON_ACCENT).get_pixbuf(); Gdk.cairo_set_source_pixbuf(cr,pb,r-10,r-10); cr.paint()
        l=self.create_pango_layout(f'{self.value}%'); tw,th=l.get_pixel_size()
        cr.set_source_rgb(*rgbf(T.ON_ACCENT if fw>w-tw-20 else self.tok['text'])); cr.move_to(w-tw-16,(h-th)/2); PangoCairo.show_layout(cr,l)
def date_text():
    return time.strftime('%A, %B ')+str(time.localtime().tm_mday)
def calendar_card():
    now=time.localtime(); card=box(True,8)
    card.pack_start(label(time.strftime('%B %Y'),'serif'),False,False,0)
    g=Gtk.Grid(column_homogeneous=True,row_spacing=2)
    for i,t in enumerate(['Mo','Tu','We','Th','Fr','Sa','Su']): g.attach(label(t,'sub',0.5),i,0,1,1)
    for y,week in enumerate(calendar.Calendar().monthdayscalendar(now.tm_year,now.tm_mon),1):
        for x,d in enumerate(week):
            if d:
                l=label(str(d),'day today' if d==now.tm_mday else 'day',0.5); l.set_halign(Gtk.Align.CENTER); g.attach(l,x,y,1,1)
    card.pack_start(g,False,False,0); return card
def every(widget,secs,fn):
    """periodic refresh that dies with its widget"""
    fn(); t=GLib.timeout_add_seconds(secs,lambda:fn() or True); widget.connect('destroy',lambda *_:GLib.source_remove(t))
def system_card():
    card=box(True,8); bars=[]
    for name in ('Memory','Disk','CPU'):
        top=box(False,8,None,label(name)); v=label('','sub',1.0); top.pack_end(v,False,False,0)
        b=Gtk.ProgressBar(); card.pack_start(box(True,4,None,top,b),False,False,0); bars.append((b,v))
    def update():
        m={l.split(':')[0]:int(l.split()[1]) for l in open('/proc/meminfo')}
        du=shutil.disk_usage('/')
        for (b,v),x in zip(bars,[1-m['MemAvailable']/m['MemTotal'],du.used/du.total,min(1,os.getloadavg()[0]/os.cpu_count())]):
            b.set_fraction(x); v.set_text(f'{x*100:.0f}%')
    every(card,5,update); return card
def weather_card(city):
    card=box(True,8); tries=[0]; card.pack_start(label('Loading weather…','sub'),False,False,0)
    def fill(d):
        if not card.get_parent(): return
        for c in card.get_children(): c.destroy()
        if isinstance(d,Exception):
            card.pack_start(label(city,'serif'),False,False,0)
            card.pack_start(label('Weather is unavailable. Check the network or the city name.','sub',wrap=30),False,False,0)
            if tries[0]<6:   # the network is often not up yet right after sign-in
                tries[0]+=1; GLib.timeout_add_seconds(20,lambda:card.get_parent() is not None and bg(lambda:services.weather(city),fill) and False)
        else:
            cur=d['current']; name,icon=services.sky(cur['weather_code'])
            top=box(False,12,None,img(icon,40),label(f"{cur['temperature_2m']:.0f}°",'temp'))
            info=box(True,0,None,label(d['name'],'title'),label(f"{name} · {cur['relative_humidity_2m']}% humidity",'sub'))
            row=Gtk.Box(spacing=4,homogeneous=True); dd=d['daily']
            for t,c,hi,lo in zip(dd['time'],dd['weather_code'],dd['temperature_2m_max'],dd['temperature_2m_min']):
                day=time.strftime('%a',time.strptime(t,'%Y-%m-%d'))
                row.pack_start(box(True,2,None,label(day,'sub',.5),img(services.sky(c)[1],16),label(f'{hi:.0f}/{lo:.0f}','sub',.5)),True,True,0)
            for w in (top,info,row,label('Open-Meteo','sub',1.0)): card.pack_start(w,False,False,0)
        card.show_all()
    every(card,900,lambda:bg(lambda:services.weather(city),fill)); return card
def audio_card(tok,volume=True):
    card=box(True,8)
    title=label('Nothing playing','title'); title.set_ellipsize(3); title.set_max_width_chars(24)
    artist=label('Play something in Media or the browser','sub'); artist.set_ellipsize(3); artist.set_max_width_chars(28)
    ctl=box(False,8); ctl.set_halign(Gtk.Align.CENTER)
    play=button(img('play',20),lambda:run('playerctl play-pause'),'Play or pause','solid')
    for w in (button(img('skip-back',18),lambda:run('playerctl previous'),'Previous'),play,button(img('skip-forward',18),lambda:run('playerctl next'),'Next')):
        ctl.pack_start(w,False,False,0)
    for w in (title,artist,ctl): card.pack_start(w,False,False,0)
    if volume:
        v=sh('wpctl get-volume @DEFAULT_AUDIO_SINK@',3).split()
        card.pack_start(PillSlider('volume-2',int(float(v[1])*100) if len(v)>1 else 60,tok,lambda x:run(f'wpctl set-volume @DEFAULT_AUDIO_SINK@ {x}%')),False,False,0)
    state=['']
    def show(o):
        if isinstance(o,Exception): o=None
        key=str(o)
        if key==state[0]: return
        state[0]=key
        title.set_text(o[0] or 'Untitled' if o else 'Nothing playing'); artist.set_text(o[1] if o else 'Play something in Media or the browser')
        play.get_child().destroy(); ic=img('pause' if o and o[2]=='Playing' else 'play',20); play.add(ic); ic.show()
    every(card,2,lambda:bg(services.now_playing,show)); return card
def tip_card(fixed=None):
    card=box(True,8)
    head=box(False,8,None,img('lightbulb',18),label('Life pro tip','serif'))
    text=label('…','tip',wrap=30); src=label('','sub')
    def show(r):
        if isinstance(r,Exception): r=(services.TIPS[0],'Built-in tip')
        text.set_text(r[0]); src.set_text(r[1])
    card.pack_start(head,False,False,0); card.pack_start(text,False,False,0); card.pack_start(src,False,False,0)
    if fixed: show(fixed)
    else:
        head.pack_end(button(img('refresh-cw',14),lambda:(text.set_text('Thinking…'),bg(lambda:services.tip(True),show)),'New tip'),False,False,0)
        every(card,3600,lambda:bg(services.tip,show))
    return card
NAMES={'clock':'Clock','weather':'Weather','audio':'Audio','calendar':'Calendar','system':'System','tip':'Life pro tip'}
class Board:
    """desktop widgets: each is its own surface, so it can be dragged, edited and removed"""
    def __init__(self,shell): self.shell,self.wins,self.parts=shell,[],{}
    @property
    def s(self): return self.shell.s
    def clear(self):
        for w in self.wins: w.destroy()
        self.wins=[]; self.parts={}
    def build(self,intro=False):
        self.clear()
        if not self.s['widgets']: return
        for n,item in enumerate(self.s['layout']): self.make(item,intro and 700+n*140)
    def content(self,item):
        t,tok=item['type'],self.shell.tok
        if t=='clock':
            size=item.get('size',96)
            return box(True,0,None,ClockFace(size,tok['text'],reduce=self.s['reduce'],fmt='%I:%M' if item.get('h12') else '%H:%M'),label(date_text(),'serif big'))
        if t=='calendar': return calendar_card()
        if t=='weather': return weather_card(item.get('city') or self.s['city'])
        if t=='audio': return audio_card(tok)
        if t=='tip': return tip_card()
        return system_card()
    def make(self,item,delay=0):
        w=layer('helium-widget',('TOP','LEFT'),LS.Layer.BOTTOM); LS.set_exclusive_zone(w,-1)
        frame=cls(Gtk.EventBox(),'widget'); frame.set_visible_window(False)
        inner=box(True,0,'clockface' if item['type']=='clock' else 'panel pad')
        inner.pack_start(self.content(item),False,False,0)
        if item['type']!='clock': inner.set_size_request(268,-1)
        over=Gtk.Overlay(); over.add(inner)
        close=button(img('x',12),lambda:self.remove(item),'Remove widget','solid tiny'); close.set_halign(Gtk.Align.END); close.set_valign(Gtk.Align.START)
        close.set_no_show_all(True); close.get_child().show(); over.add_overlay(close)
        frame.add(over); w.add(frame)
        def place(dy=0): LS.set_margin(w,LS.Edge.LEFT,int(item['x'])); LS.set_margin(w,LS.Edge.TOP,int(item['y']+dy))
        place()
        if item['type']!='clock': frost(w,lambda a,h:(item['x'],item['y']),lambda:self.s)
        drag={}
        def press(_,e):
            if e.button==1:
                drag['o']=(e.x,e.y,item['x'],item['y'])
                for it in self.s['layout']: it.pop('col',None)      # from now on positions are yours
            if e.button==3: self.menu(item,int(item['x']+e.x),int(item['y']+e.y))
            return True
        def motion(_,e):
            if 'o' not in drag: return False
            W,H=screen(); a=frame.get_allocation()
            ex,ey,ix,iy=drag['o']; item['x']=max(0,min(W-a.width,ix+int(e.x-ex))); item['y']=max(0,min(H-a.height,iy+int(e.y-ey)))
            place(); return True
        def release(*_):
            if drag.pop('o',None): item['x']=round(item['x']/8)*8; item['y']=round(item['y']/8)*8; place(); save(self.s); w.queue_draw()
        frame.add_events(Gdk.EventMask.BUTTON1_MOTION_MASK); w.add_events(Gdk.EventMask.ENTER_NOTIFY_MASK|Gdk.EventMask.LEAVE_NOTIFY_MASK)
        frame.connect('button-press-event',press); frame.connect('motion-notify-event',motion); frame.connect('button-release-event',release)
        w.connect('enter-notify-event',lambda *_:close.show())
        w.connect('leave-notify-event',lambda _,e: e.detail!=Gdk.NotifyType.INFERIOR and close.hide())
        frame.connect('size-allocate',lambda *_:GLib.idle_add(self.reflow))
        self.wins.append(w); self.parts[id(item)]=(item,frame,place)
        if delay and not self.s['reduce']:   # staggered bouncy entrance, after the wallpaper
            def apply(p): place((1-p)*26); over.set_opacity(max(0,min(1,p)))
            apply(0); w.show_all()
            GLib.timeout_add(int(delay),lambda:(Spring(apply,0.0,k=240,c=17).to(1),False)[1])
        else: w.show_all()
    def reflow(self):
        """untouched widgets stack in two columns with identical 16px gaps and shared edges"""
        y={0:24}; second=None
        for item in sorted((i for i in self.s['layout'] if 'col' in i),key=lambda i:i['col']):
            part=self.parts.get(id(item))
            if not part: continue
            c=item['col']; h=part[1].get_allocated_height()
            if h<20: return False
            if c not in y: y[c]=second or 24
            pos=(48+c*284,y[c])
            if (item['x'],item['y'])!=pos: item['x'],item['y']=pos; part[2]()
            y[c]+=h+16
            if c==0 and second is None and item['type']=='clock': second=y[0]
        return False
    def add(self,kind):
        W,H=screen(); n=len(self.s['layout'])
        self.s['layout'].append({'type':kind,'x':min(W-290,360+(n%5)*32),'y':min(H-260,80+(n%5)*32)})
        self.s['widgets']=True; save(self.s); self.build()
    def remove(self,item):
        if item in self.s['layout']: self.s['layout'].remove(item); save(self.s); GLib.idle_add(lambda:(self.build(),False)[1])
    def menu(self,item,x,y):
        items=[('Edit widget…','pencil',lambda:self.edit(item)),('Remove widget','trash-2',lambda:self.remove(item)),None]
        items+=[(f'Add {n}','plus',lambda k=k:self.add(k)) for k,n in NAMES.items()]
        self.shell.menu(x,y,items)
    def edit(self,item):
        d=Gtk.Dialog(title=f"Edit {NAMES[item['type']]}"); cls(d,'app'); b=d.get_content_area(); b.set_spacing(12); b.set_border_width(16)
        get={}
        def field(t,w): b.add(box(False,12,None,label(t),w))
        if item['type']=='weather':
            e=Gtk.Entry(text=item.get('city') or self.s['city']); e.set_activates_default(True); field('City',e); get['city']=e.get_text
        elif item['type']=='clock':
            h=Gtk.CheckButton(label='12-hour clock',active=bool(item.get('h12'))); b.add(h); get['h12']=h.get_active
            z=Gtk.SpinButton.new_with_range(48,160,8); z.set_value(item.get('size',96)); field('Size',z); get['size']=lambda:int(z.get_value())
        else: b.add(label('This widget has no options. Drag it to move it.'))
        xs=Gtk.SpinButton.new_with_range(0,screen()[0],8); xs.set_value(item['x']); field('X position',xs); get['x']=lambda:int(xs.get_value())
        ys=Gtk.SpinButton.new_with_range(0,screen()[1],8); ys.set_value(item['y']); field('Y position',ys); get['y']=lambda:int(ys.get_value())
        d.add_button('Cancel',Gtk.ResponseType.CANCEL); d.add_button('Save',Gtk.ResponseType.OK); d.set_default_response(Gtk.ResponseType.OK)
        def done(_,r):
            if r==Gtk.ResponseType.OK:
                for k,f in get.items(): item[k]=f()
                save(self.s); self.build()
            d.destroy()
        d.connect('response',done); d.show_all()
