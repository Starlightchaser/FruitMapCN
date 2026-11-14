"""Render editable JSON diagram sources to SVG; optional Pillow emits PNG previews.

Run from the repository root: python docs/diagrams/render.py docs/diagrams/NAME.json
SVG uses Python's standard library. PNG additionally requires Pillow and a CJK font.
"""
from pathlib import Path
from html import escape
import hashlib,json,math,sys

PALETTE={'ink':'#193746','muted':'#566A72','line':'#8A9B9F','teal':'#166C68','source':'#F1F3F3','confirmed':'#166C68','derived':'#E7F1F4','white':'#FFFFFF','amber':'#A66D24','pending':'#FAF1E3','layer':'#F8FAFA'}

def render(path):
    raw=path.read_bytes();d=json.loads(raw);w,h=d['width'],d['height'];parts=[]
    source_hash=hashlib.sha256(raw).hexdigest()
    parts += [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="title desc">',f'<title id="title">{escape(d["title"])}</title>',f'<desc id="desc">{escape(d["description"])}</desc>',f'<metadata>Source: {escape(path.name)}; SHA256: {source_hash}; renderer: render.py</metadata>',f'<rect width="{w}" height="{h}" fill="#FFFFFF"/>']
    try:
        from PIL import Image,ImageDraw,ImageFont
        image=Image.new('RGB',(w*2,h*2),PALETTE['white']);draw=ImageDraw.Draw(image)
        candidates=[Path('C:/Windows/Fonts/msyh.ttc'),Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')]
        font=next((p for p in candidates if p.exists()),None)
        if font is None:image=None
    except ImportError:image=None
    bounds=[]
    def color(name):return PALETTE.get(name,name)
    def txt(x,y,value,size=22,tone='ink',bold=False,align='middle'):
        fill=color(tone);parts.append(f'<text x="{x}" y="{y}" text-anchor="{align}" dominant-baseline="central" font-family="Microsoft YaHei,Noto Sans CJK SC,sans-serif" font-size="{size}" font-weight="{600 if bold else 400}" fill="{fill}">{escape(str(value))}</text>')
        if image:
            bold_font=font.with_name('msyhbd.ttc') if font.name=='msyh.ttc' else font.with_name('NotoSansCJK-Bold.ttc')
            f=ImageFont.truetype(str(bold_font if bold and bold_font.exists() else font),int(size*2));anchor='mm' if align=='middle' else 'lm'
            box=draw.textbbox((x*2,y*2),str(value),font=f,anchor=anchor)
            assert 0<=box[0]<=box[2]<=w*2 and 0<=box[1]<=box[3]<=h*2,(path.name,value,box)
            draw.text((x*2,y*2),str(value),font=f,fill=fill,anchor=anchor,stroke_width=0)
            bounds.append({'text':value,'bounds':[v/2 for v in box]})
    def line(points,tone='line',arrow=False,dash=False,width=2):
        fill=color(tone);coords=' '.join(f'{x},{y}' for x,y in points)
        parts.append(f'<polyline points="{coords}" fill="none" stroke="{fill}" stroke-width="{width}" stroke-linejoin="round"'+(' stroke-dasharray="6 5"' if dash else '')+'/>')
        if image:
            for (x1,y1),(x2,y2) in zip(points,points[1:]):
                length=math.hypot(x2-x1,y2-y1)
                if not dash:draw.line([(x1*2,y1*2),(x2*2,y2*2)],fill=fill,width=width*2)
                else:
                    for start in range(0,int(length),12):
                        end=min(start+7,length)
                        draw.line([(2*(x1+(x2-x1)*start/length),2*(y1+(y2-y1)*start/length)),(2*(x1+(x2-x1)*end/length),2*(y1+(y2-y1)*end/length))],fill=fill,width=width*2)
        if arrow:
            x,y=points[-1];px,py=points[-2];a=math.atan2(y-py,x-px)
            vertices=[(x,y),(x-11*math.cos(a)+4.5*math.sin(a),y-11*math.sin(a)-4.5*math.cos(a)),(x-11*math.cos(a)-4.5*math.sin(a),y-11*math.sin(a)+4.5*math.cos(a))]
            parts.append('<polygon points="'+' '.join(f'{a:.1f},{b:.1f}' for a,b in vertices)+f'" fill="{fill}"/>')
            if image:draw.polygon([(a*2,b*2) for a,b in vertices],fill=fill)
    for s in d['elements']:
        kind=s['type']
        if kind=='line':line(s['points'],s.get('tone','line'),s.get('arrow',False),s.get('dash',False),s.get('width',2))
        elif kind=='text':txt(s['x'],s['y'],s['text'],s.get('size',22),s.get('tone','ink'),s.get('bold',False),s.get('align','middle'))
        elif kind in ['box','layer']:
            x,y,bw,bh=s['x'],s['y'],s['w'],s['h'];fill=color(s.get('fill','white'));stroke=color(s.get('stroke','line'))
            parts.append(f'<rect x="{x}" y="{y}" width="{bw}" height="{bh}" rx="4" fill="{fill}" stroke="{stroke}" stroke-width="1"'+(' stroke-dasharray="6 4"' if s.get('dash') else '')+'/>')
            if image:draw.rounded_rectangle((x*2,y*2,(x+bw)*2,(y+bh)*2),8,fill=fill,outline=stroke,width=2)
            labels=s.get('lines',[]);size=s.get('size',22);gap=s.get('gap',29)
            for i,t in enumerate(labels):txt(x+bw/2,y+bh/2+(i-(len(labels)-1)/2)*gap,t,size,s.get('tone','ink'),True)
        elif kind=='diamond':
            x,y,rx,ry=s['x'],s['y'],s['rx'],s['ry'];points=[(x,y-ry),(x+rx,y),(x,y+ry),(x-rx,y)]
            fill=color('derived');stroke=color('teal')
            parts.append('<polygon points="'+' '.join(f'{a},{b}' for a,b in points)+f'" fill="{fill}" stroke="{stroke}"/>')
            if image:draw.polygon([(a*2,b*2) for a,b in points],fill=fill,outline=stroke,width=2)
            for i,t in enumerate(s['lines']):txt(x,y+(i-(len(s['lines'])-1)/2)*27,t,s.get('size',21),'teal',True)
        else:raise ValueError(kind)
    parts.append('</svg>');path.with_suffix('.svg').write_text('\n'.join(parts)+'\n',encoding='utf8',newline='\n')
    if image:image.save(path.with_suffix('.png'),optimize=True)
    print(json.dumps({'source':path.name,'sha256':source_hash,'svg':path.with_suffix('.svg').name,'png':bool(image),'text_bounds_checked':len(bounds)},ensure_ascii=False))

if __name__=='__main__':
    for filename in sys.argv[1:]:render(Path(filename))
