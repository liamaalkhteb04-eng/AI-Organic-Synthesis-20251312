"""Explicit recorded-model-run importer. Never executes models or fills missing outputs."""
from pathlib import Path
import copy,hashlib,json,math

FILES=('input.json','routes.json','routes.raw.json','conditions-parrot.json','yields-rxn_yields.json','report-evidence.json','manifest.json')
def digest_bytes(value):return hashlib.sha256(value).hexdigest()
def load(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def canonical(value):return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()

def read_run(source,base_units,asset_lock):
    source=Path(source).resolve()
    missing=[name for name in FILES if not (source/name).is_file()]
    if missing:raise ValueError('MODEL_RUN_INCOMPLETE: '+', '.join(missing))
    raw={name:(source/name).read_bytes() for name in FILES}
    data={name:json.loads(v.decode('utf-8-sig')) for name,v in raw.items()}
    target=data['input.json'];reference=base_units['target']['data']
    if target.get('target_id')!='benzocaine' or target.get('smiles')!=reference['smiles'] or target.get('pubchem_cid')!=reference['pubchem_cid'] or target.get('expected_formula')!=reference['formula'] or target.get('chemical_form')!='neutral free base':raise ValueError('MODEL_RUN_TARGET_MISMATCH')
    manifest=data['manifest.json']
    if manifest.get('statuses')!={'routes':'success','conditions-parrot':'success','yields-rxn_yields':'success'}:raise ValueError('MODEL_RUN_UNSUCCESSFUL_STATUS')
    if (source/'reused-evidence.json').exists() or any(c.get('action','').startswith('reuse') for c in manifest.get('commands',[])):raise ValueError('MODEL_RUN_REUSED_OUTPUTS_NOT_NEW_INFERENCE')
    required_scripts={'predict_routes.py','predict_conditions.py','predict_yields.py'}
    successful={str(arg).replace('\\','/').rsplit('/',1)[-1] for entry in manifest.get('commands',[]) if entry.get('exit_code')==0 for arg in entry.get('command',[])}
    if not required_scripts<=successful:raise ValueError('MODEL_RUN_EXECUTION_RECORDS_MISSING')
    for name in ['routes.json','conditions-parrot.json','yields-rxn_yields.json']:
        if data[name].get('status')!='success' or data[name].get('inference_executed') is not True:raise ValueError('MODEL_RUN_INFERENCE_NOT_PROVEN: '+name)
    report=data['report-evidence.json']
    if report.get('target')!=target:raise ValueError('MODEL_RUN_REPORT_TARGET_MISMATCH')
    for rel,h in report.get('source_hashes',{}).items():
        path=(source/rel).resolve()
        if not path.is_relative_to(source) or not path.is_file() or digest_bytes(path.read_bytes())!=h:raise ValueError('MODEL_RUN_SOURCE_HASH: '+rel)
        raw.setdefault(rel,path.read_bytes())
    if not {'input.json','routes.json','conditions-parrot.json','yields-rxn_yields.json'}<=set(report.get('source_hashes',{})):raise ValueError('MODEL_RUN_SOURCE_HASH_COVERAGE')
    for rel,h in manifest.get('files',{}).items():
        path=(source/rel).resolve()
        if not path.is_relative_to(source) or not path.is_file() or digest_bytes(path.read_bytes())!=h:raise ValueError('MODEL_RUN_MANIFEST_HASH: '+rel)
    if not set(FILES)-{'manifest.json'}<=set(manifest.get('files',{})):raise ValueError('MODEL_RUN_MANIFEST_HASH_COVERAGE')
    for name,lock_key in [('conditions-parrot.json','parrot'),('yields-rxn_yields.json','rxn_yields')]:
        if data[name].get('checkpoint_sha256')!=asset_lock[lock_key]['files']['pytorch_model.bin']:raise ValueError('MODEL_RUN_UNREVIEWED_CHECKPOINT: '+lock_key)
    baseline={(s['route_id'],s['step_id']):s for s in base_units['routes_and_steps']['data']['steps']}
    selected={(s['route_id'],s['step_id']):s for s in report.get('report_steps',[])}
    if len(selected)!=len(report.get('report_steps',[])):raise ValueError('MODEL_RUN_DUPLICATE_SELECTED_STEP')
    if set(selected)!=set(baseline):raise ValueError('MODEL_RUN_UNSUPPORTED_ROUTE_SET: existing analyses require the same benzocaine four-step identities')
    route_ids={r for r,s in baseline}
    if set(report.get('selected_route_ids',[]))!=route_ids or len(report['selected_route_ids'])!=len(route_ids):raise ValueError('MODEL_RUN_SELECTED_ROUTE_LIST_MISMATCH')
    yields={(s['route_id'],s['step_id']):s for s in data['yields-rxn_yields.json'].get('predictions',[])}
    if len(yields)!=len(data['yields-rxn_yields.json'].get('predictions',[])):raise ValueError('MODEL_RUN_DUPLICATE_YIELD_STEP')
    candidates={};known_tokens={r['smiles'] for r in base_units['token_identity']['data']}
    known_tokens.update(value for row in base_units['parrot_candidates']['data'] for slot,value in row.items() if slot in ['catalyst1','solvent1','solvent2','reagent1','reagent2'] and value)
    for row in data['conditions-parrot.json'].get('predictions',[]):
        for location in row.get('steps',[]):
            key=(location['route_id'],location['step_id'])
            if key in candidates:raise ValueError('MODEL_RUN_DUPLICATE_CONDITION_STEP')
            candidates[key]=row
    normalized={(route['route_id'],step['step_id']):step for route in data['routes.json'].get('predictions',[]) for step in route['steps']}
    if len(normalized)!=sum(len(route['steps']) for route in data['routes.json'].get('predictions',[])):raise ValueError('MODEL_RUN_DUPLICATE_ROUTE_STEP')
    new_steps=[];parrot=[]
    mean=float(base_units['normalization']['data']['training_yield_mean']);std=float(base_units['normalization']['data']['training_yield_std'])
    for key,old in baseline.items():
        if key not in yields or key not in candidates or key not in normalized:raise ValueError('MODEL_RUN_SELECTED_STEP_OUTPUT_MISSING')
        step=selected[key];y=yields[key];co=candidates[key]
        for row in [step,y,co,normalized[key]]:
            if row.get('reaction_smiles')!=old['reaction_smiles']:raise ValueError('MODEL_RUN_UNSUPPORTED_REACTION: '+str(key))
        if step.get('yield_prediction')!=y:raise ValueError('MODEL_RUN_REPORT_YIELD_JOIN_MISMATCH')
        if not isinstance(step.get('conditions'),dict) or step['conditions'].get('candidates')!=co.get('candidates'):raise ValueError('MODEL_RUN_REPORT_CONDITION_JOIN_MISMATCH')
        if not co.get('candidates'):raise ValueError('MODEL_RUN_EMPTY_CONDITION_CANDIDATES')
        for candidate in co['candidates']:
            for slot in ['catalyst1','solvent1','solvent2','reagent1','reagent2']:
                if candidate.get(slot) and candidate[slot] not in known_tokens:raise ValueError('MODEL_RUN_UNREVIEWED_CONDITION_IDENTITY: '+candidate[slot])
            parrot.append({'route_id':key[0],'step_id':key[1],**candidate})
        if not isinstance(y.get('raw_value'),(int,float)) or not isinstance(y.get('yield_percent'),(int,float)) or not math.isfinite(y['yield_percent']):raise ValueError('MODEL_RUN_INVALID_YIELD')
        if not 0<=y['yield_percent']<=100 or y.get('raw_output_scale')!='standardized_fraction':raise ValueError('MODEL_RUN_NONPHYSICAL_YIELD_OR_UNREVIEWED_SCALE')
        if abs(100*(y['raw_value']*std+mean)-y['yield_percent'])>1e-7:raise ValueError('MODEL_RUN_YIELD_NORMALIZATION_MISMATCH')
        if y.get('conditions_in_input') is not False or not isinstance(y.get('input_tokens'),int) or not isinstance(y.get('max_input_tokens'),int):raise ValueError('MODEL_RUN_INPUT_PROVENANCE_MISSING')
        if y['max_input_tokens']!=base_units['checkpoint_eval']['data']['saved_checkpoint_args']['max_seq_length'] or y['input_tokens']!=old['yield_record']['input_tokens']:raise ValueError('MODEL_RUN_UNREVIEWED_TOKENIZER_OR_INPUT_SETTINGS')
        if not isinstance(y.get('input_truncated'),bool) or y['input_truncated']!=(y['input_tokens']>y['max_input_tokens']):raise ValueError('MODEL_RUN_TRUNCATION_FLAG_MISMATCH')
        new=copy.deepcopy(old);new['yield_record']={**y,'record_date':data['yields-rxn_yields.json'].get('completed_at',data['yields-rxn_yields.json'].get('created_at','recorded run; date unavailable'))}
        new['metadata']=copy.deepcopy(step.get('metadata',{}));new['depends_on']=copy.deepcopy(step.get('depends_on',[]));new['precursor_stock_flags']=copy.deepcopy(step.get('precursor_stock_flags',[]))
        new_steps.append(new)
    overlay=copy.deepcopy(base_units)
    overlay['routes_and_steps']['data']={'all_routes':report['route_summary'],'selected_route_ids':report['selected_route_ids'],'steps':new_steps}
    overlay['parrot_candidates']['data']=parrot
    raw_routes=data['routes.raw.json']
    index=int('route-05'.split('-')[-1])-1
    if not isinstance(raw_routes,list) or index>=len(raw_routes):raise ValueError('MODEL_RUN_RAW_ROUTE_TREE_MISSING')
    nodes=[]
    def collect(molecule,is_root=False):
        if not is_root:
            if not isinstance(molecule.get('in_stock'),bool):raise ValueError('MODEL_RUN_RAW_STOCK_FLAG_MISSING')
            nodes.append({'smiles':molecule['smiles'],'in_stock':molecule['in_stock']})
        for reaction in molecule.get('children',[]):
            for precursor in reaction.get('children',[]):collect(precursor)
    collect(raw_routes[index],True)
    expected_species={s for row in new_steps if row['route_id']=='route-05' for s in row['precursor_smiles']}
    if {r['smiles'] for r in nodes}!=expected_species:raise ValueError('MODEL_RUN_RAW_ROUTE_IDENTITY_MISMATCH')
    overlay['route_tree']['data']={'nodes':nodes,'materialized_steps':[{'step_id':s['step_id'],'precursor_smiles':s['precursor_smiles'],'precursor_stock_flags':s['precursor_stock_flags']} for s in new_steps if s['route_id']=='route-05']}
    # Existing quantum/property/GUI records remain explicitly stored supplements,
    # applicable only because exact target and all four reaction identities match.
    for key in ['routes_and_steps','parrot_candidates','route_tree']:
        overlay[key]['provenance']={'source_file':'frozen-evidence/overlay.json','scope':'provided recorded model run, not default stored predictions','source_hashes':{k:digest_bytes(v) for k,v in raw.items()}}
    return {'schema':1,'mode':'model-run','units':overlay,'source_file_hashes':{k:digest_bytes(v) for k,v in raw.items()},
            'source_files':{k:v.decode('utf-8') for k,v in raw.items()},'stored_supplements':['MOPAC','EPI','Visualizer','historical harness','literature'],
            'scope':'No inference performed by importer. No missing model result is filled from defaults. Existing supplements require exact same target, four reactions and reviewed checkpoints.'}

def verify_frozen(overlay):
    if overlay.get('mode')!='model-run':raise ValueError('MODEL_RUN_OVERLAY_MODE')
    for name,value in overlay['source_files'].items():
        if digest_bytes(value.encode('utf-8'))!=overlay['source_file_hashes'][name]:raise ValueError('MODEL_RUN_FROZEN_BYTES_CHANGED: '+name)
    return True
