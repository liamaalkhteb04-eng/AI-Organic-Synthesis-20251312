"""Typography only, including explicitly labelled unchanged-manuscript layout proofs."""
from pathlib import Path
from collections import Counter
import hashlib,json,re,zipfile,unicodedata
from markdown_it import MarkdownIt
from docx import Document
from docx.shared import Cm,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from PIL import Image
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def tokens(source):return MarkdownIt('commonmark').enable('table').parse(Path(source).read_text(encoding='utf-8'))
def plain(children):
 return ''.join(t.content if t.type in ['text','code_inline'] else ' ' if t.type in ['softbreak','hardbreak'] else '' for t in children or [])
def normalized(t):return re.sub(r'\s+','',unicodedata.normalize('NFKC',t).replace('\u00ad','').replace('\u200b',''))
def render(source,output,root,figures,identity=None,page_limit=None,layout_root=None):
 source=Path(source);output=Path(output);root=Path(root)
 if output.exists():raise FileExistsError('Preserve previous output')
 doc=Document();doc.settings.element.append(OxmlElement('w:doNotAutoCompressPictures'));sec=doc.sections[0];sec.page_width=Cm(21);sec.page_height=Cm(29.7)
 sec.left_margin=sec.right_margin=Cm(2);sec.top_margin=sec.bottom_margin=Cm(1.6);sec.header_distance=sec.footer_distance=Cm(.65)
 for name,size in {'Normal':11.5,'Title':20,'Heading 1':15,'Heading 2':13,'Heading 3':11.5,'Caption':10.5}.items():
  st=doc.styles[name];st.font.name='Malgun Gothic';st.font.size=Pt(size)
  fonts=st.element.get_or_add_rPr().get_or_add_rFonts()
  for k in ['ascii','hAnsi','eastAsia']:fonts.set(qn('w:'+k),'Malgun Gothic')
  pf=st.paragraph_format;pf.line_spacing=Pt(16.5 if name=='Normal' else 14 if name=='Caption' else size*1.25);pf.space_after=Pt(1.5);pf.widow_control=True
  if name.startswith('Heading') or name=='Title':st.font.color.rgb=RGBColor.from_string('17365D');pf.keep_with_next=True;pf.space_before=Pt(5)
  if name=='Caption':st.font.color.rgb=RGBColor.from_string('006C70');pf.keep_together=True
 if identity is None:
  for candidate in [root/'input.json',root/'data/model-run/input.json']:
   if candidate.is_file():identity=json.loads(candidate.read_text(encoding='utf-8-sig'));break
 target=(identity or {}).get('name_ko',(identity or {}).get('name','합성 대상'))
 sec.header.paragraphs[0].add_run(target+' 합성 경로 예측 및 근거 분석').font.size=Pt(9.5)
 sec.footer.paragraphs[0].alignment=WD_ALIGN_PARAGRAPH.CENTER
 fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');sec.footer.paragraphs[0]._p.append(fld)
 doc.core_properties.title=target+' 합성 경로의 AI 예측과 근거 검토';doc.core_properties.author='Solar Pro 4'
 assets={f['figure_id']:f for f in figures};used=[];paragraph_texts=[];bookmark=0
 from figure_layout import load_layout,validate_viewport,set_picture_viewport,add_vector_markers
 viewports=load_layout(layout_root) if layout_root else {}
 def inline(p,children):
  nonlocal bookmark
  bold=italic=False;href=None
  for t in children or []:
   if t.type=='strong_open':bold=True
   elif t.type=='strong_close':bold=False
   elif t.type=='em_open':italic=True
   elif t.type=='em_close':italic=False
   elif t.type=='link_open':href=t.attrGet('href')
   elif t.type=='link_close':href=None
   elif t.type in ['text','code_inline']:
    if href:
     h=OxmlElement('w:hyperlink')
     if href.startswith('#'):h.set(qn('w:anchor'),href[1:])
     else:
      if re.match(r'https?://',href):address=href
      else:
       relative,sep,fragment=href.partition('#')
       import os
       address=Path(os.path.relpath(root/relative,output.parent)).as_posix()+(sep+fragment if sep else '')
      h.set(qn('r:id'),p.part.relate_to(address,RT.HYPERLINK,is_external=True))
     r=OxmlElement('w:r');text=OxmlElement('w:t');text.text=t.content;r.append(text);h.append(r);p._p.append(h)
    else:r=p.add_run(t.content);r.bold=bold;r.italic=italic
   elif t.type in ['softbreak','hardbreak']:p.add_run(' ' if t.type=='softbreak' else '\n')
   elif t.type=='html_inline' and re.fullmatch(r'<br\s*/?>',t.content,re.I):p.add_run('\n')
   elif t.type=='html_inline' and re.fullmatch(r'<a id="[A-Za-z0-9_-]+">',t.content):
    name=re.search(r'id="([^"]+)"',t.content)[1];bookmark+=1;b=OxmlElement('w:bookmarkStart');b.set(qn('w:id'),str(bookmark));b.set(qn('w:name'),name);p._p.append(b);e=OxmlElement('w:bookmarkEnd');e.set(qn('w:id'),str(bookmark));p._p.append(e)
   elif t.type=='html_inline' and t.content=='</a>':pass
   else:raise ValueError('Unsupported inline token, no silent omission: '+t.type)
 def picture(image):
  fid=image.content
  if fid not in assets:raise ValueError('Unknown image '+fid)
  f=assets[fid];path=root/f['asset_path']
  if image.attrGet('src')!=f['asset_path'] or sha(path)!=f['sha256']:raise ValueError('Image contract mismatch '+fid)
  with Image.open(path) as im:width=min(f['width_cm'],17.0,14.5*im.width/im.height)
  p=doc.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.line_spacing=1.;p.paragraph_format.keep_with_next=True;p.paragraph_format.keep_together=True
  picture=p.add_run().add_picture(str(path),width=Cm(width))
  if fid in viewports:
   validate_viewport(path,viewports[fid]);set_picture_viewport(picture,viewports[fid]);add_vector_markers(p,viewports[fid],width)
  used.append(fid)
 ts=tokens(source);i=0;caption_next=False;prefix='';lists=[];pending_bookmarks=[]
 while i<len(ts):
  t=ts[i]
  if t.type in ['ordered_list_open','bullet_list_open']:lists.append([t.type=='ordered_list_open',int(t.attrGet('start') or 1)])
  elif t.type in ['ordered_list_close','bullet_list_close']:lists.pop()
  elif t.type=='list_item_open':prefix=str(lists[-1][1])+'. ' if lists[-1][0] else '• ';lists[-1][1]+=1
  elif t.type in ['heading_open','paragraph_open']:
   c=ts[i+1];images=[x for x in c.children or [] if x.type=='image']
   anchor_only=re.fullmatch(r'<a id="([A-Za-z0-9_-]+)"></a>',c.content.strip()) if t.type=='paragraph_open' else None
   if anchor_only:
    pending_bookmarks.append(anchor_only[1]);i+=2;continue
   if images:
    if len(images)!=1 or any(x.type!='image' for x in c.children):raise ValueError('Image must occupy its own paragraph')
    picture(images[0]);caption_next=True
   else:
    sty='Caption' if caption_next else 'Normal' if t.type=='paragraph_open' else ['Title','Heading 1','Heading 2','Heading 3'][min(int(t.tag[1:])-1,3)]
    p=doc.add_paragraph(style=sty)
    for anchor in pending_bookmarks:
     bookmark+=1;b=OxmlElement('w:bookmarkStart');b.set(qn('w:id'),str(bookmark));b.set(qn('w:name'),anchor);p._p.append(b);e=OxmlElement('w:bookmarkEnd');e.set(qn('w:id'),str(bookmark));p._p.append(e)
    pending_bookmarks.clear()
    if prefix:p.add_run(prefix);prefix=''
    inline(p,c.children);paragraph_texts.append(plain(c.children));caption_next=False
   i+=1
  elif t.type=='html_block':
   if t.content.strip()=='<!-- PAGE_BREAK -->':
    doc.add_page_break();i+=1;continue
   match=re.fullmatch(r'<a id="([A-Za-z0-9_-]+)"></a>\s*',t.content)
   if not match:raise ValueError('Unsupported block HTML')
   pending_bookmarks.append(match[1])
  elif t.type=='table_open':
   data=[];j=i+1
   while ts[j].type!='table_close':
    if ts[j].type=='tr_open':data.append([])
    elif ts[j].type=='inline':data[-1].append(ts[j])
    j+=1
   cols=len(data[0]);weights=[max(8,min(40,max(len(plain(row[k].children)) for row in data))) for k in range(cols)];widths=[17*w/sum(weights) for w in weights]
   if [plain(cell.children) for cell in data[0]]==['경로·단계','후보','촉매','용매1 / 용매2','시약1 / 시약2','순서 생성 점수']:
    widths=[2.6,.85,1.5,2.8,6.65,2.6]  # Keep a numeric score and its minus sign together.
   headers=[plain(cell.children) for cell in data[0]]
   if headers==['비교 항목','route-01','route-02','route-05']:widths=[2.5,4.4,5.3,4.8]
   if headers==['경로','단계','지지 근거','한계','정확도 판단']:widths=[2.2,2,4.2,4.5,4.1]
   if headers==['물질','배좌','물리량','생성열 kcal/mol','동일물질 상대값','단위','비교 범위']:widths=[4,1.1,3.1,2.6,2.3,2.2,1.7]
   if headers==['순물질','MP 추정 / DB (°C)','BP 추정 / DB (°C)','별도 문헌값 (°C)','출처·판단 범위']:widths=[3.8,2.4,2.4,3.2,5.2]
   tab=doc.add_table(rows=0,cols=cols);tab.style='Table Grid';tab.autofit=False
   for col,w in zip(tab.columns,widths):col.width=Cm(w)
   for ri,row in enumerate(data):
    cells=tab.add_row().cells
    for cell,val,w in zip(cells,row,widths):
     cell.width=Cm(w);p=cell.paragraphs[0];p.paragraph_format.line_spacing=Pt(14);p.paragraph_format.space_after=Pt(0);p.paragraph_format.keep_with_next=ri==0
     if re.fullmatch(r'(route|step)-\d+|kcal/mol',plain(val.children)):
      nowrap=OxmlElement('w:noWrap');cell._tc.get_or_add_tcPr().append(nowrap)
     inline(p,val.children);paragraph_texts.append(plain(val.children))
     for r in p.runs:r.font.size=Pt(10.5);r.bold=ri==0 or r.bold
     if ri==0:shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'EEF2F4');cell._tc.get_or_add_tcPr().append(shade)
    prop=tab.rows[-1]._tr.get_or_add_trPr();prop.append(OxmlElement('w:cantSplit'))
    if ri==0:prop.append(OxmlElement('w:tblHeader'))
   i=j
  elif t.type in ['fence','code_block']:raise ValueError('Unsupported code block; chemical SMILES belong in inline code')
  elif t.type not in ['heading_close','paragraph_close','list_item_close','blockquote_open','blockquote_close','inline']:raise ValueError('Unsupported token '+t.type)
  i+=1
 if caption_next:raise ValueError('Missing final caption')
 if pending_bookmarks:raise ValueError('Reference bookmark without following text')
 if Counter(used)!=Counter(assets.keys()):raise ValueError('Figure13 ownership mismatch')
 output.parent.mkdir(parents=True,exist_ok=True);doc.save(output)
 output.with_suffix('.layout.json').write_text(json.dumps({'science_prose_rewritten':False,'source_SHA256':sha(source),'figures':used,'source_text_events':paragraph_texts,'font_normal_pt':11.5,'font_table_pt':10.5,'page_limit':page_limit},ensure_ascii=False,indent=2),encoding='utf-8')
 return used
