"""Original responsive support geometry for arbitrary native frame aspect."""
from cinematic import number

def support(box,aspect):
    """Native viewBox avoids a square SVG shrinking inside a thin support strip."""
    w,h=box[2:];number(w,1,100);number(h,1,100)
    ratio=w/h*(9/16 if aspect=="9:16" else 16/9)
    width=round(100*ratio,6)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} 100"><g data-visual-part="support"><rect x="0" y="0" width="{width}" height="100" rx="5" fill="#64748b"/><rect x="0" y="0" width="{width}" height="15" fill="#cbd5e1"/><rect x="0" y="80" width="{width}" height="20" fill="#334155"/></g></svg>'
