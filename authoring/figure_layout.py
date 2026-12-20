"""Lossless document viewport and vector annotation, not molecular image generation."""
from pathlib import Path
import json,html
from PIL import Image
from docx.shared import Cm
from docx.oxml import OxmlElement,parse_xml

def load_layout(root):return json.loads((Path(root)/'design/image-layout.json').read_text(encoding='utf-8'))['figures']
def validate_viewport(path,spec):
 with Image.open(path) as image:width,height=image.size
 if [width,height]!=spec['source_dimensions']:raise ValueError('SOURCE_DIMENSIONS_CHANGED')
 x0,y0,x1,y1=spec['viewport_pixels']
 if not(0<=x0<x1<=width and 0<=y0<y1<=height):raise ValueError('INVALID_VIEWPORT')
 for marker in spec['markers']:
  x,y=marker['source_pixel']
  if not(x0<x<x1 and y0<y<y1):raise ValueError('MARKER_OUTSIDE_VIEWPORT')
 return width,height

def set_picture_viewport(picture,spec):
 width,height=spec['source_dimensions'];x0,y0,x1,y1=spec['viewport_pixels']
 fill=picture._inline.graphic.graphicData.pic.blipFill;rect=OxmlElement('a:srcRect')
 for key,value in [('l',x0/width),('t',y0/height),('r',(width-x1)/width),('b',(height-y1)/height)]:rect.set(key,str(round(value*100000)))
 fill.insert(1,rect)
 picture.height=round(picture.width*(y1-y0)/(x1-x0))

def add_vector_markers(paragraph,spec,width_cm,page_content_width_cm=17):
 x0,y0,x1,y1=spec['viewport_pixels'];height_cm=width_cm*(y1-y0)/(x1-x0);margin=(page_content_width_cm-width_cm)/2
 for index,marker in enumerate(spec['markers']):
  x,y=marker['source_pixel'];left=(margin+(x-x0)/(x1-x0)*width_cm)*72/2.54;top=(y-y0)/(y1-y0)*height_cm*72/2.54
  label=html.escape(marker['label']);oval=f'''<w:pict xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:v="urn:schemas-microsoft-com:vml"><v:oval id="atom_{label}_{index}" style="position:absolute;margin-left:{left-8:.2f}pt;margin-top:{top-8:.2f}pt;width:16pt;height:16pt;z-index:5;mso-position-horizontal-relative:text;mso-position-vertical-relative:line" strokecolor="#FFD54F" strokeweight="1.8pt" filled="false"/><v:shape id="label_{label}_{index}" style="position:absolute;margin-left:{left+11:.2f}pt;margin-top:{top-17:.2f}pt;width:31pt;height:20pt;z-index:6;mso-position-horizontal-relative:text;mso-position-vertical-relative:line" fillcolor="#17365D" stroked="false"><v:textbox inset="1pt,1pt,1pt,1pt"><w:txbxContent><w:p><w:pPr><w:spacing w:before="0" w:after="0"/></w:pPr><w:r><w:rPr><w:color w:val="FFFFFF"/><w:sz w:val="22"/></w:rPr><w:t>{label}</w:t></w:r></w:p></w:txbxContent></v:textbox></v:shape></w:pict>'''
  paragraph.add_run()._r.append(parse_xml(oval))

def svg_view(source,spec,output):
 """SVG clips the original PNG; no re-rendering, rotations or new atom pixels."""
 validate_viewport(source,spec);x0,y0,x1,y1=spec['viewport_pixels'];width=x1-x0;height=y1-y0
 import os
 href=Path(os.path.relpath(source,Path(output).parent)).as_posix()
 body=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img"><defs><clipPath id="canvas"><rect width="{width}" height="{height}"/></clipPath></defs><g clip-path="url(#canvas)"><image href="{html.escape(href)}" x="{-x0}" y="{-y0}" width="{spec["source_dimensions"][0]}" height="{spec["source_dimensions"][1]}"/>'
 for marker in spec['markers']:
  x,y=marker['source_pixel'];x-=x0;y-=y0;label=html.escape(marker['label'])
  body+=f'<circle cx="{x}" cy="{y}" r="12" fill="none" stroke="#FFD54F" stroke-width="2"/><rect x="{x+16}" y="{y-26}" width="38" height="24" rx="3" fill="#17365D"/><text x="{x+20}" y="{y-9}" fill="white" font-size="18" font-family="Arial">{label}</text>'
 Path(output).parent.mkdir(parents=True,exist_ok=True);Path(output).write_text(body+'</g></svg>',encoding='utf-8')