def source_texts(source):
 return [plain(t.children) for t in tokens(source) if t.type=='inline' and not any(c.type=='image' for c in t.children or [])]
def check_docx(source,docx,root,figures):
 from lxml import etree
 with zipfile.ZipFile(docx) as z:
  xml=etree.fromstring(z.read('word/document.xml'));ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
  text=''.join(xml.xpath('//w:t/text()',namespaces=ns));image_hashes=Counter(hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist() if n.startswith('word/media/'))
  texts=source_texts(source);missing=[x for x in texts if normalized(x) not in normalized(text)]
  expected=Counter(f['sha256'] for f in figures)
  anchors=xml.xpath('//w:hyperlink/@w:anchor',namespaces=ns);marks=xml.xpath('//w:bookmarkStart/@w:name',namespaces=ns)
  dangling=sorted(set(anchors)-set(marks))
  drawings=len(xml.xpath('//*[local-name()="drawing"]'))
 return {'pass':not missing and image_hashes==expected and drawings==len(figures) and not dangling,
         'missing_text_events':missing,'figure_count':drawings,'source_images_byte_identical':image_hashes==expected,'dangling_internal_citations':dangling,'pages':'requires Word'}
def check_pdf(source,pdf,figures,page_limit=None):
 import pymupdf as fitz
 # Word repeats running headers/footers between halves of a paragraph split over
 # pages. Remove only exact DOCX-bound headers in header bounds and page-number
 # footer blocks, never body content or arbitrary unmatched text.
 headers=set();docx=Path(pdf).with_suffix('.docx')
 if docx.is_file():
  from lxml import etree
  with zipfile.ZipFile(docx) as z:
   for name in z.namelist():
    if re.fullmatch(r'word/header\d+\.xml',name):
     text=''.join(etree.fromstring(z.read(name)).xpath('//*[local-name()="t"]/text()'))
     if text:headers.add(normalized(text))
 doc=fitz.open(pdf);body=[];running=[]
 for page in doc:
  for block in page.get_text('blocks'):
   is_header=block[1]<40 and normalized(block[4]) in headers
   is_footer=block[1]>page.rect.height-45 and block[4].strip()==str(page.number+1) and page.rect.width*.35<block[0]<page.rect.width*.65
   if is_header or is_footer:running.append({'page':page.number+1,'kind':'header' if is_header else 'page_number','text':block[4].strip(),'bbox':list(block[:4])})
   else:body.append(block[4])
 alltext=normalized(''.join(body))
 missing=[x for x in source_texts(source) if normalized(x) not in alltext]
 outbounds=[];images=0
 for i,page in enumerate(doc):
  imgs=page.get_image_info();images+=len(imgs)
  for b in page.get_text('blocks'):
   if b[0]<-1 or b[1]<-1 or b[2]>page.rect.width+1 or b[3]>page.rect.height+1:outbounds.append({'page':i+1,'bbox':list(b[:4])})
  for b in imgs:
   r=fitz.Rect(b['bbox'])
   if not page.rect.contains(r):outbounds.append({'page':i+1,'image_bbox':list(r)})
 # Rendering previews is a review aid; passing bounds does not prove legibility.
 previews=Path(pdf).parent/'page-previews';previews.mkdir(exist_ok=True)
 for i,page in enumerate(doc):page.get_pixmap(matrix=fitz.Matrix(.8,.8)).save(previews/f'page-{i+1:02d}.png')
 pages=len(doc);doc.close()
 return {'pass':0<pages and (page_limit is None or pages<=page_limit) and not missing and not outbounds and images==len(figures),
         'pages':pages,'figure_instances':images,'missing_text_events':missing,'out_of_page_bounds':outbounds,'visual_review':'PENDING','page_limit':page_limit,'within_assignment20':pages<=20,'running_blocks_separated_for_cross_page_matching':running}
