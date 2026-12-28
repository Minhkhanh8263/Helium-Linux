import os, platform, shutil, subprocess, json
from common import *
from widgets import NAMES
import services, drivers
def ask_password(parent):
    d=Gtk.Dialog(title='Administrator password',transient_for=parent,modal=True); cls(d,'app')
    e=Gtk.Entry(visibility=False,activates_default=True)
    b=d.get_content_area(); b.set_border_width(16); b.set_spacing(8); b.add(label('Enter your password to continue' + (' (live: helium)' if LIVE else ''))); b.add(e)
    d.add_button('Cancel',0); d.add_button('OK',1); d.set_default_response(1); d.show_all()
    pw=e.get_text() if d.run()==1 else None; d.destroy(); return pw
def as_root(args,pw,line=None):
    """run a command through sudo, streaming its output; returns (ok, last lines)"""
    p=subprocess.Popen(['sudo','-S','-k','-p','']+args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    p.stdin.write(pw+'\n'); p.stdin.close(); tail=[]
    for l in p.stdout:
        tail=(tail+[l.rstrip()])[-4:]
        if line: GLib.idle_add(lambda l=l:(line(l.rstrip()),False)[1])
    return p.wait()==0,'\n'.join(tail)
class Settings:
    """one native settings window; lives inside the shell so it opens instantly"""
    PAGES=[('look','Appearance','palette'),('widgets','Widgets','layout-grid'),('bar','Taskbar','panel-bottom'),('display','Display','monitor'),
           ('net','Wi-Fi','wifi'),('bt','Bluetooth','bluetooth'),('sound','Sound','volume-2'),('security','Security','shield'),
           ('drivers','HeliumDriver','cpu'),('fx','Effects','sparkles'),('keys','Shortcuts','keyboard'),('about','About','info')]
    def __init__(self,shell):
        self.shell=shell; self.page='look'
        self.w=cls(Gtk.Window(title='Settings'),'app'); self.w.set_default_size(820,560)
        self.w.connect('delete-event',lambda *_:self.w.hide() or True)
    @property
    def s(self): return self.shell.s
    def present_window(self):
        self.refresh(); self.w.show_all(); self.w.present()
    def card(self,title,desc,control=None):
        r=box(False,16,'card'); t=box(True,2,None,label(title,'title',wrap=44))
        if desc: t.pack_start(label(desc,'sub',wrap=50),False,False,0)
        r.pack_start(t,True,True,0)
        if control: control.set_valign(Gtk.Align.CENTER); r.pack_end(control,False,False,0)
        return r
    def switch(self,key,title,desc):
        sw=Gtk.Switch(active=bool(self.s[key]))
        def flip(w,_):
            if w.get_active()!=bool(self.s[key]): GLib.idle_add(lambda:(self.shell.set(key,w.get_active()),False)[1])
        sw.connect('notify::active',flip); return self.card(title,desc,sw)
    def choice(self,key,title,desc,opts):
        r=box(False,4)
        for v,t in opts:
            r.pack_start(button(t,lambda v=v:(self.shell.switch_theme(v) if key=='theme' else self.shell.set(key,v)),c='solid on' if self.s[key]==v else 'solid'),False,False,0)
        return self.card(title,desc,r)
    def refresh(self):
        style(self.s)
        for c in self.w.get_children(): c.destroy()
        root=box(False,0); side=box(True,2,'side'); side.set_size_request(196,-1); side.set_border_width(0)
        for k,t,i in self.PAGES:
            b=button(box(False,12,None,img(i,16),label(t)),lambda k=k:self.go(k),c='nav sel' if k==self.page else 'nav')
            b.set_margin_start(8); b.set_margin_end(8); side.pack_start(b,False,False,0)
        side.get_children()[0].set_margin_top(12)
        body=box(True,8); body.set_border_width(24)
        body.pack_start(label(dict((k,t) for k,t,i in self.PAGES)[self.page],'h1'),False,False,4)
        self.body=body; getattr(self,'p_'+self.page)(body)
        sc=Gtk.ScrolledWindow(); sc.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC); sc.add(body)
        root.pack_start(side,False,False,0); root.pack_start(sc,True,True,0); self.w.add(root); root.show_all()
    def go(self,k): self.page=k; GLib.idle_add(lambda:(self.refresh(),False)[1])
    def add(self,*w):
        for x in w: self.body.pack_start(x,False,False,0)
    def later_fill(self,work,build):
        """placeholder now, real rows when the slow command returns"""
        holder=box(True,8); holder.pack_start(label('Looking…','sub'),False,False,0); self.add(holder)
        def done(r):
            if not holder.get_parent(): return
            for c in holder.get_children(): c.destroy()
            rows=[label(f'Failed: {r}','sub',wrap=50)] if isinstance(r,Exception) else build(r)
            for row in rows: holder.pack_start(row,False,False,0)
            holder.show_all()
        bg(work,done)
    # ---- appearance
    def color_button(self,key):
        c=Gdk.RGBA(); c.parse(self.s[key]); b=Gtk.ColorButton.new_with_rgba(c); b.set_title('Pick a colour')
        def picked(w):
            x=w.get_rgba(); hexv='#%02x%02x%02x'%(int(x.red*255),int(x.green*255),int(x.blue*255))
            if key=='solid': self.s['wallpaper']='solid'
            GLib.idle_add(lambda:(self.shell.set(key,hexv),False)[1])
        b.connect('color-set',picked); return b
    def p_look(self,b):
        self.add(self.choice('theme','Mode','Applies to the shell, apps and title bars.',[('light','Light'),('dark','Dark')]))
        sw=box(False,6)
        for c in ('#a8503a','#2f6f9f','#4f7a5a','#7a5a9a','#b07a1c','#26344d'):
            d=Gtk.DrawingArea(); d.set_size_request(20,20)
            d.connect('draw',lambda w,cr,c=c:(cr.set_source_rgb(*[v/255 for v in T.rgb(c)]),cr.arc(10,10,9,0,6.3),cr.fill()))
            sw.pack_start(button(d,lambda c=c:self.shell.set('accent',c),c,'solid' if self.s['accent']!=c else 'solid on'),False,False,0)
        sw.pack_start(self.color_button('accent'),False,False,0)
        self.add(self.card('Accent colour',None,sw))
        walls=Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE,max_children_per_line=4,min_children_per_line=4)
        for k,t in (('dunes','Dunes'),('orbit','Orbit'),('element','Element'),('plain','Plain')):
            pb=GdkPixbuf.Pixbuf.new_from_file_at_scale(f"{SHARE}/wall-{k}-{self.s['theme']}.png",112,63,False)
            walls.add(button(box(True,4,None,Gtk.Image.new_from_pixbuf(pb),label(t,x=.5)),lambda k=k:self.shell.set('wallpaper',k),c='solid on' if self.s['wallpaper']==k else 'solid'))
        self.add(label('Wallpaper','title'),walls)
        self.add(self.card('Solid colour','Use a single colour as the wallpaper.',self.color_button('solid')))
        pick=Gtk.FileChooserButton(title='Choose a picture'); f=Gtk.FileFilter(); f.add_pixbuf_formats(); pick.set_filter(f); pick.set_width_chars(14)
        pick.connect('file-set',lambda w:self.shell.set('wallpaper',w.get_filename()))
        self.add(self.card('Your own picture','Any image on this computer.',pick))
    def p_widgets(self,b):
        self.add(self.switch('widgets','Desktop widgets','Drag to move. Hover and press × to remove. Right-click to edit.'))
        g=Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE,max_children_per_line=3,min_children_per_line=3)
        for k,n in NAMES.items(): g.add(button(box(False,8,None,img('plus',14),label(n)),lambda k=k:self.shell.board.add(k),c='solid'))
        self.add(label('Add a widget','title'),g)
        city=Gtk.Entry(text=self.s['city']); city.connect('activate',lambda w:(self.shell.set('city',w.get_text().strip() or self.s['city'])))
        self.add(self.card('Weather city','Press Enter to apply.',city))
        key=Gtk.Entry(visibility=False,placeholder_text='API key saved' if os.path.exists(services.KEY) else 'sk-ant-…',width_chars=18)
        msg=label('Optional. With a Claude API key, the daily tip is generated for you (billed to your key). The key stays in your home folder.','sub',wrap=58)
        def save_key(*_):
            k=key.get_text().strip()
            os.makedirs(CONF,exist_ok=True)
            if not k:
                if os.path.exists(services.KEY): os.remove(services.KEY)
                msg.set_text('Key removed.'); return
            fd=os.open(services.KEY,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600); os.write(fd,k.encode()); os.close(fd); msg.set_text('Testing…')
            bg(lambda:services.tip(True),lambda r:msg.set_text(f'{r[1]}: {r[0]}'))
        self.add(self.card('Life pro tips',None,box(False,4,None,key,button('Save',save_key,c='solid'))),msg)
        def reset(): self.s['layout']=json.loads(json.dumps(DEFAULTS['layout'])); save(self.s); self.shell.board.build()
        self.add(self.card('Layout','Put the widgets back where they started.',button('Reset',reset,c='solid')))
    def p_bar(self,b):
        self.add(self.switch('autohide','Auto-hide','Move the pointer to the bottom edge to bring it back.'),
                 self.choice('density','Size',None,[('compact','Compact'),('comfortable','Comfortable')]))
    # ---- displays
    def p_display(self,b):
        outs=json.loads(sh('swaymsg -r -t get_outputs') or '[]')
        self.add(label(f"You have {len(outs)} display{'s' if len(outs)!=1 else ''}.",'title'))
        for o in outs:
            name=o['name']; cur=o.get('current_mode') or {}
            modes=[]
            for m in sorted(o.get('modes',[]),key=lambda m:(-m['width']*m['height'],-m['refresh'])):
                t=f"{m['width']}x{m['height']}@{m['refresh']/1000:.0f}Hz"
                if t not in modes: modes.append(t)
            mc=Gtk.ComboBoxText()
            for t in modes: mc.append_text(t)
            now=f"{cur.get('width')}x{cur.get('height')}@{cur.get('refresh',0)/1000:.0f}Hz"
            if now in modes: mc.set_active(modes.index(now))
            sc=Gtk.ComboBoxText(); scales=['1','1.25','1.5','1.75','2']
            for t in scales: sc.append_text(t+'×')
            v=f"{o.get('scale',1):g}"; sc.set_active(scales.index(v) if v in scales else 0)
            def apply(n=name,mc=mc,sc=sc,old=(now,v)):
                mode=mc.get_active_text(); scale=scales[sc.get_active()]
                arg=(f'mode {mode} ' if mode else '')+f'scale {scale}'
                sh(f'swaymsg output {n} {arg}'); self.confirm(n,arg,f'mode {old[0]} scale {old[1]}' if old[0] in modes else f'scale {old[1]}')
            row=box(False,8,None,*( [mc] if modes else []),sc,button('Apply',apply,c='solid'))
            self.add(self.card(f"{name}: {o.get('make','')} {o.get('model','')}",f"{cur.get('width')} × {cur.get('height')}, position {o['rect']['x']},{o['rect']['y']}",row))
    def confirm(self,name,new,old):
        d=Gtk.MessageDialog(transient_for=self.w,modal=True,text='Keep these display settings?'); cls(d,'app')
        d.add_button('Revert',0); d.add_button('Keep',1); left=[12]
        def tick():
            left[0]-=1; d.format_secondary_text(f'Reverting in {left[0]} seconds.')
            if left[0]<=0: d.response(0); return False
            return True
        d.format_secondary_text('Reverting in 12 seconds.'); t=GLib.timeout_add_seconds(1,tick)
        def done(_,r):
            if left[0]>0: GLib.source_remove(t)
            if r==1: self.s['outputs'][name]=new; save(self.s)
            else: sh(f'swaymsg output {name} {old}')
            d.destroy(); self.shell.apply()
        d.connect('response',done); d.show()
    # ---- network and bluetooth
    def p_net(self,b):
        state=sh('nmcli radio wifi')
        self.add(self.card('Wi-Fi',f'Radio: {state or "unknown"}',button('Turn off' if state=='enabled' else 'Turn on',lambda:(sh('nmcli radio wifi '+('off' if state=='enabled' else 'on')),self.refresh()),c='solid')))
        def scan():
            seen=[]
            for l in sh('nmcli -t -f IN-USE,SIGNAL,SECURITY,SSID device wifi list --rescan yes',20).split('\n'):
                p=l.split(':',3)
                if len(p)==4 and p[3] and p[3] not in [x[3] for x in seen]: seen.append(p)
            return seen[:12]
        def rows(nets):
            if not nets: return [label('No networks found. A wired connection needs no setup.','sub',wrap=50)]
            out=[]
            for use,sig,sec,ssid in nets:
                ssid=ssid.replace('\\:',':'); pw=Gtk.Entry(visibility=False,placeholder_text='Password',width_chars=12)
                res=label('','sub')
                def connect(ssid=ssid,pw=pw,res=res):
                    res.set_text('Connecting…'); args=['nmcli','device','wifi','connect',ssid]+(['password',pw.get_text()] if pw.get_text() else [])
                    bg(lambda:subprocess.run(args,capture_output=True,text=True,timeout=45),lambda r:res.set_text('Connected' if getattr(r,'returncode',1)==0 else 'Failed'))
                ctl=box(False,4,None,res,*([pw] if sec else []),button('Connect',connect,c='solid'))
                out.append(self.card(ssid+(' ✓' if use=='*' else ''),f'Signal {sig}%  {sec or "Open"}',ctl))
            return out
        self.later_fill(scan,rows)
        self.add(button('Advanced (nmtui)',lambda:run('foot nmtui'),c='solid'))
    def p_bt(self,b):
        on='Powered: yes' in sh('bluetoothctl show',4)
        self.add(self.card('Bluetooth','On' if on else 'Off, or no adapter found',button('Turn off' if on else 'Turn on',lambda:(sh('rfkill unblock bluetooth'),sh('bluetoothctl power '+('off' if on else 'on'),6),self.refresh()),c='solid')))
        def scan():
            sh('bluetoothctl --timeout 6 scan on',10)
            return [l.split(' ',2)[1:] for l in sh('bluetoothctl devices').split('\n') if l.startswith('Device ')]
        def rows(devs):
            if not devs: return [label('No devices found.','sub')]
            out=[]
            for d in devs[:12]:
                mac,name=d[0],d[-1]; res=label('','sub'); linked='Connected: yes' in sh(f'bluetoothctl info {mac}',4)
                def act(mac=mac,res=res,linked=linked):
                    res.set_text('Working…')
                    cmd=f'bluetoothctl disconnect {mac}' if linked else f'bluetoothctl --timeout 20 pair {mac}; bluetoothctl trust {mac}; bluetoothctl --timeout 20 connect {mac}'
                    bg(lambda:sh(cmd,60),lambda r:self.refresh())
                out.append(self.card(name,mac,box(False,4,None,res,button('Disconnect' if linked else 'Connect',act,c='solid'))))
            return out
        self.later_fill(scan,rows)
        self.add(button('Open bluetoothctl',lambda:run('foot bluetoothctl'),c='solid'))
    def p_sound(self,b):
        c=box(True,8,'card'); self.shell.sliders(c); self.add(c)
    # ---- security
    def p_security(self,b):
        on='ENABLED=yes' in (open('/etc/ufw/ufw.conf').read() if os.path.exists('/etc/ufw/ufw.conf') else '')
        res=label('','sub',wrap=50)
        def toggle():
            pw=ask_password(self.w)
            if not pw: return
            cmd=['ufw','disable'] if on else ['sh','-c','ufw default deny incoming && ufw default allow outgoing && ufw --force enable']
            res.set_text('Working…'); bg(lambda:as_root(cmd,pw),lambda r:self.refresh() if r[0] else res.set_text(r[1]))
        self.add(self.card('Firewall (ufw)','On: incoming connections are blocked.' if on else 'Off.',button('Turn off' if on else 'Turn on',toggle,c='solid')),res)
        self.add(self.card('Lock screen','Win + L',button('Lock now',lambda:run('helium-lock'),c='solid')))
    # ---- HeliumDriver
    def p_drivers(self,b):
        self.add(label('HeliumDriver checks your hardware and suggests matching drivers. Installing needs internet.','sub',wrap=60))
        if LIVE: self.add(label('This is a live session: installed drivers are lost after a restart. For NVIDIA, install Helium to disk first.','sub',wrap=60))
        def rows(recs):
            if not recs: return [label('No supported devices detected.','sub')]
            out=[self.card(r['title'],r['detail']+('  Needed: '+', '.join(r['missing']) if r['missing'] else '  Everything is installed.')) for r in recs]
            want=sorted({p for r in recs for p in r['missing'] if not (LIVE and p.startswith(('nvidia','bcmwl')))})
            if want:
                log=label('','mono',wrap=70)
                def install():
                    pw=ask_password(self.w)
                    if not pw: return
                    go.set_sensitive(False); log.set_text('Installing…')
                    bg(lambda:as_root(['helium-driver','install']+want,pw,lambda l:log.set_text(l[:100])),
                       lambda r:self.finish_drivers(r,log,go))
                go=button(f'Install {len(want)} package{"s" if len(want)>1 else ""}'+('' if LIVE else ' and restart'),install,c='solid on')
                out+=[go,log]
            return out
        self.later_fill(drivers.recommend,rows)
    def finish_drivers(self,r,log,go):
        if isinstance(r,Exception) or not r[0]:
            log.set_text(f'Install failed.\n{r[1] if isinstance(r,tuple) else r}'); go.set_sensitive(True); return
        if LIVE: log.set_text('Installed into this live session.'); return
        d=Gtk.MessageDialog(transient_for=self.w,modal=True,text='Drivers installed'); cls(d,'app'); d.add_button('Restart later',0); d.add_button('Restart now',1); left=[15]
        def tick():
            left[0]-=1; d.format_secondary_text(f'Restarting in {left[0]} seconds.')
            if left[0]<=0: d.response(1); return False
            return True
        t=GLib.timeout_add_seconds(1,tick); d.format_secondary_text('Restarting in 15 seconds.')
        def done(_,x):
            if left[0]>0: GLib.source_remove(t)
            d.destroy()
            if x==1: run('systemctl reboot')
        d.connect('response',done); d.show()
    def p_fx(self,b):
        for k,t,d in [('transparency','Transparency','Frosted glass for the taskbar, Control Center, menus and widgets.'),
                      ('blur','Blur','With a GPU, windows such as Terminal and Files are blurred too. Turns off below 20% battery.'),
                      ('contrast','High contrast','Solid surfaces, strong borders, no shadows.'),
                      ('reduce','Reduce motion','Replace springs with a fade under 100 ms.')]:
            self.add(self.switch(k,t,d))
        if NOFX:
            flag=CONF+'/force-fx'; sw=Gtk.Switch(active=os.path.exists(flag))
            def force(w,_):
                if w.get_active(): os.makedirs(CONF,exist_ok=True); open(flag,'w').close()
                elif os.path.exists(flag): os.remove(flag)
            sw.connect('notify::active',force)
            self.add(label('This session draws without a GPU: panels use a blurred copy of the wallpaper, windows stay solid.','sub',wrap=60),
                     self.card('Try real window blur next sign-in','Experimental. If it crashes, Helium returns to this mode.',sw))
    def p_keys(self,b):
        g=Gtk.Grid(row_spacing=8,column_spacing=24); cls(g,'card')
        for n,(k,t) in enumerate([('Win','Start menu'),('Ctrl + Space','Command palette'),('Win + A','Control Center'),('Win + L','Lock screen'),('Win + I','Settings'),
                ('Win + ← / →','Snap left / right'),('Win + ↑ / ↓','Maximize / minimize'),('Win + T','Tile / float'),('Win + Enter','Terminal'),('Win + E','Files'),('Alt + F4','Close window')]):
            g.attach(label(k,'mono'),0,n,1,1); g.attach(label(t),1,n,1,1)
        self.add(g)
    def p_about(self,b):
        mem=int(open('/proc/meminfo').readline().split()[1])/1048576; du=shutil.disk_usage('/')
        for t,v in [('System','Helium Linux 2.1'),('Kernel',platform.release()),('Memory',f'{mem:.1f} GB'),('Storage',f'{du.free/2**30:.1f} GB free of {du.total/2**30:.1f} GB'),('Architecture',platform.machine())]:
            self.add(self.card(t,None,label(v,'mono')))
        if LIVE: self.add(self.card('Install Helium','Put this system on your disk.',button('Install…',lambda:run('helium-install'),c='solid on')))
