"""Read-only package audit + isolated offline tests. Never invokes Solar or a model."""
from pathlib import Path
from urllib.parse import unquote,urlsplit
import argparse,ast,builtins,contextlib,hashlib,io,json,os,re,shutil,socket,subprocess,sys,tempfile,unittest,zipfile
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,x):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(x if isinstance(x,str) else json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def anchor_exists(path,anchor):
 if not anchor or path.suffix.lower()!='.md':return True
 text=path.read_text(encoding='utf-8-sig')
 if 'id="'+anchor+'"' in text:return True
 headings=re.findall(r'^#{1,6}\s+(.+?)\s*$',text,re.M)
 return anchor in [re.sub(r'[^\w\s-]','',x.lower()).strip().replace(' ','-') for x in headings]
def local_link(source,target):
 target=unquote(target.strip().strip('<>'))
 if not target or re.match(r'^(?:https?|mailto|data):',target,re.I):return None
 file,sep,fragment=target.partition('#');path=(source.parent/file).resolve() if file else source.resolve()
 if not path.is_relative_to(ROOT.resolve()):return {'file':source.relative_to(ROOT).as_posix(),'reason':'outside package','target':target}
 if not path.is_file() or not anchor_exists(path,fragment):return {'file':source.relative_to(ROOT).as_posix(),'reason':'missing file/anchor','target':target}
 return None
def static_audit():
 broken=[];absolute=[];secrets=[];syntax=[];private_files=[];large=[]
 drive=re.compile(r'(?i)\b[A-Z]:(?:\\+|/)|/(?:Users|home)/[A-Za-z0-9_.-]+/')
 patterns={
  'private_key':re.compile(r'-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----'),
  'provider_key':re.compile(r'\b(?:sk-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AIza[\w-]{25,})'),
  'jwt':re.compile(r'\beyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{15,}\b'),
  'credential_literal':re.compile(r'(?i)["\'](?:api_key|access_token|password|authorization)["\']\s*:\s*["\'](?!\s*["\']|\[REDACTED\]|not_|environment|Bearer \+)[A-Za-z0-9_+/.=-]{16,}["\']')}
 def check_text(file,text):
  if drive.search(text):absolute.append(file)
  for label,pat in patterns.items():
   if pat.search(text):secrets.append({'file':file,'kind':label})
  if re.search(r'(?i)\bAbdo\b',text):secrets.append({'file':file,'kind':'private_local_login'})
 for p in ROOT.rglob('*'):
  if not p.is_file() or any(x in p.parts for x in ['.git','.venv-report','__pycache__','runs','offline-tests']):continue
  rel=p.relative_to(ROOT).as_posix()
  if p.stat().st_size>=100*1024*1024:large.append(rel)
  if p.name in ['.env','auth.json','credentials.json','id_rsa'] or 'private' in p.relative_to(ROOT).parts:private_files.append(rel)
  if p.suffix=='.docx':
   import xml.etree.ElementTree as ET
   with zipfile.ZipFile(p) as z:
    for name in z.namelist():
     if name.endswith('.xml') or name.endswith('.rels'):check_text(rel+'::'+name,z.read(name).decode('utf-8',errors='replace'))
    for item in ET.fromstring(z.read('word/_rels/document.xml.rels')):
     if item.attrib.get('Type','').endswith('/hyperlink'):
      issue=local_link(p,item.attrib['Target'])
      if issue:broken.append(issue)
   continue
  if p.suffix=='.pdf':
   import pymupdf
   with pymupdf.open(p) as doc:
    check_text(rel,json.dumps(doc.metadata,ensure_ascii=False)+'\n'+''.join(pg.get_text() for pg in doc))
    for page in doc:
     for link in page.get_links():
      if link.get('file'):
       issue=local_link(p,link['file'])
       if issue:broken.append(issue)
   continue
  if p.suffix.lower() in ['.png','.jpg','.gz']:continue
  try:text=p.read_text(encoding='utf-8-sig')
  except UnicodeDecodeError:continue
  # The scanner's own patterns are source code, not credentials.
  if p.resolve()!=Path(__file__).resolve():check_text(rel,text)
  if p.suffix=='.py':
   try:ast.parse(text)
   except SyntaxError as e:syntax.append({'file':rel,'line':e.lineno})
  if p.suffix=='.md':
   text=re.sub(r'```.*?```','',text,flags=re.S)
   for target in re.findall(r'!?\[[^\]\n]*\]\(([^\n]+?)\)',text):
    issue=local_link(p,target)
    if issue:broken.append(issue)
 preservation=load(ROOT/'provenance/final-report-preservation.json')
 changed_reports=[x['file'] for x in preservation if sha(ROOT/x['file'])!=x['original_sha256']]
 manifest=load(ROOT/'PACKAGE-MANIFEST.json') if (ROOT/'PACKAGE-MANIFEST.json').exists() else None
 missing=[]
 if manifest:
  for name,h in manifest['files'].items():
   if not (ROOT/name).is_file() or sha(ROOT/name)!=h:missing.append(name)
 missing_units=[]
 for key,unit in load(ROOT/'authoring/writer/data/evidence-units.json').items():
  prov=unit.get('provenance',{})
  if prov.get('source_file'):
   path=ROOT/prov['source_file']
   if not path.is_file() or sha(path)!=prov['source_sha256']:missing_units.append(key)
  else:
   for name in prov.get('files',[]):
    if not (ROOT/'authoring/writer/data/bonus'/name).is_file():missing_units.append(key+':'+name)
 figure_errors=[]
 figures=load(ROOT/'report/figure-manifest.json')
 if len(figures)!=13:figure_errors.append('expected13')
 for f in figures:
  if not (ROOT/'report'/f['path']).is_file() or sha(ROOT/'report'/f['path'])!=f['sha256']:figure_errors.append(f['figure_id'])
 result={'broken_local_links':broken,'personal_absolute_path_files':sorted(set(absolute)),'credential_findings':secrets,'private_files':private_files,'python_syntax_errors':syntax,'over100MB_files':large,'final_report_changes':changed_reports,'manifest_missing_or_changed':missing,'missing_source_units':missing_units,'report_figure_errors':figure_errors,'remote_URL_availability':'not checked offline','scope':'text, JSON/source syntax, DOCX XML/links, PDF text/links/metadata; raster privacy not OCR-classified'}
 result['pass']=not any([broken,absolute,secrets,private_files,syntax,large,changed_reports,missing,missing_units,figure_errors])
 return result
def child(output,word):
 # Imports may use this interpreter's libraries; all project data must remain inside this checkout.
 allowed=[ROOT.resolve(),Path(sys.prefix).resolve(),Path(sys.base_prefix).resolve()]
 events={'outside_project_reads_blocked':[],'network_attempts_blocked':0}
 orig_builtin,orig_io=builtins.open,io.open;orig_connect=socket.socket.connect
 def guard_open(original):
  def call(file,*args,**kwargs):
   if isinstance(file,(str,os.PathLike)):
    path=Path(file).resolve()
    if not any(path.is_relative_to(p) for p in allowed):
     events['outside_project_reads_blocked'].append(path.name);raise PermissionError('Outside-project read/write blocked: '+path.name)
   return original(file,*args,**kwargs)
  return call
 def no_network(*args,**kwargs):events['network_attempts_blocked']+=1;raise RuntimeError('Offline validation forbids network')
 result={}
 builtins.open,io.open=guard_open(orig_builtin),guard_open(orig_io);socket.socket.connect=no_network
 try:
  sys.path[:0]=[str(ROOT/'authoring'),str(ROOT/'authoring/writer')]
  import pipeline as pipeline
  import render_fresh as renderer
  cost=pipeline.prepare(ROOT/'inputs/benzocaine.json',ROOT/'validation/offline-run')
  pipeline.verify_prepared(ROOT/'validation/offline-run')
  stream=io.StringIO();suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'));tests=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
  # Test TemporaryDirectory uses system temp; our tests are confined to the checkout instead.
  result.update(unit_tests=tests.testsRun,unit_failures=len(tests.failures),unit_errors=len(tests.errors),unit_log=stream.getvalue())
  fixtures=sorted((ROOT/'authoring/offline-tests').glob('synthetic-layout*.NOT-A-REPORT'))
  fixture=fixtures[-1];source=fixture/'synthetic.NOT-A-REPORT.md';docx=fixture/'synthetic.NOT-A-REPORT.docx'
  figures=load(ROOT/'authoring/writer/data/figure-manifest.json')
  result['docx']=renderer.check_docx(source,docx,ROOT/'authoring/writer',figures)
  if word:
   proc=subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(ROOT/'authoring/word_export.ps1'),'-DocxPath',str(docx),'-PdfPath',str(fixture/'synthetic.NOT-A-REPORT.pdf'),'-RecordFolder',str(fixture/'word-record')],capture_output=True,text=True)
   result['word_exit_code']=proc.returncode
   if proc.returncode:result['word_error']=proc.stderr
   else:result['pdf']=renderer.check_pdf(source,fixture/'synthetic.NOT-A-REPORT.pdf',figures)
   from docx import Document
   over=ROOT/'validation/over20';over.mkdir();d=Document()
   for i in range(21):
    d.add_paragraph('SYNTHETIC PAGE LIMIT TEST '+str(i+1))
    if i<20:d.add_page_break()
   d.save(over/'synthetic.docx')
   rejected=subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(ROOT/'authoring/word_export.ps1'),'-DocxPath',str(over/'synthetic.docx'),'-PdfPath',str(over/'must-not-exist.pdf'),'-RecordFolder',str(over/'word-record')],capture_output=True,text=True)
   result['over20_rejected']=rejected.returncode!=0 and not (over/'must-not-exist.pdf').exists() and 'PAGE_LIMIT' in rejected.stderr
  else:result['pdf']={'pass':False,'status':'not tested without Word'}
  result['prepared_requests']=6;result['cost_plan_USD_VAT']=cost['all_six_upper_USD_VAT'];result['new_Solar_calls']=0;result['new_model_inferences']=0
  result['pass']=tests.wasSuccessful() and result['docx']['pass'] and (result['pdf']['pass'] and result.get('over20_rejected') if word else True) and not events['outside_project_reads_blocked'] and not events['network_attempts_blocked']
 except Exception as e:
  result.update(pass_=False,error_type=type(e).__name__,error=str(e));result['pass']=False
 finally:builtins.open,io.open=orig_builtin,orig_io;socket.socket.connect=orig_connect
 result.update(events)
 # Do not publish temporary checkout/user absolute paths in audit logs.
 text=json.dumps(result,ensure_ascii=False,indent=2).replace(str(ROOT),'${CHECKOUT}').replace(str(ROOT).replace('\\','/'),'${CHECKOUT}')
 text=re.sub(r'(?i)\b[A-Z]:(?:\\+|/)[^\s\"<>]+','${RUNTIME_PATH}',text)
 save(output,json.loads(text));return result['pass']
