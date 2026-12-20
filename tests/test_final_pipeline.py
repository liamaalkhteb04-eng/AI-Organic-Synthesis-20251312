"""Offline regressions. Test prose is a format fixture, never report science."""
from pathlib import Path
import json,sys,unittest,tempfile,socket,copy,hashlib,re
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'authoring'),str(ROOT/'authoring/writer')]
import pipeline as p
import report_pipeline as w
from fact_contract import Contract
from render_fresh import render,check_docx
C=w.load(ROOT/'authoring/writer/config.json');U,R,F,T=w.context_data(C)
FC=Contract(C,U,R,F,T)
def fixture(s):
    prose='형식 회귀 검사에만 사용하는 설명이며 과학적 결과를 주장하지 않는 합성 시험 문자열이다. '
    return json.dumps({'items':{i['id']:{'text':prose+re.sub(r'\d','X',i['id'])+' [fact: target_name]','sources':i['required_cites']} for i in s['items']},'captions':{f:{'text':prose+' [fact: target_name]','sources':[]} for f in s['figures']}},ensure_ascii=False)

def check(s,t):return w.validate(s,t,C,U,R,F,T)
class FinalPipelineTests(unittest.TestCase):
    def test_actual_model_sources_and_four_yields(self):
        self.assertTrue(p.model_source_check()['matched_to_writer_units'])
        self.assertEqual([f"{s['yield_record']['yield_percent']:.2f}" for s in U['routes_and_steps']['data']['steps']],['82.95','77.70','77.59','79.80'])
    def test_fact_protocol_and_auto_table_placement_all_sections(self):
        results={s['id']:check(s,fixture(s)) for s in C['sections']}
        for k,v in results.items():self.assertTrue(v['structural_pass'],(k,v['errors']))
        text,rec=w.assemble(results,C,U,R,F,T)
        self.assertEqual(set(rec['tables']),set(T));self.assertEqual(len(rec['figures']),13)
        self.assertFalse(rec['scientific_prose_rewritten']);self.assertFalse(rec['literal_scientific_values_repaired'])
        anchors=re.findall(r'<a id="([^"]+)"',text)
        self.assertEqual(len(anchors),len(set(anchors)))
        self.assertFalse(set(re.findall(r'\]\(#([^\)]+)\)',text))-set(anchors))
    def test_verified_identity_format_normalization_and_wrong_structure_block(self):
        section=C['sections'][0]
        text=fixture(section).replace('[fact: target_name]','벤조카인',1)
        result=check(section,text)
        self.assertTrue(result['structural_pass'],result['errors'])
        self.assertTrue(result['machine_normalization'])
        wrong=fixture(section).replace('[fact: target_name]','COC(=O)c1ccc(N)cc1',1)
        self.assertFalse(check(section,wrong)['structural_pass'])
        self.assertIn('COC(=O)c1ccc(N)cc1',wrong)
    def test_unknown_fact_and_citation_rejected(self):
        s=C['sections'][0]
        self.assertFalse(check(s,fixture(s).replace('[fact: target_name]','[fact: no_such_field]'))['structural_pass'])
        obj=json.loads(fixture(s));obj['items']['ROUTES']['sources']=['NOT_A_SOURCE'];self.assertFalse(check(s,json.dumps(obj,ensure_ascii=False))['structural_pass'])
    def test_s05_registry_only_typed_harness_fields(self):
        s=C['sections'][4]
        text=fixture(s)
        self.assertTrue(check(s,text)['structural_pass'])
        self.assertTrue(any(k.startswith('table.T_HARNESS#') for k in FC.facts))
        self.assertNotIn('bonus_harness#/rubric/0/判定',FC.facts)
    def test_no_approval_no_export(self):
        with tempfile.TemporaryDirectory() as td:
            f=Path(td)/'review.json';p.save(f,{'approved':False})
            with self.assertRaisesRegex(p.StageError,'REVIEW_PENDING'):p.verify_review(Path(td),f)
    def test_benzocaine_only(self):
        with tempfile.TemporaryDirectory() as td:
            inp=p.load(ROOT/'inputs/benzocaine.json');inp['smiles']='CCO';f=Path(td)/'in.json';p.save(f,inp)
            with self.assertRaisesRegex(p.StageError,'IDENTITY'):p.prepare(f,Path(td)/'not-created')
            self.assertFalse((Path(td)/'not-created').exists())
    def test_saved_report_not_new_generation_input_and_requests_immutable(self):
        original_open=Path.open
        def guard(path,*args,**kwargs):
            if path.resolve().is_relative_to(ROOT/'report') or path.resolve().is_relative_to(ROOT/'provenance/authoring') or path.resolve().is_relative_to(ROOT/'tests/fixtures'):
                raise AssertionError('Prior report/accepted sentence read during fresh preparation')
            return original_open(path,*args,**kwargs)
        with tempfile.TemporaryDirectory() as td,patch.object(socket.socket,'connect',side_effect=AssertionError('Network forbidden')),patch.object(Path,'open',guard):
            run=Path(td)/'prepare';cost=p.prepare(ROOT/'inputs/benzocaine.json',run);p.verify_prepared(run)
            self.assertEqual(cost['fits_project_cap'], w.D(str(cost['project_cumulative_USD'])) + w.D(str(cost['all_six_upper_USD_VAT'])) <= w.D(str(C['project_cap_USD'])))
            for req in (run/'requests').glob('*.json'):
                text=req.read_text(encoding='utf-8');self.assertNotIn('previous-accepted-units',text);self.assertNotIn('사용자 선정 사실',text)
            (run/'tables/T_ROUTES.md').write_text('altered',encoding='utf-8')
            with self.assertRaisesRegex(p.StageError,'TABLE_DISPLAY_CHANGED'):p.verify_prepared(run)
    def test_mp_pairing_and_derived_difference(self):
        self.assertEqual(FC.facts['derived#/benzocaine_mp_error_low']['raw'],'22.83')
        self.assertEqual(FC.facts['derived#/benzocaine_mp_error_high']['raw'],'23.83')
        props=U['bonus_epi']['data']['properties']
        self.assertEqual(next(x for x in props if x['순물질']=='benzocaine')['MP추정 °C'],'66.17')
    def test_route02_is_deprotection_graph_and_saved_repair(self):
        step=next(s for s in U['routes_and_steps']['data']['steps'] if s['route_id']=='route-02')
        self.assertEqual(step['reaction_smiles'],'CCOC(=O)c1ccc(NC(C)=O)cc1>>CCOC(=O)c1ccc(N)cc1')
        delta=[x for x in U['mapping']['data']['bond_differences'] if x['route_id']=='route-02']
        self.assertEqual({(x['atom_map_a'],x['atom_map_b']) for x in delta},{('10','13'),('13','14'),('13','15')})
        self.assertNotIn('에틸 에스터 생성 실험',(ROOT/'report/manuscript.Solar-reviewed.md').read_text(encoding='utf-8'))
    def test_missing_caption_blocks_assembly(self):
        s=C['sections'][0];obj=json.loads(fixture(s));obj['captions'].pop(next(iter(obj['captions'])))
        self.assertFalse(check(s,json.dumps(obj,ensure_ascii=False))['structural_pass'])
    def test_original13_images_and_29_reference_preservation(self):
        self.assertEqual(len(F),13)
        for f in F:self.assertEqual(w.digest(ROOT/'authoring/writer'/f['asset_path']),f['sha256'])
        self.assertEqual(len(C['required_reference_ids']),29)
        self.assertEqual(len(U['mopac_all_conformers']['data']),25)
        self.assertEqual(len(U['bonus_epi']['data']['properties']),7)
        self.assertEqual(len(U['visualizer_measurements']['data']),4)
    def test_charge_units_come_from_recorded_field(self):
        values=[v for k,v in FC.facts.items() if k.startswith('mopac_charges#/') and k.endswith('/net_atomic_charge_e')]
        self.assertEqual(len(values),80)
        self.assertTrue(all(v['unit']=='e' for v in values))
    def test_current_harness_and_internal_metadata_display(self):
        self.assertEqual(T['T_HARNESS_SCORE']['body_row_count'],16)
        self.assertNotIn(U['checkpoint_eval']['data']['checkpoint'],T['T_MODEL']['markdown'])
        self.assertNotIn('시스템/사용자 B',T['T_HARNESS']['markdown'])
        self.assertEqual(len(T['T_EXECUTION']['rows']),6)
    def test_complete_synthetic_assembly_renders_losslessly(self):
        results={s['id']:check(s,fixture(s)) for s in C['sections']}
        text,record=w.assemble(results,C,U,R,F,T)
        with tempfile.TemporaryDirectory() as td:
            run=Path(td)/'fixture';p.prepare(ROOT/'inputs/benzocaine.json',run)
            source=run/'SYNTHETIC.NOT-A-REPORT.md';source.write_text(text,encoding='utf-8')
            out=run/'SYNTHETIC.NOT-A-REPORT.docx'
            render(source,out,run,F,page_limit=None,layout_root=ROOT/'authoring')
            self.assertTrue(check_docx(source,out,run,F)['pass'])
if __name__=='__main__':unittest.main()
