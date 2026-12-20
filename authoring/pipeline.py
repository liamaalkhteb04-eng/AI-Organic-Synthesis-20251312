"""Benzocaine-only orchestration. Default is offline; no chemistry model entrypoints."""
from __future__ import annotations
from pathlib import Path
from collections import Counter
import argparse,hashlib,importlib.util,json,re,shutil,subprocess,sys,os
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'writer'))
import report_pipeline as writer
CHECKS=['source_support','numbers_units','citations','figures','limitations','completeness']
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def save(p,x):writer.save(p,x)
def sha(p):return writer.digest(p)
class StageError(RuntimeError):pass
def require(ok,message):
 if not ok:raise StageError(message)
def code_hash():
 paths=[HERE/'pipeline.py',HERE/'render_fresh.py',HERE/'figure_layout.py',HERE/'word_export.ps1',HERE/'mopac_provenance.py',HERE/'history_audit.py']+sorted((HERE/'design').glob('*.json'))
 return hashlib.sha256(json.dumps({p.name:sha(p) for p in paths},sort_keys=True).encode()).hexdigest()
def identity(path):
 v=load(path);reference=load(HERE.parent/'inputs/benzocaine.json')
 # Only the recorded neutral benzocaine identity is accepted, never choose another target.
 for k in ['target_id','smiles','expected_formula','pubchem_cid','chemical_form']:
  require(v.get(k)==reference[k],'IDENTITY: benzocaine only; mismatched '+k)
 require(v.get('name') in ['Benzocaine','benzocaine','벤조카인'],'IDENTITY: name mismatch')
 return v
def model_source_check():
 if writer._ACTIVE_OVERLAY:
  writer.evidence_modes.verify_frozen(writer._ACTIVE_OVERLAY)
  return {'source':'explicit frozen model-run overlay','source_hashes':writer._ACTIVE_OVERLAY['source_file_hashes'],'selected_step_count':4,'matched_to_writer_units':True,'stored_predictions_used':False,'supplements':writer._ACTIVE_OVERLAY['stored_supplements']}
 run=HERE/'writer/data/model-run';e=load(run/'report-evidence.json')
 require(load(run/'input.json')==e['target'],'MODEL_TARGET: evidence target mismatch')
 for name,expected in e['source_hashes'].items():
  path=(run/name).resolve();require(path.is_relative_to(run.resolve()) and path.is_file() and sha(path)==expected,'MODEL_SOURCE_HASH: '+name)
 units=load(HERE/'writer/data/evidence-units.json')
 selected={(s['route_id'],s['step_id']):s for s in e['report_steps']}
 for s in units['routes_and_steps']['data']['steps']:
  ref=selected[(s['route_id'],s['step_id'])]
  require(s['reaction_smiles']==ref['reaction_smiles'],'MODEL_STEP: reaction mismatch')
  require(s['yield_record']['yield_percent']==ref['yield_prediction']['yield_percent'],'MODEL_STEP: yield mismatch')
 return {'source':'writer/data/model-run','source_hashes':e['source_hashes'],'selected_step_count':len(selected),'matched_to_writer_units':True}
def snapshot(run):
 files=[run/'bundle.json',run/'input.json',run/'table-manifest.json',run/'candidate.NOT-VERIFIED.md']
 files+=sorted((run/'requests').glob('*.json'))+sorted((run/'responses').glob('*.json'))
 files += [run/'source-mode.json']+sorted((run/'frozen-evidence').glob('*.json'))
 files+=sorted((run/'tables').glob('*'))+sorted((run/'data/assets').glob('*'))
 return {'writer_bundle_SHA256':writer.bundle_hash(),'orchestrator_SHA256':code_hash(),
         'files':{p.relative_to(run).as_posix():sha(p) for p in files}}
