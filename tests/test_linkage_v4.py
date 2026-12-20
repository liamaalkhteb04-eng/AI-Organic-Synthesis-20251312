"""Meaningful offline regressions from real failed replies, with no calls/inference."""
from pathlib import Path
import copy,hashlib,json,re,shutil,sys,tempfile,unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'authoring'),str(ROOT/'authoring/writer'),str(ROOT/'tests')]
import pipeline as p
import report_pipeline as w
import linkage,evidence_modes,mopac_provenance,history_audit
from fact_contract import Contract
from test_final_pipeline import fixture
C=w.load(ROOT/'authoring/writer/config.json');U,R,F,T=w.context_data(C)

def source_fixture(dest):
    """Recorded historical outputs + reconstructed test manifest; not a new run."""
    source=ROOT/'authoring/writer/data/model-run'
    for filename in evidence_modes.FILES:
        if filename!='manifest.json':shutil.copyfile(source/filename,dest/filename)
    (dest/'figures').mkdir()
    shutil.copyfile(source/'figures/manifest.json',dest/'figures/manifest.json')
    records=[w.load(dest/name) for name in ['routes.json','conditions-parrot.json','yields-rxn_yields.json']]
    # Reconstruct only the software execution-record schema. Model numbers are
    # existing recorded values; this is not evidence of a new model execution.
    y=records[2];y['predictions'][0]['fixture_origin']='explicit-provided-input'
    w.save(dest/'yields-rxn_yields.json',y)
    report=w.load(dest/'report-evidence.json')
    for row in report['report_steps']:
        if (row['route_id'],row['step_id'])==(y['predictions'][0]['route_id'],y['predictions'][0]['step_id']):row['yield_prediction']=y['predictions'][0]
    report['source_hashes']={name:w.digest(dest/name) for name in report['source_hashes']}
    w.save(dest/'report-evidence.json',report)
    scripts=['predict_routes.py','predict_conditions.py','predict_yields.py']
    manifest={'scope':'SYNTHETIC_EXECUTION_SCHEMA_WITH_STORED_OUTPUT_FIXTURE_NOT_NEW_INFERENCE','statuses':{'routes':'success','conditions-parrot':'success','yields-rxn_yields':'success'},'commands':[{'command':['python','scripts/'+name],'exit_code':0} for name in scripts],'files':{f.relative_to(dest).as_posix():w.digest(f) for f in dest.rglob('*') if f.is_file()}}
    w.save(dest/'manifest.json',manifest)

def rehash_fixture(dest):
    report=w.load(dest/'report-evidence.json')
    report['source_hashes']={name:w.digest(dest/name) for name in report['source_hashes']}
    w.save(dest/'report-evidence.json',report)
    manifest=w.load(dest/'manifest.json')
    manifest['files']={name:w.digest(dest/name) for name in manifest['files']}
    w.save(dest/'manifest.json',manifest)

