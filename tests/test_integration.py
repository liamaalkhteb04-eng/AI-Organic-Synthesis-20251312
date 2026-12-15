"""Offline only: real historical evidence rejection + explicitly synthetic layout tests."""
import sys,json,tempfile,unittest,copy,hashlib,shutil,socket
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parents[1]/'authoring';sys.path[:0]=[str(HERE),str(HERE/'writer')]
import pipeline as p
import report_pipeline as w
from render_fresh import render,check_docx,check_pdf
C=w.load(HERE/'writer/config.json');U,R,F,T=w.context_data(C)
def fixture(s):
 chunks=[]
 for tag in s['fragments']:
  body=[];ids=s.get('fragment_item_ownership',{}).get(tag,[i['id'] for i in s['items']])
  for item in s['items']:
   if item['id'] in ids:
    body+=['[[item:'+item['id']+']]','합성 보고서가 아닌 구조 및 조판 시험용 합성 문장입니다. 실제 과학적 주장을 포함하지 않습니다. '+s['id']+' '+item['id']+' '+tag+' '+' '.join('[cite: '+c+']' for c in item['required_cites']),'[[/item]]']
  if tag==s['fragments'][0]:
   body+=['[table: '+t+']' for t in s['tables']]
   body+=['[figure: '+f+']\n\n캡션: 조판 시험용 가상 캡션입니다. 과학적 해석이 아닙니다. '+f for f in s['figures']]
  chunks+=['[[BEGIN:'+tag+']]','\n\n'.join(body),'[[END:'+tag+']]']
 return '\n\n'.join(chunks)
def synthetic_assembly():
 results={s['id']:w.validate(s,fixture(s),C,U,R,F,T) for s in C['sections']}
 return w.assemble(results,C,U,R,F,T)