def verify_prepared(run):
 configure_source(run)
 identity(run/'input.json')
 model_source_check()
 cost=load(run/'cost-and-limits.json')
 require(load(run/'bundle.json')['bundle_SHA256']==writer.bundle_hash(),'BUNDLE_CHANGED: writing inputs/skill/code changed')
 require(load(run/'orchestrator.json')['code_SHA256']==code_hash(),'CODE_CHANGED: prepare a new run')
 for c in cost['per_section']:
  require(sha(run/'requests'/f'{c["section_id"]}.json')==c['request_SHA256'],'REQUEST_CHANGED: '+c['section_id'])
 _,_,figures,tables=writer.context_data(load(HERE/'writer/config.json'))
 for f in figures:require(sha(run/f['asset_path'])==f['sha256'],'FIGURE_CHANGED: '+f['figure_id'])
 for tid,t in tables.items():
  require(sha(run/'tables'/f'{tid}.csv')==t['csv_SHA256'],'TABLE_CSV_CHANGED: '+tid)
  require(sha(run/'tables'/f'{tid}.md')==t['markdown_SHA256'],'TABLE_DISPLAY_CHANGED: '+tid)
 for folder in ['bonus','review-only']:
  for source in (HERE/'writer/data'/folder).rglob('*'):
   if source.is_file():
    target=run/'provenance'/folder/source.relative_to(HERE/'writer/data'/folder)
    require(target.is_file() and sha(target)==sha(source),'REVIEW_SOURCE_CHANGED: '+str(target.relative_to(run)))
 units=writer.context_data(load(HERE/'writer/config.json'))[0]
 for source in (run/'provenance/units').glob('*.json'):
  require(load(source)==units[source.stem],'REVIEW_UNIT_CHANGED: '+source.stem)
 return cost
def configure_source(run):
 writer.activate_overlay(None)
 mode=load(run/'source-mode.json') if (run/'source-mode.json').exists() else {'mode':'stored-evidence'}
 if mode['mode']=='model-run':
  path=run/'frozen-evidence/overlay.json'
  require(path.is_file() and sha(path)==mode['overlay_SHA256'],'MODEL_RUN_OVERLAY_CHANGED')
  writer.activate_overlay(load(path))
 elif mode['mode']!='stored-evidence':raise StageError('UNKNOWN_SOURCE_MODE')
 from mopac_provenance import audit as audit_mopac
 result=audit_mopac(HERE.parent);require(result['pass'],'MOPAC_PUBLIC_PROVENANCE: '+str(result['errors']))

def prepare(inp,run,source_mode='stored-evidence',model_run=None):
 writer.activate_overlay(None)
 target=identity(inp);config=load(HERE/'writer/config.json')
 require(source_mode in ['stored-evidence','model-run'],'UNKNOWN_SOURCE_MODE')
 if source_mode=='model-run':
  require(model_run is not None,'MODEL_RUN_PATH_REQUIRED_NO_FALLBACK')
  source=Path(model_run).resolve();require(not run.resolve().is_relative_to(source) and not source.is_relative_to(run.resolve()),'MODEL_RUN_OUTPUT_MUST_BE_SEPARATE')
  overlay=writer.evidence_modes.read_run(source,load(HERE/'writer/data/evidence-units.json'),load(HERE.parent/'configs/model-assets.lock.json'))
  writer.activate_overlay(overlay)
 else:require(model_run is None,'MODEL_RUN_PATH_WITH_STORED_MODE_REJECTED')
 from mopac_provenance import audit as audit_mopac
 reviewed=audit_mopac(HERE.parent);require(reviewed['pass'],'MOPAC_PUBLIC_PROVENANCE: '+str(reviewed['errors']))
 modelcheck=model_source_check()
 cost=writer.prepare(run,config)
 mode={'mode':source_mode,'inference_performed_by_authoring':False,'silent_prediction_fallback':False}
 if writer._ACTIVE_OVERLAY:
  save(run/'frozen-evidence/overlay.json',writer._ACTIVE_OVERLAY)
  mode['overlay_SHA256']=sha(run/'frozen-evidence/overlay.json')
 save(run/'source-mode.json',mode)
 save(run/'input.json',target);save(run/'orchestrator.json',{'code_SHA256':code_hash(),'mode':'OFFLINE_PREPARATION','calls':0})
 # The fixed evidence has a separate hash contract; do not overwrite mismatching historical runs.
 save(run/'fact-audit.json',{'source_bundle_SHA256':writer.bundle_hash(),'target':target,
      'source_scope':'saved real benzocaine outputs and audited units; no new inference',
      'automatic_checks':['exact target identity','bonus snapshot hashes','13 original figure hashes','immutable source tables'],
      'semantic_status':'NOT_REVIEWED','current_stage_calls':0,'model_source_check':modelcheck})
 # Give reviewers the analytical source snapshots, not old completed manuscript text.
 shutil.copytree(HERE/'writer/data/bonus',run/'provenance/bonus')
 shutil.copytree(HERE/'writer/data/review-only',run/'provenance/review-only')
 save(run/'approval.example.json',{'approved':False,'bundle_SHA256':writer.bundle_hash(),'max_calls':6,
      'free_credit_only':True,'automatic_retries':0,'project_cap_USD':config['project_cap_USD'],
      'work_cap_USD_VAT':cost['all_six_upper_USD_VAT'],'free_credit_expiry_UTC':None,
      'free_credit_conservative_available_USD':None,'official_free_first_rule_confirmed':False})
 save(run/'status.json',{'stage':'PREPARED_OFFLINE','new_Solar_calls':0,'final_documents':False})
 return cost