def main():
 p=argparse.ArgumentParser();p.add_argument('--child-output',type=Path);p.add_argument('--no-word',action='store_true');a=p.parse_args()
 if a.child_output:
  # All test temporary files live inside the relocated checkout, including unittest fixtures.
  temp=ROOT/'validation/test-temp';temp.mkdir(parents=True,exist_ok=True);tempfile.tempdir=str(temp)
  sys.exit(0 if child(a.child_output,not a.no_word) else 2)
 static=static_audit();save(ROOT/'validation/static-audit.json',static)
 if not static['pass']:print(json.dumps(static,ensure_ascii=False,indent=2));sys.exit(2)
 with tempfile.TemporaryDirectory(prefix='AIOS-clean-') as td:
  relocated=Path(td)/'submission'
  shutil.copytree(ROOT,relocated,ignore=shutil.ignore_patterns('.git','.venv*','__pycache__','runs','offline-tests','relocation-run','test-temp','offline-run'))
  target=relocated/'validation/relocation-result.json'
  proc=subprocess.run([sys.executable,'-B','-X','utf8',str(relocated/'scripts/validate_submission.py'),'--child-output',str(target),*(['--no-word'] if a.no_word else [])],cwd=relocated,capture_output=True,text=True)
  if target.exists():result=load(target)
  else:result={'pass':False,'error':'child failed before result','exit_code':proc.returncode}
 save(ROOT/'validation/relocation-result.json',result)
 print(json.dumps({'static_pass':static['pass'],'relocation_pass':result.get('pass'),'unit_tests':result.get('unit_tests'),'PDF':result.get('pdf')},ensure_ascii=False))
 sys.exit(0 if static['pass'] and result.get('pass') else 2)
if __name__=='__main__':main()
