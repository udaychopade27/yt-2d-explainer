"""Original reusable environments and focal props; no topic-specific pilot templates."""
from illustration_v234 import item
from illustration_v235 import PROFILES as OLD_PROFILES
from svg_factory import wrap
import re

ART={
 "backpack":{
 "body":'<path d="M23 38Q23 19 40 17H60Q77 19 77 38V83Q77 89 69 89H31Q23 89 23 83Z" fill="#3c8e92" stroke="#1d4052" stroke-width="3"/>',
 "handle":'<path d="M42 19V10H58V19" fill="none" stroke="#274d5b" stroke-width="5" stroke-linejoin="round"/>',
 "pocket":'<path d="M31 58Q50 53 69 58V80H31Z" fill="#e2bd78" stroke="#274d5b" stroke-width="2"/><path d="M34 62H66" stroke="#765d43" stroke-width="2"/>',
 "straps":'<path d="M23 31Q9 36 13 77M77 31Q91 36 87 77" stroke="#46626d" stroke-width="5" fill="none"/>'},
 "microscope":{
 "base":'<path d="M14 82H84L91 93H8Z" fill="#385b70" stroke="#172e40" stroke-width="2"/>',
 "arm":'<path d="M58 17Q90 29 80 64Q75 79 59 83H44Q72 72 65 49L50 31Z" fill="#8ab8bd" stroke="#385b70" stroke-width="3"/>',
 "tube":'<path d="M37 8L57 16L43 45L23 37Z" fill="#dbe8df" stroke="#385b70" stroke-width="3"/><path d="M32 39L44 44L39 54L27 49Z" fill="#bf965a"/>',
 "stage":'<path d="M17 60H65V66H17Z" fill="#457681"/><rect x="31" y="55" width="18" height="5" fill="#e0b971"/>'},
 "battery":{
 "case":'<rect x="12" y="20" width="76" height="67" rx="6" fill="#536a78" stroke="#223e50" stroke-width="3"/>',
 "terminals":'<path d="M24 20V10H39V20M62 20V10H77V20" stroke="#d8ad61" stroke-width="6" fill="none"/>',
 "cells":'<path d="M23 35H43V73H23Z M57 35H77V73H57Z" fill="#83c1bc" stroke="#d9efdf" stroke-width="2"/>',
 "polarity":'<path d="M27 30H39M33 24V36M61 30H73" stroke="#f4e7c8" stroke-width="3"/>'}
}
PROFILES={**OLD_PROFILES,**{k:set(v) for k,v in ART.items()}}
ENVIRONMENTS=("residential_street","interior_hall","outdoor_path")
def artwork(name):return item(ART[name])
def environment(name,aspect,palette=None):
    if aspect not in ("9:16","16:9"):raise ValueError("Invalid aspect")
    w,h=(90,160) if aspect=="9:16" else (160,90)
    p=palette or ["#263b4e","#577b89","#c1d7ce","#d6ac6c","#344e56"]
    if not isinstance(p,list) or len(p)!=5 or any(not isinstance(c,str) or not re.fullmatch(r"#[0-9a-fA-F]{6}",c) for c in p):raise ValueError("Five hex colors required")
    a,b,c,d,e=p
    bg=f'<rect width="{w}" height="{h}" fill="{a}"/>'
    if name=="residential_street":
        for x,y,ww in ((.03,.30,.27),(.35,.21,.28),(.67,.36,.30)):
            bg+=f'<path d="M{w*x} {h*.71}V{h*y}L{w*(x+ww/2)} {h*(y-.08)}L{w*(x+ww)} {h*y}V{h*.71}Z" fill="{b}" stroke="{e}" stroke-width="1.5"/><rect x="{w*(x+.06)}" y="{h*(y+.1)}" width="{w*.08}" height="{h*.11}" fill="{c}"/><rect x="{w*(x+.15)}" y="{h*.57}" width="{w*.07}" height="{h*.14}" fill="{d}"/>'
        bg+=f'<path d="M0 {h*.71}H{w}V{h}H0Z" fill="{e}"/><path d="M0 {h*.79}H{w}" stroke="{c}" stroke-width="1.7"/>'
    elif name=="interior_hall":
        bg+=f'<path d="M0 0L{w*.22} {h*.16}H{w*.78}L{w} 0V{h}H0Z" fill="{b}"/><path d="M0 {h}L{w*.22} {h*.7}H{w*.78}L{w} {h}Z" fill="{e}"/><path d="M{w*.38} {h*.32}H{w*.62}V{h*.7}H{w*.38}Z" fill="{a}" stroke="{c}" stroke-width="2"/><circle cx="{w*.58}" cy="{h*.52}" r="1.5" fill="{d}"/>'
    elif name=="outdoor_path":
        bg+=f'<circle cx="{w*.78}" cy="{h*.17}" r="{w*.09}" fill="{d}"/><path d="M0 {h*.48}Q{w*.25} {h*.25} {w*.6} {h*.48}T{w} {h*.42}V{h}H0Z" fill="{b}"/><path d="M0 {h*.65}Q{w*.54} {h*.51} {w} {h*.65}V{h}H0Z" fill="{e}"/><path d="M{w*.10} {h}Q{w*.25} {h*.79} {w*.58} {h*.66}L{w*.72} {h*.66}Q{w*.56} {h*.79} {w*.8} {h}Z" fill="{d}"/>'
    else:raise ValueError("Unknown environment")
    return wrap(bg,w,h)