def numeric_inventory(run):
 """Review aid, not an assertion that numbers are scientifically correct."""
 rows=[]
 for p in sorted((run/'responses').glob('*.json')):
  r=load(p);text=r['choices'][0]['message']['content']
  # JSON keys / short fact aliases are protocol, not numerical scientific claims.
  if text.lstrip().startswith('{'):
   decoded=json.loads(text)
   text='\n'.join(str(value.get('text','') if isinstance(value,dict) else value) for group in ['items','captions'] for value in decoded.get(group,{}).values())
  for i,line in enumerate(text.splitlines(),1):
   # SMILES, IDs, references and table/figure markers are not numerical scientific assertions.
   no_code=re.sub(r'`[^`]+`|\[(?:fact|cite|table|figure):[^\]]+\]|\[\[.*?\]\]','',line)
   nums=re.findall(r'(?<![A-Za-z])[-−+]?\d+(?:\.\d+)?',no_code)
   if nums:rows.append({'section':p.stem,'line':i,'numbers':nums,'prose':line,'verdict':'PENDING_SOURCE_REVIEW'})
 save(run/'validation/numeric-claims.json',rows)
 return rows
def audit(run):
 verify_prepared(run);config=load(HERE/'writer/config.json')
 record=writer.audit_run(run,config)
 # No recorded execution can be replaced by an old response file.
 for s in config['sections']:
  sid=s['id'];p=run/'execution'/f'{sid}.json'
  require(p.is_file(),'PROVENANCE_MISSING: no recorded Solar execution for '+sid)
  e=load(p);require(e.get('http')==200 and e.get('POST_attempts')==1 and e.get('retries')==0,'PROVENANCE_INVALID: '+sid)
 binding=load(run/'execution/response-bindings.json')
 for s in config['sections']:
  sid=s['id'];b=binding[sid]
  require(b['request_SHA256']==sha(run/'requests'/f'{sid}.json') and b['response_SHA256']==sha(run/'responses'/f'{sid}.json'),'REQUEST_RESPONSE_BINDING: '+sid)
 nums=numeric_inventory(run);binding=snapshot(run)
 req=[]
 for s in config['sections']:
  for item in s['items']:req.append({'section':s['id'],'item':item['id'],'verdict':'pending','evidence_locations':[],'checks':{k:'pending' for k in CHECKS if k!='figures'}})
 template={'approved':False,'independent_of_author':False,'reviewer':None,'binding':binding,'item_reviews':req,
           'figure_reviews':{f['figure_id']:{'verdict':'pending','caption_source_support':'pending','evidence_locations':[]} for f in load(HERE/'writer/data/figure-manifest.json')},
           'numeric_reviews':[{'section':n['section'],'line':n['line'],'verdict':'pending','evidence_locations':[]} for n in nums],
           'cross_section_consistency':'pending','Korean_style_and_conditional_conclusion':'pending',
           'note':'Actual independent review required. This template is not approval; markers/number presence are not scientific validation.'}
 save(run/'independent-review.example.json',template)
 save(run/'status.json',{'stage':'PENDING_INDEPENDENT_REVIEW','structural_checks':'pass','meaning_checks':'pending','final_documents':False})
 return record
