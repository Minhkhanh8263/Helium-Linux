# Single source of design tokens: shell, GTK apps, titlebars and notifications all read this.
import colorsys
R_OUT=12
def rin(pad): return max(4,R_OUT-pad)          # concentric radius
ACCENT='#a8503a'; ON_ACCENT='#ffffff'          # terracotta from the Dunes wallpaper
GLASS=0.84
BASE={'light':dict(win='#f4efe3',side='#eae3d2',card='#fffcf5',text='#1f2a3d',sub='#44506a',line='#1f2a3d',la=.13,ring='#a8503a'),
      'dark':dict(win='#1c2331',side='#171d29',card='#273042',text='#f2ede1',sub='#c6c2b8',line='#f2ede1',la=.12,ring='#ec9477')}
def set_accent(h):
    """user-picked accent: keep text on it and focus rings readable"""
    global ACCENT,ON_ACCENT
    ACCENT=h; ON_ACCENT=max(('#ffffff','#171b22'),key=lambda c:ratio(rgb(c),rgb(h)))
    for k,b in BASE.items():
        r=rgb(h); goal=0 if k=='light' else 255; f=0.0
        while ratio(r,rgb(b['win']))<4.5 and f<1: f+=0.05; r=tuple(v*(1-f)+goal*f for v in rgb(h))
        b['ring']=hexs(r)
def rgb(h): return tuple(int(h[i:i+2],16) for i in (1,3,5))
def hexs(c): return '#%02x%02x%02x'%tuple(int(round(v)) for v in c)
def rgba(h,a): return 'rgba(%d,%d,%d,%.3f)'%(rgb(h)+(a,))
def mica(base,tint,k=0.07):
    """opaque surface slightly tinted by the wallpaper, saturation capped at 8%"""
    c=[(b*(1-k)+t*k)/255 for b,t in zip(rgb(base),rgb(tint))]
    h,s,v=colorsys.rgb_to_hsv(*c)
    return hexs([x*255 for x in colorsys.hsv_to_rgb(h,min(s,0.08),v)])
def tokens(theme,tint=None,contrast=False):
    t=dict(BASE[theme])
    if tint:
        for k in ('win','side'): t[k]=mica(t[k],tint)
    if contrast:
        t['text']=t['sub']='#000000' if theme=='light' else '#ffffff'; t['la']=.8
    t['edge']=rgba(t['line'],t['la']); t['hover']=rgba(t['line'],.07); t['press']=rgba(t['line'],.15)
    return t
