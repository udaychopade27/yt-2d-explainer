"""Original vector assets and recognition profiles; no external image services."""
import re
from svg_factory import wrap
from xml.sax.saxutils import escape

def group(name, content):
    return f'<g data-visual-part="{name}">{content}</g>'

def item(parts):
    return wrap(group("subject","".join(group(k,v) for k,v in parts.items())))

# Each profile defines a recognizable silhouette and separately addressable working details.
ILLUSTRATIONS={
 "computer": {
  "screen":'<path d="M13 13H87Q91 13 91 18V62H9V18Q9 13 13 13Z" fill="#273f55" stroke="#163043" stroke-width="2"/><path d="M16 20H84V53H16Z" fill="#7ad0d4"/><path d="M22 25H80L22 46Z" fill="#b6e5df" opacity=".45"/>',
  "keyboard":'<path d="M9 63H91L98 80Q98 86 91 86H9Q2 86 2 80Z" fill="#7297a6" stroke="#163043" stroke-width="2"/><path d="M19 69H81M16 73H84M38 79H62" stroke="#36596b" stroke-width="3" stroke-linecap="round"/>',
  "trackpad":'<rect x="39" y="76" width="22" height="6" rx="2" fill="#c7dce0"/>'},
 "network_server": {
  "chassis":'<path d="M20 14L33 5H78L87 14V91L73 97H20Z" fill="#172c3d" stroke="#0e2334" stroke-width="2"/><path d="M73 14L87 8V91L73 97Z" fill="#47667c"/>',
  "bays":''.join(f'<path d="M26 {y}H67V{y+12}H26Z" fill="#56798b"/><path d="M30 {y+4}h25" stroke="#b4cdd0" stroke-width="2"/>' for y in (22,39,56,73)),
  "indicators":''.join(f'<circle cx="62" cy="{y}" r="2.5" fill="#70e3a8"/>' for y in (28,45,62,79))},
 "phone": {
  "case":'<rect x="24" y="5" width="52" height="90" rx="10" fill="#21384a" stroke="#102634" stroke-width="2"/><rect x="28" y="12" width="44" height="73" rx="4" fill="#aedee0"/>',
  "display":'<path d="M28 55L44 40L57 50L72 29V84H28Z" fill="#4b9ca3"/><path d="M39 19H61" stroke="#315d70" stroke-width="3" stroke-linecap="round"/>',
  "controls":'<circle cx="50" cy="90" r="3" fill="#b9d0d7"/><path d="M76 27v13" stroke="#f1bd70" stroke-width="3"/>'},
 "pump": {
  "housing":'<path d="M18 47Q18 22 49 22H68V37H87V61H66Q55 79 34 72Q18 67 18 47Z" fill="#7196a6" stroke="#263f50" stroke-width="3"/><path d="M13 75H73V85H13Z" fill="#234759"/>',
  "impeller":'<circle cx="46" cy="48" r="19" fill="#234759" stroke="#b7d6d9" stroke-width="3"/><path d="M46 31L53 48L46 65L39 48Z" fill="#f5b95d"/><circle cx="46" cy="48" r="4" fill="#d5e2df"/>',
  "pipe":'<path d="M34 7H50V24H34Z M86 36H96V62H86Z" fill="#4d7184" stroke="#263f50" stroke-width="2"/>'},
 "heart": {
  "chambers":'<path d="M49 90C12 64 8 38 23 23C34 13 47 23 50 36C57 17 76 16 84 34C97 57 69 80 49 90Z" fill="#dd695e" stroke="#803d49" stroke-width="3"/><path d="M50 36Q44 57 49 88M24 35Q37 39 43 62M80 41Q66 40 58 67" fill="none" stroke="#903d4b" stroke-width="3"/>',
  "artery":'<path d="M50 38V13Q50 7 60 7H75V20H64V40" fill="#da6958" stroke="#8b4651" stroke-width="3"/>',
  "vein":'<path d="M31 33V9H43V34" fill="#719cc5" stroke="#345f8f" stroke-width="3"/>'},
 "car": {
  "body":'<path d="M7 57L16 42L35 29H66L82 44L94 50V72H8Z" fill="#d5a65d" stroke="#373e46" stroke-width="3"/><path d="M36 33H64L76 46H23Z" fill="#7baebe" stroke="#354f60" stroke-width="2"/>',
  "front_wheel":'<circle cx="76" cy="71" r="12" fill="#253849"/><circle cx="76" cy="71" r="5" fill="#a6b9c1"/>',
  "rear_wheel":'<circle cx="24" cy="71" r="12" fill="#253849"/><circle cx="24" cy="71" r="5" fill="#a6b9c1"/>',
  "lights":'<path d="M82 52H93V61H82Z" fill="#fff0ae"/><rect x="8" y="53" width="8" height="8" rx="2" fill="#b6484b"/>'},
 "tree_canopy": {
  "trunk":'<path d="M44 92L46 45H55L58 92Z" fill="#705545"/><path d="M51 68L32 47M53 56L72 37" stroke="#705545" stroke-width="5"/>',
  "canopy":'<path d="M18 49Q4 30 24 18Q35 5 49 15Q67 4 79 21Q99 33 82 48Q76 70 55 59Q28 74 18 49Z" fill="#3f8a79" stroke="#2d645c" stroke-width="2"/><path d="M22 36Q34 16 48 24Q62 12 74 28" fill="none" stroke="#7db49b" stroke-width="5" stroke-linecap="round"/>'},
 "satellite": {
  "bus":'<path d="M35 30L55 20L69 34V67L49 79L35 65Z" fill="#e0b56f" stroke="#465461" stroke-width="3"/><path d="M49 39H66V65H49Z" fill="#b38c51"/>',
  "panels":'<path d="M3 34H30V61H3Z M72 34H97V61H72Z" fill="#427aab" stroke="#b7d8e0" stroke-width="2"/><path d="M3 43H30M3 52H30M12 34V61M21 34V61M72 43H97M72 52H97M81 34V61M90 34V61" stroke="#9bc3d8" stroke-width="1"/>',
  "dish":'<path d="M44 23Q50 3 75 9Q63 29 44 23Z" fill="#d6e2e2" stroke="#536c7c" stroke-width="2"/><path d="M59 19L69 6" stroke="#536c7c" stroke-width="2"/>'}
}
PROFILES={k:set(v) for k,v in ILLUSTRATIONS.items()}

