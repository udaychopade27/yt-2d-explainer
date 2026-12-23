"""Small original, reusable vector components. No network or raster dependency."""
from svg_factory import wrap
ART={
"vessel":'<g data-visual-part="container"><path d="M15 10v78q0 5 5 5h60q5 0 5-5V10" fill="#85dce5" fill-opacity=".25" stroke="#5ab9ce" stroke-width="3"/><path d="M17 40h66" stroke="#75cbd6" stroke-width="2"/></g>',
"particle_cluster":'<g data-visual-part="subject" fill="#d3a05b">'+''.join(f'<ellipse cx="{x}" cy="{y}" rx="4" ry="4"/>' for x,y in [(20,23),(39,35),(58,20),(70,48),(32,60),(53,72)])+'</g>',
"packet":'<g data-visual-part="subject"><path d="M16 30h68v40H16z" fill="#f4b65e" stroke="#213342" stroke-width="3"/><path d="M18 33l32 22 32-22" fill="none" stroke="#7a512a" stroke-width="3"/></g>',
"node":'<g data-visual-part="subject"><path d="M12 20h76v60H12z" fill="#375c70" stroke="#73b6c4" stroke-width="3"/><path d="M26 37h48M26 50h48M26 63h48" stroke="#bce0e5" stroke-width="3"/></g>',
"pendulum":'<g data-visual-part="support"><path d="M15 12h70" stroke="#85aab9" stroke-width="5"/><circle cx="50" cy="12" r="4" fill="#d4e3e8"/></g><g data-visual-part="arm"><path d="M50 12v63" stroke="#e0e5e9" stroke-width="3"/><circle cx="50" cy="78" r="13" fill="#f3b35e" stroke="#704927" stroke-width="2"/></g>',
}
def artwork(name):
    return wrap(ART[name])

# Original, readable silhouettes with separately tagged working parts.
ART333={
"laptop":'<g data-visual-part="subject"><rect x="13" y="14" width="74" height="50" rx="5" fill="#29475d" stroke="#95c6d0" stroke-width="3"/><rect x="19" y="20" width="62" height="37" fill="#172c40"/><path d="M13 66h74l10 12H3z" fill="#8aa8ba"/><path d="M40 69h20" stroke="#314d60" stroke-width="3"/></g>',
"server_rack":'<g data-visual-part="subject"><rect x="20" y="9" width="60" height="84" rx="4" fill="#233b50" stroke="#a0bac8" stroke-width="3"/>'+''.join(f'<rect x="27" y="{y}" width="46" height="16" rx="2" fill="#47677d"/><path d="M32 {y+5}h24m-24 5h24" stroke="#9bb5c1"/><circle cx="66" cy="{y+8}" r="3" fill="#64d1ae"/>' for y in (16,40,64))+'</g>',
"refrigerator":'<g data-visual-part="cabinet"><rect x="22" y="6" width="56" height="88" rx="5" fill="#c3d9df" stroke="#354f62" stroke-width="3"/><path d="M22 35h56M30 16v12m0 16v19" stroke="#476579" stroke-width="4"/><path d="M28 94v3m44-3v3" stroke="#243b50" stroke-width="5"/></g>',
"coil":'<g data-visual-part="subject"><path d="M9 18h68q12 0 12 10T77 38H23q-12 0-12 10t12 10h54q12 0 12 10T77 78H9" fill="none" stroke="#172c40" stroke-width="10"/><path d="M9 18h68q12 0 12 10T77 38H23q-12 0-12 10t12 10h54q12 0 12 10T77 78H9" fill="none" stroke="#dd985b" stroke-width="5"/></g>',
"hydraulic_cylinder":'<g data-visual-part="housing"><path d="M25 16v68h50V16M25 84h50" fill="#60849b" fill-opacity=".35" stroke="#91c6d4" stroke-width="4"/><path d="M30 60h40v19H30z" fill="#36b4ce" opacity=".6"/></g><g data-visual-part="piston"><path d="M47 10h6v38h20v8H27v-8h20z" fill="#eab968" stroke="#594c35" stroke-width="2"/><path d="M30 53h40" stroke="#ffe2a2" stroke-width="2"/></g>',
"valve":'<g data-visual-part="subject"><path d="M8 42h84v22H8z" fill="#588ca2" stroke="#193a51" stroke-width="3"/><path d="M30 35l40 36V35L30 71z" fill="#e1b258" stroke="#694529" stroke-width="3"/><path d="M50 49V15m-22 0h44" stroke="#b1ced5" stroke-width="6"/></g>',
"router":'<g data-visual-part="subject"><path d="M13 55h74l8 21H5z" fill="#385973" stroke="#8cb1c0" stroke-width="3"/><path d="M23 56V17m54 39V17" stroke="#8cb1c0" stroke-width="5"/><path d="M16 67h12m8 0h12" stroke="#66d6ae" stroke-width="3"/><circle cx="78" cy="67" r="4" fill="#e8ba62"/></g>',
}

ART333["planet_axis"]= '<g data-visual-part="subject"><circle cx="50" cy="50" r="31" fill="#25769b" stroke="#a6d4dd" stroke-width="2"/><path d="M32 25l13 6 3 13-8 8-12-4-5-12zM60 43l15 6-4 15-15 10-5-14z" fill="#56b585"/><path d="M50 9v82" stroke="#f5cd75" stroke-width="3" stroke-dasharray="4 3"/></g>'