def shell_css(t,glass):
    return f'''
* {{ font-family:Inter; font-size:13px; text-shadow:none; -gtk-icon-shadow:none; outline-width:0; }}
window {{ background:transparent; }}
window.app {{ background:{t['win']}; color:{t['text']}; }}
.panel {{ background:{rgba(t['win'],GLASS if glass else 1)}; color:{t['text']}; border:1px solid {t['edge']}; border-radius:{R_OUT}px; }}
.bar {{ border-radius:0; border-width:1px 0 0 0; }}
label, image {{ color:{t['text']}; }}
label.sub {{ color:{t['sub']}; font-size:12px; }}
label.title {{ font-weight:600; }} label.h1 {{ font-size:20px; font-weight:600; }}
label.mono {{ font-family:"JetBrains Mono",monospace; font-size:12px; }}
button {{ background:transparent; border:1px solid transparent; box-shadow:none; border-radius:{rin(4)}px; padding:4px 8px; min-height:20px; min-width:20px;
  color:{t['text']}; transition:background-color 100ms ease-out, border-color 100ms ease-out; }}
button:hover {{ background:{t['hover']}; }} button:active {{ background:{t['press']}; }}
button:focus {{ border-color:{t['ring']}; }}
button.tile, button.solid {{ background:{t['card']}; border-color:{t['edge']}; }}
button.tile:hover, button.solid:hover {{ background-image:linear-gradient({t['hover']},{t['hover']}); }}
button.tile:focus {{ border-color:{t['ring']}; }}
button.on, button.on:hover {{ background:{ACCENT}; border-color:{ACCENT}; }}
button.on label, button.on image, window.app button.on label {{ color:{ON_ACCENT}; }}
button.task {{ border-bottom:3px solid transparent; }}
button.running {{ border-bottom-color:{t['edge']}; }} button.active {{ border-bottom-color:{t['ring']}; background:{t['hover']}; }}
button.nav {{ padding:8px 12px; border-left:3px solid transparent; }}
button.nav.sel {{ background:{t['hover']}; border-left-color:{t['ring']}; }}
entry {{ background:{t['card']}; color:{t['text']}; border:1px solid {t['edge']}; border-radius:{rin(4)}px; padding:8px 12px; box-shadow:none; }}
entry:focus {{ border-color:{t['ring']}; }}
list, list row {{ background:transparent; }}
list row {{ border-radius:{rin(4)}px; padding:8px; }} list row:selected {{ background:{t['press']}; }}
list row:selected label {{ background:transparent; color:{t['text']}; }}
.card {{ background:{t['card']}; border:1px solid {t['edge']}; border-radius:{rin(4)}px; padding:12px 16px; }}
.side {{ background:{t['side']}; border-right:1px solid {t['edge']}; }}
.handle {{ background:rgba(110,120,140,0.85); border-radius:2px; min-width:120px; min-height:4px; }}
tooltip, tooltip.background {{ background:{t['card']}; border:1px solid {t['edge']}; border-radius:{rin(4)}px; box-shadow:none; }}
tooltip label, tooltip * {{ color:{t['text']}; }}
separator {{ background:{t['edge']}; min-height:1px; min-width:1px; }}
scale trough {{ background:{t['press']}; border:0; min-height:4px; border-radius:2px; }}
scale highlight {{ background:{ACCENT}; border:0; }}
scale slider {{ background:#fff; border:1px solid rgba(0,0,0,.35); box-shadow:none; min-width:16px; min-height:16px; }}
switch {{ background:{t['press']}; border:1px solid {t['edge']}; border-radius:12px; font-size:0; }}
switch:checked {{ background:{ACCENT}; }}
switch slider {{ background:#fff; border:1px solid rgba(0,0,0,.3); border-radius:10px; min-width:18px; min-height:18px; box-shadow:none; }}
switch:focus {{ border-color:{t['ring']}; }}
label.serif {{ font-family:"Source Serif 4"; font-size:17px; font-weight:600; }}
label.serif.big {{ font-size:22px; }}
label.temp {{ font-family:"Source Serif 4"; font-size:40px; font-weight:600; }}
label.tip {{ font-family:"Source Serif 4"; font-size:16px; }}
.pad {{ padding:16px; }}
button.tiny {{ padding:2px; min-width:16px; min-height:16px; border-radius:10px; }}
.clockface {{ padding:0; }}
window.app label {{ color:{t['text']}; }}
button.winbtn {{ padding:0; min-width:24px; min-height:20px; border-radius:6px; }} button.winbtn.close:hover {{ background:#c4453a; }}
label.day {{ min-width:26px; min-height:24px; border-radius:12px; }} label.day.today {{ background:{ACCENT}; color:{ON_ACCENT}; font-weight:600; }}
.circle {{ background:{t['press']}; border-radius:18px; min-width:36px; min-height:36px; }} .circle.on {{ background:{ACCENT}; }}
.widgets .card {{ border-radius:{R_OUT}px; }}
progressbar trough {{ background:{t['press']}; border:0; min-height:6px; border-radius:3px; }}
progressbar progress {{ background:{ACCENT}; border:0; min-height:6px; border-radius:3px; }}
scrollbar {{ background:transparent; border:0; }} scrollbar slider {{ background:{t['press']}; min-width:4px; border-radius:4px; }}
'''
def gtk_css(theme):
    t=tokens(theme); v='-dark' if theme=='dark' else ''
    return f'''@import url("resource:///org/gtk/libgtk/theme/Adwaita/gtk-contained{v}.css");
* {{ outline-color:{t['ring']}; }}
window, .background {{ background-color:{t['win']}; color:{t['text']}; }}
.view, iconview, treeview.view, textview text {{ background-color:{t['card']}; color:{t['text']}; }}
.sidebar, .sidebar .view, .sidebar treeview.view {{ background-color:{t['side']}; }}
toolbar, menubar, headerbar, .titlebar, statusbar {{ background-image:none; background-color:{t['win']}; box-shadow:none; border-color:{t['edge']}; }}
button {{ border-radius:{rin(6)}px; background-image:none; box-shadow:none; text-shadow:none; }}
entry {{ border-radius:{rin(6)}px; }} entry:focus {{ border-color:{t['ring']}; box-shadow:none; }}
menu, .menu, .context-menu {{ border-radius:{R_OUT}px; padding:4px; background-color:{t['card']}; border:1px solid {t['edge']}; }}
menuitem {{ border-radius:{rin(4)}px; padding:6px 10px; }}
menuitem:hover, row:hover {{ background-color:{t['hover']}; color:{t['text']}; }}
*:selected, .view:selected, treeview.view:selected, row:selected, row:selected label {{ background-color:{ACCENT}; color:{ON_ACCENT}; }}
selection {{ background-color:{ACCENT}; color:{ON_ACCENT}; }}
tooltip {{ border-radius:{rin(4)}px; }}
'''
def mako_conf(t,glass,dnd_section=True):
    a='e6' if glass else 'ff'
    return f'''font=Inter 11
background-color={t['win']}{a}
text-color={t['text']}
border-color={t['line']}30
border-size=1
border-radius={R_OUT}
padding=12
margin=8
default-timeout=5000
anchor=top-right

[mode=dnd]
invisible=1
'''
# ---- contrast lock: text must stay >= 4.5:1 on glass over any wallpaper
def lum(c):
    f=lambda v: v/12.92 if v<=0.04045 else ((v+0.055)/1.055)**2.4
    r,g,b=(f(x/255) for x in c); return .2126*r+.7152*g+.0722*b
def ratio(a,b):
    x,y=sorted((lum(a),lum(b)),reverse=True); return (x+.05)/(y+.05)
def audit():
    worst={}
    walls=['#ffffff','#000000','#ff0000','#00ff00','#0000ff','#ffff00','#ff00ff','#00ffff']
    for th in BASE:
        t=tokens(th); vals=[]
        for w in walls:
            bg=[GLASS*a+(1-GLASS)*b for a,b in zip(rgb(t['win']),rgb(w))]
            vals+= [ratio(rgb(t['text']),bg),ratio(rgb(t['sub']),bg)]
        worst[th]=(round(min(vals),2),round(ratio(rgb(t['ring']),rgb(t['win'])),2))
    worst['accent']=round(ratio(rgb(ON_ACCENT),rgb(ACCENT)),2)
    return worst