class Integration(unittest.TestCase):
 def test_bonus_sources_and_13_assets(self):
  self.assertEqual(len(F),13);self.assertEqual(len(T['T_PHASE']['rows']),6)
  for f in F:self.assertEqual(w.digest(HERE/'writer'/f['asset_path']),f['sha256'])
  self.assertEqual(U['bonus_harness']['data']['counts']['counts']['Pi']['충족'],11)
 def test_model_source_exact_hashes_and_step_links(self):self.assertTrue(p.model_source_check()['matched_to_writer_units'])
 def test_other_target_rejected_before_preparation(self):
  with tempfile.TemporaryDirectory() as td:
   target=p.load(HERE.parent/'inputs/benzocaine.json');target['smiles']='CCO';f=Path(td)/'input.json';p.save(f,target)
   with self.assertRaisesRegex(p.StageError,'IDENTITY'):p.prepare(f,Path(td)/'never-created')
   self.assertFalse((Path(td)/'never-created').exists())
 def test_offline_prepare_no_network_and_prompt_scope(self):
  with tempfile.TemporaryDirectory() as td,patch.object(socket.socket,'connect',side_effect=AssertionError('network forbidden')):
   run=Path(td)/'run';p.prepare(HERE.parent/'inputs/benzocaine.json',run);p.verify_prepared(run)
   for request in (run/'requests').glob('*.json'):
    text=request.read_text(encoding='utf-8');self.assertNotIn('accepted_sentence',text);self.assertNotIn('baseline20.md',text);self.assertNotIn('harness-opencode-trial-02.log',text)
   # Tampered deterministic data must not pass to a reviewer or renderer.
   (run/'tables/T_PHASE.csv').write_text('changed',encoding='utf-8')
   with self.assertRaisesRegex(p.StageError,'TABLE_CSV_CHANGED'):p.verify_prepared(run)
 def test_real_historical_responses_cannot_become_new_sections(self):
  old=HERE/'writer/data/review-only/bonus/sources'
  checks={}
  for h in ['opencode','pi']:
   response=w.load(old/f'H_{h}_response.raw.json/response.raw.json')
   checks[h]=w.validate(C['sections'][0],response['choices'][0]['message']['content'],C,U,R,F,T)
   self.assertFalse(checks[h]['structural_pass'])
  p.save(HERE/'offline-tests/historical-response-rejection.json',checks)
 def test_contracts_require_added_items_figures_and_citations(self):
  for s in C['sections']:self.assertTrue(w.validate(s,fixture(s),C,U,R,F,T)['structural_pass'],s['id'])
  s=C['sections'][3]
  self.assertFalse(w.validate(s,fixture(s).replace('[[item:A_PHASE]]','[[item:OLD]]'),C,U,R,F,T)['structural_pass'])
  self.assertFalse(w.validate(s,fixture(s).replace('[cite: B_E]','[cite: UNKNOWN]'),C,U,R,F,T)['structural_pass'])
 def test_unreviewed_or_unbound_review_blocked(self):
  with tempfile.TemporaryDirectory() as td:
   run=Path(td);review=run/'review.json';p.save(review,{'approved':False})
   with self.assertRaisesRegex(p.StageError,'REVIEW_PENDING'):p.verify_review(run,review)
   p.save(review,{'approved':True,'independent_of_author':True,'reviewer':'synthetic-test','binding':{}})
   # Even a pass flag cannot replace actual run binding.
   with self.assertRaises((FileNotFoundError,p.StageError)):p.verify_review(run,review)
 def test_review_source_changes_and_missing_approval_do_not_export(self):
  with tempfile.TemporaryDirectory() as td:
   run=Path(td)/'run';p.prepare(HERE.parent/'inputs/benzocaine.json',run)
   review=Path(td)/'pending.json';p.save(review,{'approved':False})
   with self.assertRaisesRegex(p.StageError,'REVIEW_PENDING'):p.export(run,review)
   self.assertFalse((run/'document').exists())
   source=run/'provenance/bonus/epi/properties.csv';source.write_text('tampered',encoding='utf-8')
   with self.assertRaisesRegex(p.StageError,'REVIEW_SOURCE_CHANGED'):p.verify_prepared(run)
 def test_changed_candidate_invalidates_review_binding(self):
  with tempfile.TemporaryDirectory() as td:
   run=Path(td)/'run';p.prepare(HERE.parent/'inputs/benzocaine.json',run)
   p.save(run/'candidate.NOT-VERIFIED.md','SYNTHETIC BINDING TEST ONLY')
   bound=p.snapshot(run);p.save(run/'candidate.NOT-VERIFIED.md','CHANGED SYNTHETIC BINDING TEST ONLY')
   review=run/'test-only.NOT-REAL-REVIEW.json';p.save(review,{'approved':True,'independent_of_author':True,'reviewer':'test-only','binding':bound})
   with self.assertRaisesRegex(p.StageError,'REVIEW_BINDING'):p.verify_review(run,review)
 def test_all_13_render_from_synthetic_contract_not_report(self):
  md,record=synthetic_assembly();self.assertEqual(len(record['figures']),13)
  out=HERE/'offline-tests/synthetic-layout.NOT-A-REPORT';n=1
  while out.exists():out=HERE/f'offline-tests/synthetic-layout-{n:02d}.NOT-A-REPORT';n+=1
  out.mkdir(parents=True)
  source=out/'synthetic.NOT-A-REPORT.md';source.write_text(md,encoding='utf-8')
  docx=out/'synthetic.NOT-A-REPORT.docx'
  if docx.exists():raise FileExistsError('Choose a fresh test output folder')
  render(source,docx,HERE/'writer',F);result=check_docx(source,docx,HERE/'writer',F);p.save(out/'docx-validation.json',result)
  self.assertTrue(result['pass'],result)
 def test_raw_numeric_tables_remain_lossless(self):
  self.assertEqual(len(T['T_PARROT']['rows']),60)
  self.assertIn('77.58890327412914',T['T_YIELDS']['CSV'])
  self.assertEqual(len(T['T_MOPAC']['rows']),25)
  self.assertEqual(len(T['T_HARNESS_SCORE']['rows']),16)
 def test_relative_provenance_link_keeps_fragment(self):
  import zipfile
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);source=root/'fixture.md';source.write_text('[source](provenance/source-index.md#ref-D1)',encoding='utf-8')
   render(source,root/'fixture.docx',root,[])
   with zipfile.ZipFile(root/'fixture.docx') as z:
    xml=z.read('word/_rels/document.xml.rels').decode()
   self.assertIn('source-index.md#ref-D1',xml);self.assertNotIn('source-index.md%23ref',xml)
if __name__=='__main__':unittest.main()