def verify_review(run,path):
 check=load(path)
 require(check.get('approved') is True and check.get('independent_of_author') is True and bool(check.get('reviewer')),'REVIEW_PENDING: independent reviewer and approval missing')
 require(check.get('binding')==snapshot(run),'REVIEW_BINDING: inputs/requests/responses/candidate/tables/figures/code differ')
 expected={(s['id'],it['id']) for s in load(HERE/'writer/config.json')['sections'] for it in s['items']}
 items=check.get('item_reviews',[])
 require(len(items)==len(expected) and {(x.get('section'),x.get('item')) for x in items}==expected,'REVIEW_ITEMS: required item coverage mismatch')
 for x in items:
  require(x.get('verdict')=='pass' and x.get('evidence_locations') and all(x.get('checks',{}).get(k)=='pass' for k in CHECKS if k!='figures'),'REVIEW_ITEM_FAILED: '+x['item'])
 figs=check.get('figure_reviews',{})
 require(set(figs)=={f['figure_id'] for f in load(HERE/'writer/data/figure-manifest.json')},'REVIEW_FIGURES: exactly13 required')
 require(all(x.get('verdict')=='pass' and x.get('caption_source_support')=='pass' and x.get('evidence_locations') for x in figs.values()),'REVIEW_CAPTIONS: source support unresolved')
 nums=load(run/'validation/numeric-claims.json');nr=check.get('numeric_reviews',[])
 require(len(nr)==len(nums) and {(x['section'],x['line']) for x in nr}=={(x['section'],x['line']) for x in nums},'REVIEW_NUMBERS: numerical prose coverage mismatch')
 require(all(x.get('verdict')=='pass' and x.get('evidence_locations') for x in nr),'REVIEW_NUMBERS: unresolved claim')
 require(check.get('cross_section_consistency')=='pass' and check.get('Korean_style_and_conditional_conclusion')=='pass','REVIEW_CONSISTENCY: pending')
 return check
def export(run,review,pdf=True):
 verify_prepared(run);verify_review(run,review)
 require(not (run/'document').exists(),'OUTPUT_EXISTS: preserve generated document; choose another run')
 from render_fresh import render,check_docx,check_pdf
 doc=run/'document';doc.mkdir()
 source=run/'candidate.NOT-VERIFIED.md';shutil.copyfile(source,doc/'solar-manuscript.md')
 figures=load(HERE/'writer/data/figure-manifest.json')
 render(source,doc/'report.docx',run,figures,page_limit=None,layout_root=HERE)
 record=check_docx(source,doc/'report.docx',run,figures)
 require(record['pass'],'DOCX_CONTENT: '+str(record))
 save(doc/'docx-validation.json',record)
 if pdf:
  proc=subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(HERE/'word_export.ps1'),'-DocxPath',str(doc/'report.docx'),'-PdfPath',str(doc/'report.pdf'),'-RecordFolder',str(doc/'word-record')],capture_output=True,text=True)
  save(doc/'word-output.txt',proc.stdout+'\n'+proc.stderr)
  require(proc.returncode==0,'WORD_EXPORT: see document/word-record and word-output.txt; no final release')
  post=check_docx(source,doc/'report.docx',run,figures)
  save(doc/'docx-after-word-validation.json',post);require(post['pass'],'WORD_DOCX_CHANGED: source text/image/reference loss')
  record=check_pdf(source,doc/'report.pdf',figures,page_limit=None)
  save(doc/'pdf-validation.json',record);require(record['pass'],'PDF_VALIDATION: '+str(record))
 save(doc/'provenance.json',{'binding':snapshot(run),'review_SHA256':sha(review),'science_prose_rewritten':False,'figures':13,'actual_PDF_pages':record.get('pages') if pdf else None,'final_layout_status':'PENDING_VISUAL_REVIEW','DOCX_SHA256':sha(doc/'report.docx'),'PDF_SHA256':sha(doc/'report.pdf') if pdf else None})
 save(run/'status.json',{'stage':'DOCUMENTS_GENERATED_PENDING_VISUAL_REVIEW','semantic_review':'pass','automated_document_checks':'pass','final_release':False,'note':'Review every page, captions, tables and source links; no automatic assertion of readability.'})
 return record