class LinkageTests(unittest.TestCase):
    def setUp(self):w.activate_overlay(None)
    def tearDown(self):w.activate_overlay(None)
    def test_display_and_raw_counts_are_distinct_and_exact(self):
        for name,t in T.items():
            self.assertEqual(t['raw_row_count'],len(t['rows']),name)
            self.assertEqual(t['body_row_count'],len(t['markdown'].splitlines())-2,name)
        self.assertEqual((T['T_MOPAC']['raw_row_count'],T['T_MOPAC']['body_row_count']),(25,5))
        self.assertEqual((T['T_EPI']['raw_row_count'],T['T_EPI']['body_row_count']),(28,7))
    def test_harness_context_and_response_in_display(self):
        text=T['T_HARNESS']['markdown']
        self.assertIn('750',text);self.assertIn('15478',text);self.assertIn('4704',text)
        self.assertIn('request_assistant_context_bytes',T['T_HARNESS']['CSV'])
        self.assertEqual(T['T_HARNESS_SCORE']['body_row_count'],16)
        self.assertEqual(U['bonus_harness']['data']['counts']['counts']['OpenCode'],{'충족':9,'부분':3,'누락':3,'미충족':1})
    def test_two_comparison_tables_code_facts_and_solar_cells(self):
        results={s['id']:w.validate(s,fixture(s),C,U,R,F,T) for s in C['sections']}
        self.assertTrue(all(r['structural_pass'] for r in results.values()),[(k,r['errors']) for k,r in results.items()])
        text,record=w.assemble(results,C,U,R,F,T)
        self.assertEqual(record['dynamic_Solar_cells'],12)
        for name in ['T_COMPARISON_FACTS','T_DECISION']:self.assertEqual(record['tables'][name],1)
        self.assertLess(text.index('### 세 경로의 검증된 사실 비교'),text.index('### 종합 결론과 실험 확인 사항'))
        self.assertIn('82.95',T['T_COMPARISON_FACTS']['markdown']);self.assertIn('77.70',T['T_COMPARISON_FACTS']['markdown'])
        self.assertIn('77.59 / 79.80',T['T_COMPARISON_FACTS']['markdown'])
        self.assertEqual(len(record['figures']),13)
    def test_missing_solar_cell_blocks_assembly(self):
        section=C['sections'][5];data=json.loads(fixture(section));data['items'].pop('DEC_02_LIMIT')
        result=w.validate(section,json.dumps(data,ensure_ascii=False),C,U,R,F,T)
        self.assertFalse(result['structural_pass'])
    def test_real_failed_replies_classified_as_science_not_only_format(self):
        cases=w.load(ROOT/'tests/fixtures/actual-failures.json');self.assertEqual(len(cases),12)
        by={(x['run'],x['section']):x for x in cases}
        expected={('retest','S01'):'ATOM_ELEMENT_ID_MISMATCH',('retest','S02'):'TRUNCATION_FLAG_CONTRADICTION',('retest','S03'):'ROUTE02_REACTION_CLASS_MISMATCH',('retest','S04'):'GLOBAL_HEALTH_OVERINTERPRETATION',('retest','S05'):'HARNESS_RESPONSE_EXISTENCE_CONTRADICTION',('retest','S06'):'INTERNAL_AUTHORING_INSTRUCTION',('first','S02'):'SETTING_REFERENCE_FIELD_MISMATCH',('first','S05'):'HARNESS_REQUEST_AS_RESPONSE_SIZE'}
        contract=Contract(C,U,R,F,T)
        for key,code in expected.items():
            case=by[key];section=next(s for s in C['sections'] if s['id']==case['section'])
            found=linkage.semantic_issues(section,case['items'],case['captions'],contract)
            self.assertIn(code,{x['code'] for x in found},(key,found))
            result=w.validate(section,json.dumps({'items':case['items'],'captions':case['captions']},ensure_ascii=False),C,U,R,F,T)
            self.assertFalse(result['structural_pass']);self.assertTrue(result['scientific_errors'])
    def test_correct_literal_numbers_are_not_called_scientific_error(self):
        section=C['sections'][1];data=json.loads(fixture(section));data['items']['Y_EVAL']['text']+=' R² 0.117, eval_loss 0.882.'
        result=w.validate(section,json.dumps(data,ensure_ascii=False),C,U,R,F,T)
        self.assertFalse(result['structural_pass']);self.assertEqual(result['scientific_errors'],[])
        self.assertTrue(any('LITERAL_NUMBER' in x for x in result['errors']))
    def test_typed_citations_no_implicit_claim_approval(self):
        section=C['sections'][0];data=json.loads(fixture(section))
        data['items']['MAPPING']['sources']=['D1']
        result=w.validate(section,json.dumps(data,ensure_ascii=False),C,U,R,F,T)
        self.assertFalse(result['structural_pass']);self.assertTrue(any('MAPPING:D13' in x for x in result['errors']))
        data=json.loads(fixture(section));data['items']['MAPPING']['text']+=' [fact: D13]'
        self.assertFalse(w.validate(section,json.dumps(data,ensure_ascii=False),C,U,R,F,T)['structural_pass'])
    def test_duplicate_json_cannot_be_removed_by_normalization(self):
        text='{"items":{},"items":{},"captions":{}}'
        result=w.validate(C['sections'][0],text,C,U,R,F,T)
        self.assertFalse(result['structural_pass']);self.assertTrue(any('DUPLICATE_JSON_KEY' in x for x in result['errors']))
    def test_mopac_original_and_public_paths_checked(self):
        result=mopac_provenance.audit(ROOT);self.assertTrue(result['pass'],result)
        for row in U['mopac_all_conformers']['data']:
            self.assertTrue((ROOT/row['raw_file']).is_file());self.assertIn('historical_raw_file',row)
    def test_authoring_history_actual_system_and_route02_reuse(self):
        result=history_audit.audit(ROOT);self.assertTrue(result['pass'],result)
    def test_model_run_missing_outputs_no_fallback(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaisesRegex(ValueError,'MODEL_RUN_INCOMPLETE'):
                p.prepare(ROOT/'inputs/benzocaine.json',Path(td)/'out','model-run',Path(td)/'absent')
            self.assertFalse((Path(td)/'out').exists())
    def test_explicit_model_run_uses_own_yields_and_freezes_inputs(self):
        with tempfile.TemporaryDirectory() as td:
            td=Path(td);source=td/'recorded-input';source.mkdir();source_fixture(source)
            # Offline fixture reuses recorded outputs; no actual inference claimed.
            p.prepare(ROOT/'inputs/benzocaine.json',td/'out','model-run',source)
            p.verify_prepared(td/'out')
            self.assertEqual(w._ACTIVE_OVERLAY['mode'],'model-run')
            self.assertEqual(w._ACTIVE_OVERLAY['units']['routes_and_steps']['data']['steps'][0]['yield_record']['yield_percent'],U['routes_and_steps']['data']['steps'][0]['yield_record']['yield_percent'])
            self.assertEqual(w._ACTIVE_OVERLAY['units']['routes_and_steps']['data']['steps'][0]['yield_record']['fixture_origin'],'explicit-provided-input')
            q=w.load(td/'out/requests/S02.json');self.assertEqual(json.loads(q['messages'][1]['content'])['source_mode'],'model-run')
            overlay=w.load(td/'out/frozen-evidence/overlay.json');overlay['units']['routes_and_steps']['data']['steps'][0]['yield_record']['yield_percent']=99
            w.save(td/'out/frozen-evidence/overlay.json',overlay)
            with self.assertRaisesRegex(p.StageError,'MODEL_RUN_OVERLAY_CHANGED'):p.verify_prepared(td/'out')
    def test_changed_checkpoint_and_reused_run_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            source=Path(td);source_fixture(source)
            obj=w.load(source/'manifest.json');obj['commands'].append({'action':'reuse_actual_successful_evidence'})
            w.save(source/'manifest.json',obj)
            with self.assertRaisesRegex(ValueError,'REUSED_OUTPUTS'):evidence_modes.read_run(source,U,w.load(ROOT/'configs/model-assets.lock.json'))
    def test_unreviewed_checkpoint_rejected_even_with_consistent_file_hashes(self):
        with tempfile.TemporaryDirectory() as td:
            source=Path(td);source_fixture(source)
            obj=w.load(source/'conditions-parrot.json');obj['checkpoint_sha256']='0'*64;w.save(source/'conditions-parrot.json',obj);rehash_fixture(source)
            with self.assertRaisesRegex(ValueError,'UNREVIEWED_CHECKPOINT'):evidence_modes.read_run(source,U,w.load(ROOT/'configs/model-assets.lock.json'))
    def test_missing_selected_prediction_does_not_use_saved_value(self):
        with tempfile.TemporaryDirectory() as td:
            source=Path(td);source_fixture(source)
            obj=w.load(source/'yields-rxn_yields.json');obj['predictions'].pop(0);w.save(source/'yields-rxn_yields.json',obj);rehash_fixture(source)
            with self.assertRaisesRegex(ValueError,'SELECTED_STEP_OUTPUT_MISSING'):evidence_modes.read_run(source,U,w.load(ROOT/'configs/model-assets.lock.json'))
    def test_invalid_mopac_path_and_byte_change_are_detected(self):
        with tempfile.TemporaryDirectory() as td:
            target=Path(td)
            shutil.copytree(ROOT/'analyses/mopac',target/'analyses/mopac')
            (target/'authoring/writer/data').mkdir(parents=True)
            shutil.copyfile(ROOT/'authoring/writer/data/evidence-units.json',target/'authoring/writer/data/evidence-units.json')
            unit=w.load(target/'authoring/writer/data/evidence-units.json')['mopac_all_conformers']['data'][0]
            (target/unit['raw_file']).write_bytes(b'SYNTHETIC_TAMPER_NOT_A_MOPAC_RESULT')
            result=mopac_provenance.audit(target)
            self.assertFalse(result['pass']);self.assertTrue(any('PUBLIC_HASH' in x for x in result['errors']))
    def test_metadata_does_not_cite_official_model_as_actual_execution(self):
        section=C['sections'][5];contract=Contract(C,U,R,F,T)
        issues=linkage.semantic_issues(section,{'CONCLUSION':'DRFP를 사용해 수율을 예측했다.'},{},contract)
        self.assertIn('MODEL_EXECUTION_STATE_CONTRADICTION',{x['code'] for x in issues})
    def test_other_actual_source_scope_errors_blocked(self):
        cases=w.load(ROOT/'tests/fixtures/actual-failures.json');by={(x['run'],x['section']):x for x in cases}
        contract=Contract(C,U,R,F,T)
        for sid,expected in [('S02','PERCENTILE_PERCENT_CONFUSION'),('S04','LITERATURE_PRESSURE_SCOPE_MISMATCH')]:
            x=by['retest',sid];section=next(s for s in C['sections'] if s['id']==sid)
            issues=linkage.semantic_issues(section,x['items'],x['captions'],contract)
            self.assertIn(expected,{i['code'] for i in issues})
    def test_verified_formula_and_metric_label_are_only_formatting(self):
        contract=Contract(C,U,R,F,T)
        text,events=linkage.normalize_surface(C['sections'][0],'BF3',contract)
        self.assertIn('[fact:',text);self.assertTrue(events)
        wrong,_=linkage.normalize_surface(C['sections'][0],'BF9',contract)
        self.assertEqual(wrong,'BF9');self.assertTrue(contract.audit_literals(C['sections'][0],wrong)[0])
        lowercase,_=linkage.normalize_surface(C['sections'][0],'bf3',contract)
        self.assertEqual(lowercase,'bf3')
        metric,events=linkage.normalize_surface(C['sections'][1],'R2',contract)
        self.assertEqual(metric,'R²');self.assertTrue(events)
    def test_korean_prompt_questions_not_encoding_placeholders(self):
        for section in C['sections']:
            for item in section['items']:
                self.assertNotIn('???',item['question'])
                self.assertGreater(len(re.findall(r'[가-힣]',item['question'])),3)

if __name__=='__main__':unittest.main()
