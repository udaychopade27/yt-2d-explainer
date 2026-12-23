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
