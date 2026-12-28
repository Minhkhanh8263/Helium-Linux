# Shared by the login screen (arh) and the session lock: clock -> blurred password -> unlock.
from common import *
from widgets import ClockFace, date_text, audio_card, tip_card
class LockView(Gtk.Overlay):
    def __init__(self,s,user,auth,on_done,media=False,tip=None,extra=None,busy_text='Checking…',action='Unlock'):
        super().__init__(); self.s,self.auth,self.on_done=s,auth,on_done
        self.tok=t=T.tokens(s['theme'],None,False); self.open=False; self.busy=False; self.blur=0.0; self.leave=0.0; self.shake_x=0.0
        self.bg=Gtk.DrawingArea(); self.bg.connect('draw',self.paint); self.add(self.bg)
        W,H=screen()
        # clock block
        self.clock=ClockFace(112,t['text'],center=True,reduce=s['reduce'])
        self.top=box(True,0,None,label(date_text(),'serif big',.5),self.clock); self.top.set_halign(Gtk.Align.CENTER); self.top.set_valign(Gtk.Align.START)
        self.top.set_margin_end(120); self.add_overlay(self.top)      # clear of the balloons
        # cards along the bottom
        self.cards=box(False,16); self.cards.set_halign(Gtk.Align.CENTER); self.cards.set_valign(Gtk.Align.END); self.cards.set_margin_bottom(40)
        for c in ([audio_card(t)] if media else [])+[tip_card(tip)]:
            f=cls(box(True,0),'panel','pad'); f.set_size_request(290,-1); f.pack_start(c,True,True,0); self.cards.pack_start(f,False,False,0)
        self.add_overlay(self.cards)
        self.hint=label('Press any key or click to unlock' ,'sub',.5); self.hint.set_halign(Gtk.Align.CENTER); self.hint.set_valign(Gtk.Align.CENTER); self.add_overlay(self.hint)
        # password block
        av=label(user[0].upper(),'avatar',.5); av.set_halign(Gtk.Align.CENTER); av.set_size_request(72,72)
        self.pw=Gtk.Entry(visibility=False,placeholder_text='Password',width_chars=24)
        eye=Gtk.EntryIconPosition.SECONDARY; self.pw.set_icon_from_icon_name(eye,'view-reveal-symbolic')
        self.pw.connect('icon-press',lambda w,*_:w.set_visibility(not w.get_visibility()))
        self.pw.connect('activate',self.submit); self.pw.connect('changed',lambda *_:self.bg.queue_draw())
        self.msg=label('','sub',.5,wrap=32); self.busy_text=busy_text
        self.go=button(action,self.submit,c='primary')
        self.form=box(True,12,'panel login',av,label(user,'serif big',.5),self.pw,self.go,self.msg)
        col=box(True,12,None,self.form)
        if extra: col.pack_start(extra,False,False,0)
        self.col=col; col.set_halign(Gtk.Align.CENTER); col.set_valign(Gtk.Align.CENTER); col.set_no_show_all(True); self.add_overlay(col)
        self.formspring=Spring(self.apply_form,0.0,k=260,c=24)
        css=Gtk.CssProvider(); css.load_from_data((T.shell_css(t,True)+f'''
        .login {{ padding:24px 32px; }} label.avatar {{ font-size:30px; background:{T.ACCENT}; color:{T.ON_ACCENT}; border-radius:36px; }}
        button.primary, button.primary:hover {{ background:{T.ACCENT}; border-color:{T.ACCENT}; padding:8px; }} button.primary label {{ color:{T.ON_ACCENT}; font-weight:600; }}
        ''').encode())
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),css,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION+1)
        Icon.color=t['text']
        self.intro=Spring(self.apply_intro,0.0,k=200,c=18); self.apply_intro(0); self.intro.to(1,reduce=s['reduce'])
        self.timer=GLib.timeout_add(1000,lambda:self.bg.queue_draw() or True)
    def paint(self,w,cr):
        W,H=w.get_allocated_width(),w.get_allocated_height()
        try:
            path=wall_path(self.s)
            Gdk.cairo_set_source_pixbuf(cr,cover(path,W,H) if not hasattr(self,'sharp') else self.sharp,0,0)
            if not hasattr(self,'sharp'): self.sharp=cover(path,W,H)
            cr.paint()
            if self.blur>0.01:
                Gdk.cairo_set_source_pixbuf(cr,blurred(path,W,H),0,0); cr.paint_with_alpha(min(1,self.blur))
                cr.set_source_rgba(0,0,0,0.12*min(1,self.blur)); cr.paint()
        except GLib.Error:
            cr.set_source_rgb(*[v/255 for v in T.rgb(self.tok['win'])]); cr.paint()
        return False
    def apply_intro(self,p):
        H=screen()[1]; self.top.set_margin_top(int(64-(1-p)*30)); self.top.set_opacity(max(0,min(1,p))); self.cards.set_opacity(max(0,min(1,p)))
    def apply_form(self,p):
        q=max(0,min(1,p)); self.blur=q; self.col.set_opacity(q); self.col.set_margin_top(int(max(0,(1-p)*80)))
        self.hint.set_opacity(1-q); self.cards.set_opacity(1-q*0.0); self.top.set_margin_top(int(64-40*q)); self.bg.queue_draw()
        if p<=0.003 and not self.open: self.col.hide()
    def reveal(self):
        if self.open: return
        self.open=True; self.col.set_no_show_all(False); self.col.show_all()
        W,H=screen()
        if H<900: self.cards.hide()          # not enough room for both on short screens
        self.formspring.to(1,reduce=self.s['reduce']); self.pw.grab_focus()
    def dismiss(self):
        self.open=False; self.cards.show(); self.pw.set_text(''); self.msg.set_text(''); self.formspring.to(0,reduce=self.s['reduce'])
    def key(self,_,e):
        if not self.open:
            self.reveal()
            u=Gdk.keyval_to_unicode(e.keyval)
            if u>32: self.pw.set_text(chr(u)); self.pw.set_position(-1)
            return True
        if e.keyval==Gdk.KEY_Escape: self.dismiss(); return True
        if Gdk.Keymap.get_for_display(Gdk.Display.get_default()).get_caps_lock_state(): self.msg.set_text('Caps Lock is on')
        return False
    def click(self,*_):
        self.reveal(); return False
    def submit(self,*_):
        if self.busy or not self.pw.get_text(): return
        self.busy=True; secret=self.pw.get_text(); self.msg.set_text(self.busy_text); self.pw.set_sensitive(False); self.go.set_sensitive(False)
        def done(ok):
            self.busy=False; self.pw.set_sensitive(True); self.go.set_sensitive(True)
            if ok is True: return self.unlock()
            self.msg.set_text(f'Could not check the password: {ok}' if isinstance(ok,Exception) else 'Wrong password. Try again.')
            self.pw.set_text(''); self.pw.grab_focus()
            if not self.s['reduce']:
                sp=Spring(lambda x:(self.form.set_margin_start(int(max(0,x))),self.form.set_margin_end(int(max(0,-x)))),0.0,k=900,c=14)
                sp.v=900.0; sp.to(0.0)
        bg(lambda:self.auth(secret),done)
    def unlock(self):
        """content lifts away while the blur clears"""
        GLib.source_remove(self.timer)
        def apply(p):
            a=max(0,1-p); self.col.set_opacity(a); self.col.set_margin_bottom(int(p*120)); self.top.set_opacity(a); self.cards.set_opacity(a)
            self.blur=a; self.bg.queue_draw()
        sp=Spring(apply,0.0,k=220,c=30); sp.to(1.0,self.on_done,self.s['reduce'])