def artwork(name): return item(ILLUSTRATIONS[name])

def environment(name,aspect, palette=None):
    w,h=(90,160) if aspect=="9:16" else (160,90)
    palette=palette or ["#274658","#547B88","#B9D6D8","#D3A66B","#304C5C"]
    if not isinstance(palette,list) or len(palette)!=5 or any(not re.fullmatch(r"#[0-9a-fA-F]{6}",c) for c in palette):
        raise ValueError("Environment palette requires five hex colors")
    a,b,c,d,e=palette; floor=h*.73
    base=f'<rect width="{w}" height="{h}" fill="{a}"/>'
    if name in ("studio","office","laboratory"):
        base+=f'<path d="M0 {floor}H{w}V{h}H0Z" fill="{e}"/><path d="M0 {floor}H{w}" stroke="{c}" stroke-opacity=".4"/><rect x="{w*.09}" y="{h*.12}" width="{w*.39}" height="{h*.34}" rx="2" fill="{e}" stroke="{b}" stroke-width="2"/><rect x="{w*.12}" y="{h*.15}" width="{w*.33}" height="{h*.28}" fill="{c}"/><path d="M{w*.285} {h*.15}V{h*.43}" stroke="{b}" stroke-width="2"/>'
        base+=f'<path d="M{w*.58} {h*.57}H{w*.92}V{h*.64}H{w*.58}Z" fill="{d}"/><path d="M{w*.62} {h*.64}V{floor}M{w*.88} {h*.64}V{floor}" stroke="{b}" stroke-width="3"/><path d="M{w*.8} {h*.17}V{h*.30}H{w*.9}" stroke="{b}" stroke-width="2" fill="none"/><circle cx="{w*.9}" cy="{h*.30}" r="{h*.035}" fill="{d}"/>'
        if name=="laboratory":
            base+=f'<path d="M{w*.62} {h*.48}h{w*.08}v{h*.09}h{-w*.08}Z M{w*.75} {h*.43}h{w*.08}v{h*.14}h{-w*.08}Z" fill="{c}" stroke="{b}"/>'
    elif name in ("city","nature"):
        base+=f'<circle cx="{w*.74}" cy="{h*.17}" r="{h*.068}" fill="{d}"/>'
        if name=="city":
            for i in range(7):
                x=i*w/6; top=h*(.28+.05*(i%3)); bw=w*.13
                base+=f'<rect x="{x}" y="{top}" width="{bw}" height="{floor-top}" fill="{b if i%2 else e}"/>'
                for j in range(3):
                    base+=f'<rect x="{x+bw*.24}" y="{top+(j+1)*(floor-top)/4}" width="{bw*.5}" height="{h*.022}" fill="{c}" opacity=".65"/>'
        else:
            base+=f'<path d="M0 {h*.59}Q{w*.28} {h*.22} {w*.57} {h*.61}Q{w*.78} {h*.31} {w} {h*.53}V{h}H0Z" fill="{b}"/><path d="M0 {floor}Q{w*.3} {h*.65} {w} {h*.78}V{h}H0Z" fill="{e}"/>'
        base+=f'<path d="M0 {floor}Q{w*.5} {floor*.98} {w} {floor}V{h}H0Z" fill="{e}"/>'
    else: raise ValueError("Unknown illustrated environment")
    # Deliberate lighting band, not generated raster.
    base+=f'<path d="M0 0H{w*.6}L{w} {h*.55}V0Z" fill="{c}" opacity=".06"/>'
    return wrap(base,w,h)

ENVIRONMENTS=("studio","office","laboratory","city","nature")