def live(run,approval):
 cost=verify_prepared(run)
 require(cost['fits_project_cap'],'BUDGET: prior project cap insufficient; do not reset ledger')
 config=load(HERE/'writer/config.json');writer.execute(run,config,approval)
 save(run/'execution/response-bindings.json',{s['id']:{'request_SHA256':sha(run/'requests'/f'{s["id"]}.json'),'response_SHA256':sha(run/'responses'/f'{s["id"]}.json')} for s in config['sections']})
 audit(run)
def main():
 p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
 for name in ['prepare','run']:
  a=sub.add_parser(name);a.add_argument('--input',type=Path,required=True);a.add_argument('--out',type=Path,required=True)
  a.add_argument('--source-mode',choices=['stored-evidence','model-run'],default='stored-evidence')
  a.add_argument('--model-run',type=Path)
  if name=='run':a.add_argument('--execute',action='store_true');a.add_argument('--approval',type=Path);a.add_argument('--reviewer',type=Path)
 a=sub.add_parser('finish');a.add_argument('--out',type=Path,required=True);a.add_argument('--review',type=Path,required=True)
 a=sub.add_parser('audit');a.add_argument('--out',type=Path,required=True)
 args=p.parse_args();run=args.out.resolve()
 try:
  if args.command in ['prepare','run']:
   if args.command=='run':require(args.execute and args.approval,'NETWORK_DISABLED: run requires explicit --execute and exact-bundle approval; use prepare offline')
   require(not run.exists(),'OUTPUT_EXISTS: choose a fresh output folder')
   require(not run.is_relative_to(HERE/'writer'),'OUTPUT_LOCATION: do not write inside fixed writer inputs')
   cost=prepare(args.input,run,args.source_mode,args.model_run)
   if args.command=='prepare':print(json.dumps(cost,ensure_ascii=False));return
   live(run,args.approval)
   if args.reviewer:
    review=run/'independent-review.json'
    # Explicit local reviewer interface; no shell interpolation or auto-approval fallback.
    proc=subprocess.run([sys.executable,str(args.reviewer.resolve()),'--run',str(run),'--output',str(review)])
    require(proc.returncode==0 and review.is_file(),'REVIEWER_FAILED: no final export')
    export(run,review)
   else:raise StageError('REVIEW_PENDING: fill independent-review.example.json after real independent inspection; resume with finish')
  elif args.command=='audit':audit(run)
  else:audit(run);export(run,args.review)
 except Exception as e:
  # Never write to an unrelated existing output directory on early argument failure.
  if run.exists() and (run/'orchestrator.json').is_file():save(run/'failure.json',{'stage':load(run/'status.json').get('stage') if (run/'status.json').exists() else 'UNKNOWN','type':type(e).__name__,'reason':str(e),'final_release':False})
  print(json.dumps({'status':'blocked','reason':str(e)},ensure_ascii=False),file=sys.stderr);sys.exit(2)
if __name__=='__main__':main()
