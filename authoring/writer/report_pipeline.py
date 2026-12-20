"""Six scoped Solar calls, immutable code tables, strict contracts and deterministic assembly.
Default build is OFFLINE. Network is reachable only with --execute and scoped approval.
"""
from pathlib import Path
from decimal import Decimal as D
from datetime import datetime,timezone
from collections import Counter
import argparse,csv,hashlib,io,json,re,os,sys,urllib.request,urllib.error,html,shutil
from fact_contract import Contract, VERSION as CONTRACT_VERSION
import linkage,evidence_modes
_ACTIVE_OVERLAY=None
def activate_overlay(value=None):
 global _ACTIVE_OVERLAY
 if value is not None:evidence_modes.verify_frozen(value)
 _ACTIVE_OVERLAY=value

HERE=Path(__file__).resolve().parent
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dumps(x):return json.dumps(x,ensure_ascii=False,indent=2)
def save(p,x):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
 p.write_text(x if isinstance(x,str) else dumps(x),encoding='utf-8',newline='\n')
def clean(s):return re.sub(r'<!--.*?-->','',s,flags=re.S)
def markdown_table(columns,rows):
 def cell(x):
  value=str(x if x is not None else '미확인').replace('|','\\|').replace('\n','<br>')
  # Recover only known range/unit encoding, not any scientific wording/value.
  value=re.sub(r'(?<=\d)\?(?=\d)','–',value).replace(' ?C',' °C')
  return value
 return '\n'.join(['| '+' | '.join(columns)+' |','| '+' | '.join('---' for _ in columns)+' |']+['| '+' | '.join(cell(r.get(k,'')) for k in columns)+' |' for r in rows])
def table_record(id,owner,columns,rows,cites,body_rows=None):
 stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=columns,lineterminator='\n');writer.writeheader();writer.writerows([{c:r.get(c,'') for c in columns} for r in rows])
 csvtext=stream.getvalue();body=markdown_table(columns,body_rows if body_rows is not None else rows)
 return {'id':id,'owner':owner,'columns':columns,'rows':rows,'CSV':csvtext,'csv_SHA256':hashlib.sha256(csvtext.encode()).hexdigest(),'markdown':body,'markdown_SHA256':hashlib.sha256(body.encode()).hexdigest(),'cites':cites,'raw_row_count':len(rows),'raw_columns':list(columns),'body_row_count':len(body_rows if body_rows is not None else rows)}

def make_tables(units):
 """No inferred experimental facts. Raw CSVs remain lossless; display formatting separate."""
 d={k:v['data'] for k,v in units.items()};tables=[]
 cols=['route_id','step_id','rank','catalyst1','solvent1','solvent2','reagent1','reagent2','sequence_score']
 rows=d['parrot_candidates']
 # Prespecified body selection; all60 records retained in CSV and writer evidence.
 selected=[r for r in rows if int(r['rank'])<=3 or (r['route_id']=='route-01' and int(r['rank'])==4)]
 display=[]
 for r in selected:
  rr=dict(r);rr['sequence_score']=f"{D(str(r['sequence_score'])):.4f}";display.append(rr)
 tables.append(table_record('T_PARROT','S01',cols,rows,['D1'],display))
 tables.append(table_record('T_IDENTITIES','S01',['smiles','rdkit_formula','identity','pubchem_cid'],d['token_identity'],['D12']))
 yields=[]
 for s in d['routes_and_steps']['steps']:
  y=s['yield_record'];yields.append({'route_id':s['route_id'],'step_id':s['step_id'],**{k:y[k] for k in ['raw_value','yield_percent','input_tokens','max_input_tokens','input_truncated','conditions_in_input']}})
 yd=[{**r,'raw_value':f"{D(str(r['raw_value'])):.8f}",'yield_percent':f"{D(str(r['yield_percent'])):.2f}"} for r in yields]
 tables.append(table_record('T_YIELDS','S02',list(yields[0]),yields,['D1','D16'],yd))
 c=d['checkpoint_eval'];n=d['normalization']
 stats=[{'field':k,'value':v} for k,v in {'checkpoint':c['checkpoint'],'R2':c['stored_eval_results']['r2'],'eval_loss':c['stored_eval_results']['eval_loss'],'train_rows':c['public_table_counts']['train'],'test_rows':c['public_table_counts']['test'],'normalization_mean':n['training_yield_mean'],'normalization_std':n['training_yield_std'],'saved_epochs':c['saved_checkpoint_args']['num_train_epochs'],'current_default_epochs':c['current_training_defaults']['num_train_epochs']}.items()]
 # Named source fields: no positional inference between settings and metrics.
 for scope in ['saved_checkpoint_args','current_training_defaults']:
  for key in ['max_seq_length','num_train_epochs','evaluate_during_training','train_batch_size','eval_batch_size','learning_rate','manual_seed']:
   if key in c[scope]:stats.append({'field':scope+'.'+key,'value':c[scope][key]})
 tables.append(table_record('T_MODEL','S02',['field','value'],stats,['8','21','D16']))
 tables.append(table_record('T_REVIEW','S02',['route_id','step_id','support','limitations','correctness_verdict'],d['yield_review_steps'],['D16']))
 timeline=[{'object':'historical_execution','date':d['routes_and_steps']['steps'][0]['yield_record'].get('record_date','2026-10-31'),'recorded_status':d['routes_and_steps']['steps'][0]['yield_record']['applicability']},
           {'object':'official_method_review','date':c['method_source_review_completed_date'],'recorded_status':'completed'},
           {'object':'new_benzocaine_experimental_validation_records','date':'','recorded_status':len(c['new_benzocaine_experimental_validation_records'])}]
 tables.append(table_record('T_TIMELINE','S02',['object','date','recorded_status'],timeline,['D1','D16']))
 m=d['mcmaster_procedure'];lit=[]
 for r in d['primary_literature']:
  lit.append({'record':r['key'],'substrate':r['starting_material'],'catalyst':r['catalyst'],'solvent':r['solvent'],'temperature':r['temperature'],'time':r['time'],'yield':r['yield']['reported'],'yield_basis':r['yield']['basis']})
 lit.append({'record':'McMaster','substrate':m['substrate'],'catalyst':str(m['concentrated_H2SO4_volume_ml'])+' mL conc H2SO4','solvent':f"{m['ethanol_volume_ml']} mL {m['ethanol_percent']}% ethanol",'temperature':'reflux','time':str(m['reflux_minutes'])+' min','yield':m['representative_isolated_yield_percent'],'yield_basis':'대표 분리수율 미확인'})
 tables.append(table_record('T_LITERATURE','S03',list(lit[0]),lit,['18','19','22']))
 for tid,key,cols,cites in [
  ('T_MOPAC','mopac_all_conformers',['species_id','conformer_index','energy_quantity','raw_heat_kcal_mol','relative_heat_kcal_mol','energy_unit','comparison_eligible'],['D5']),
  ('T_EPI','epi_data',['species_id','property','series','value_celsius','unit','availability','classification'],['D6']),
  ('T_VISUALIZER','visualizer_measurements',['measurement_id','conformer_index','atoms_visualizer_names','measurement','value','unit'],['D7'])]:
  tables.append(table_record(tid,'S04',cols,d[key],cites))
 hr=[]
 for r in d['additional_run_metadata']['harness']:
  hr.append({'run':r['run'],**r['settings'],'system_bytes':r['message_bytes_by_role']['system'],'user_bytes':r['message_bytes_by_role']['user'],'roles':','.join(r['message_role_sequence']),'containers':','.join(r['content_container_types']),'request_assistant_context_bytes':r['assistant_message_bytes'],'tools_key_present':r['tools_key_present']})
 for row,tag in zip(hr,['opencode','pi']):
  raw=load(HERE/f'data/review-only/bonus/sources/H_{tag}_response.raw.json/response.raw.json')
  content=raw['choices'][0]['message']['content']
  row['response_content_UTF8_bytes_public_snapshot']=len(content.encode('utf-8'))
  row['response_present']=bool(content)
  row['request_bytes_basis']='historical original request metadata'
  row['response_bytes_basis']='published response content UTF-8 snapshot'
 tables.append(table_record('T_HARNESS','S05',list(hr[0]),hr,['D8']))
 return {t['id']:t for t in tables}

def context_data(config):
 units=json.loads(dumps(_ACTIVE_OVERLAY['units'])) if _ACTIVE_OVERLAY else load(HERE/'data/evidence-units.json')
 registry=load(HERE/'data/citation-registry.json');figures=load(HERE/'data/figure-manifest.json')
 if _ACTIVE_OVERLAY:
  registry['D1']={**registry['D1'],'title':'명시적으로 지정한 모델 실행 결과와 원시 출력','source_unit_ids':['routes_and_steps','parrot_candidates']}
 for relative,expected in load(HERE/'data/bonus-lock.json').items():
  if digest(HERE/relative)!=expected:raise ValueError('Bonus source snapshot changed: '+relative)
 tables=make_tables(units)
 target=units['target']['data']
 target_rows=[{'필드':field,'입력값':target[key]} for field,key in [('물질명','name_ko'),('영문명','name'),('분자식','formula'),('SMILES','smiles'),('PubChem CID','pubchem_cid')]]
 tables['T_TARGET']=table_record('T_TARGET','S06',['필드','입력값'],target_rows,['1'])
 comparisons=[]
 for route in units['routes_and_steps']['data']['all_routes']:
  if route['route_id'] not in ['route-01','route-02','route-05']:continue
  steps=[s for s in units['routes_and_steps']['data']['steps'] if s['route_id']==route['route_id']]
  comparisons.append({'경로':route['route_id'],'단계 수':route['step_count'],'모델 상태 점수':format(route['scores']['state score'],'.5f'),'단계 수율 예측 %':' / '.join(format(s['yield_record']['yield_percent'],'.2f') for s in steps),'근거 수준':'구조 입력 예측·실험 미검증'})
 tables['T_ROUTES']=table_record('T_ROUTES','S01',list(comparisons[0]),comparisons,['D1','D16'])
 # Display-only overlay: preserve historical CSV and take the already approved
 # pressure field from the primary-source extraction. Do not combine experiments.
 phase=[dict(row) for row in units['bonus_epi']['data']['conditions-and-phase']]
 phase[0]['압력']=units['primary_literature']['data'][0]['pressure']
 tables['T_PHASE']=table_record('T_PHASE','S04',list(phase[0]),phase,['B_E','18','19','22'])
 rubric=units['bonus_harness']['data']['rubric']
 tables['T_HARNESS_SCORE']=table_record('T_HARNESS_SCORE','S05',list(rubric[0]),rubric,['B_H'])
 # Full lossless CSVs remain available; body tables use fixed compact projections.
 epi=units['bonus_epi']['data']['properties']
 tables['T_EPI']['markdown']=markdown_table(list(epi[0]),epi)
 counts=units['bonus_harness']['data']['counts']['counts']
 score=[{'하네스':h,**v} for h,v in counts.items()]
 tables['T_HARNESS_COUNTS']=table_record('T_HARNESS_COUNTS','S05',list(score[0]),score,['B_H'])
 styles=[{'하네스':x['name'],'문체·구성':x['method']} for x in units['harness_style']['data']]
 tables['T_HARNESS_STYLE']=table_record('T_HARNESS_STYLE','S05',list(styles[0]),styles,['P_STYLE'])
 executions=[{'모델':x['model'],'역할':x['role'],'실제 상태':x['execution_status']} for x in units['model_execution_status']['data']]
 tables['T_EXECUTION']=table_record('T_EXECUTION','S06',list(executions[0]),executions,['D1','2','3','4','5','6','7'])
 # Reproduction requirement: show all16 criteria, not only aggregate counts.
 columns=['평가 항목','OpenCode','Pi']
 display=[{'평가 항목':row['동일 판정 기준'],'OpenCode':row['OpenCode'],'Pi':row['Pi']} for row in rubric]
 tables['T_HARNESS_SCORE']['markdown']=markdown_table(columns,display)
 tables['T_HARNESS_SCORE']['body_row_count']=len(display)
 hr=[]
 for row in tables['T_HARNESS']['rows']:
  hr.append({'실행':row['run'],'원본 요청 system bytes':row['system_bytes'],'원본 요청 user bytes':row['user_bytes'],'원본 요청 assistant 문맥 bytes':row['request_assistant_context_bytes'],'공개 응답 UTF-8 bytes':row['response_content_UTF8_bytes_public_snapshot'],'실제 응답 존재':row['response_present']})
 tables['T_HARNESS']['markdown']=markdown_table(list(hr[0]),hr)
 roles=[{'실행':row['run'],'요청 메시지 역할':row['roles'],'요청 내용 컨테이너':row['containers']} for row in tables['T_HARNESS']['rows']]
 tables['T_HARNESS_ROLES']=table_record('T_HARNESS_ROLES','S05',list(roles[0]),roles,['D8'])
 tables['T_MAPPING']=linkage.mapping_table(units,table_record)
 tables['T_COMPARISON_FACTS']=linkage.fact_comparison(units,table_record)
 decision=[{'경로':route,**{title:'' for title in linkage.CELL_FIELDS.values()}} for route in linkage.ROUTES]
 tables['T_DECISION']=linkage.transpose(table_record,table_record('T_DECISION','S06',list(decision[0]),decision,[]))
 tables['T_DECISION']['requires_Solar_cells']=True
 selected=units['mopac_selected']['data']
 # Keep all25 values in raw CSV; selected records are already represented in the graph.
 tables['T_MOPAC']['markdown']=markdown_table(tables['T_MOPAC']['columns'],[r for r in tables['T_MOPAC']['rows'] if float(r['relative_heat_kcal_mol'])==0])
 # Detailed checkpoint paths and full precision stay in lossless source CSV/JSON.
 stat_labels={'R2':'결정계수(R²)','eval_loss':'평가 손실','train_rows':'공개 표 학습 행 수','test_rows':'공개 표 시험 행 수','normalization_mean':'학습 수율 평균(분율)','normalization_std':'학습 수율 표준편차(분율)','saved_epochs':'저장 학습 에폭','current_default_epochs':'공식 코드 기본 에폭'}
 stat_display=[]
 for row in tables['T_MODEL']['rows']:
  if row['field']=='checkpoint':continue
  value=row['value']
  if row['field'] in ['R2','eval_loss','normalization_mean','normalization_std']:value=f"{float(value):.{3 if row['field']=='R2' else 4}f}"
  stat_display.append({'항목':stat_labels.get(row['field'],row['field']),'값':value})
 tables['T_MODEL']['markdown']=markdown_table(['항목','값'],stat_display)
 headers={'route_id':'경로','step_id':'단계','rank':'후보 순위','sequence_score':'순서 생성 점수','smiles':'구조 SMILES','rdkit_formula':'분자식','identity':'물질 식별','pubchem_cid':'PubChem CID','raw_value':'원시 출력','yield_percent':'예측 수율 %','input_tokens':'입력 토큰','max_input_tokens':'입력 한도','input_truncated':'입력 잘림','conditions_in_input':'조건 입력 여부','field':'필드','value':'값','support':'지지 근거','limitations':'한계','correctness_verdict':'정확도 판단','object':'검토 대상','date':'날짜','recorded_status':'기록 상태','record':'문헌','substrate':'기질','catalyst':'촉매','solvent':'용매','temperature':'온도','time':'시간','yield':'수율','yield_basis':'수율 정의','species_id':'물질','conformer_index':'배좌','energy_quantity':'물리량','raw_heat_kcal_mol':'생성열 kcal/mol','relative_heat_kcal_mol':'동일물질 상대값','energy_unit':'단위','comparison_eligible':'비교 범위','measurement_id':'측정ID','atoms_visualizer_names':'원자','measurement':'측정 종류','unit':'단위'}
 for t in tables.values():
  lines=t['markdown'].splitlines();cells=lines[0].strip('| ').split(' | ');lines[0]='| '+' | '.join(headers.get(x,x) for x in cells)+' |';t['markdown']='\n'.join(lines)
  t['raw_row_count']=len(t['rows'])
  t['body_row_count']=len(t['markdown'].splitlines())-2
  t['body_columns']=t['markdown'].splitlines()[0].strip('| ').split(' | ')
  t['markdown_SHA256']=hashlib.sha256(t['markdown'].encode()).hexdigest()
 return units,registry,figures,tables
def writer_projection(value):
 """Keep scientific values/locations; move local paths/hashes/extraction logs to audit data."""
 excluded={'original_path','source_file','raw_file','input_file','out','raw_heat_line','heat_line','source_pointer','screen_evidence','structure_file','template_hash','system_sha256','user_sha256','evidence_ids','source_locations','selected_by'}
 if isinstance(value,dict):return {k:writer_projection(v) for k,v in value.items() if k not in excluded and not k.endswith('sha256')}
 if isinstance(value,list):return [writer_projection(v) for v in value]
 return value
def bundle_hash():
 paths=[HERE/'config.json',HERE/'skill/SKILL.md']+sorted(HERE.glob('*.py'))+sorted((HERE/'data').rglob('*'))
 repository=(HERE/'../..').resolve()
 external=['analyses/mopac/analysis-summary.json','analyses/mopac/run-manifest.json','analyses/mopac/public-source-map.json','analyses/mopac/public-conformer-index.csv']
 return hashlib.sha256(dumps({'files':{str(p.relative_to(HERE)):digest(p) for p in paths if p.is_file()},'external_sources':{name:digest(repository/name) for name in external},'model_run_overlay':_ACTIVE_OVERLAY}).encode()).hexdigest()
def latest_cumulative(config,out=None):
 repo=(HERE/config['repository_relative']).resolve()
 candidates=[load(HERE/'data/ledger-baseline.json')['project_cumulative_conservative_USD']]
 ledger_paths=list((repo/'reports').glob('**/cumulative-ledger-after.json'))+list((repo/'runs').glob('**/cumulative-ledger-after.json'))+list(HERE.parent.glob('**/cumulative-ledger-after.json'))
 for p in ledger_paths:
  try:
   d=load(p)
   if isinstance(d.get('project_cumulative_conservative_USD'),(int,float)):candidates.append(d['project_cumulative_conservative_USD'])
  except (OSError,ValueError):continue
 return D(str(max(candidates)))
def cost_upper(request,config):
 size=sum(len(m['content'].encode()) for m in request['messages']);proxy=size+2048
 price=config['price'];amount=(D(proxy)*D(str(price['input_per_M']))+D(request['max_tokens'])*D(str(price['output_per_M'])))*D('1.10')/D(1000000)
 return {'input_bytes':size,'input_byte_proxy':proxy,'max_output_tokens':request['max_tokens'],'context_proxy':proxy+request['max_tokens'],'upper_USD_VAT':float(amount),'exact_token_count':None}

def prepare(out,config):
 out=Path(out)
 if out.exists():raise FileExistsError('Choose a fresh output folder; existing run is preserved')
 units,registry,figures,tables=context_data(config);system=(HERE/'skill/SKILL.md').read_text(encoding='utf-8')
 contract=Contract(config,units,registry,figures,tables)
 out.mkdir(parents=True);save(out/'bundle.json',{'bundle_SHA256':bundle_hash(),'mode':'OFFLINE_PREPARATION','Solar_calls':0})
 save(out/'fact-registry.json',{'version':CONTRACT_VERSION,'facts':contract.facts,'aliases':contract.aliases})
 save(out/'layout-plan.json',{s['id']:s['layout_plan'] for s in config['sections']})
 source_index=[]
 for key,entry in registry.items():
  source_index+=['<a id="ref-'+key+'"></a>','## '+key,entry['title']]
  for data_key in entry.get('source_unit_ids',[]):
   save(out/f'provenance/units/{data_key}.json',units[data_key]);source_index.append('- ['+data_key+'](units/'+data_key+'.json)')
  if entry.get('url'):source_index.append(entry['url'])
 save(out/'provenance/source-index.md','\n\n'.join(source_index))
 for f in figures:
  src=HERE/f['asset_path'];dest=out/f['asset_path'];dest.parent.mkdir(parents=True,exist_ok=True)
  if digest(src)!=f['sha256']:raise ValueError('Asset snapshot mismatch')
  shutil.copyfile(src,dest)
 for tid,t in tables.items():
  save(out/f'tables/{tid}.csv',t['CSV']);save(out/f'tables/{tid}.md',t['markdown'])
 costs=[]
 for section in config['sections']:
  data={}
  for key in section['source_units']:
   datum=json.loads(dumps(units[key]['data']))
   if key=='additional_run_metadata':datum={'harness':datum['harness']} if section['id']=='S05' else {k:datum[k] for k in ['mopac','epi']}
   if key=='additional_run_metadata' and section['id']=='S04':
    # Service-health bookkeeping is retained in provenance, not used as a
    # scientific claim about individual EPI requests.
    datum['epi']={k:v for k,v in datum['epi'].items() if k!='service_health'}
    summary=load((HERE/config['repository_relative'])/'analyses/mopac/analysis-summary.json')
    datum['mopac']['recorded_calculation_type']=summary['method']
   if key=='bonus_epi':datum['conditions-and-phase']=tables['T_PHASE']['rows']
   data[key]=writer_projection(datum)
  # Avoid repeating the exact same raw rows as CSV table evidence.
  for tid in section['tables']:
   key=config['table_source_units'].get(tid)
   if key:data.pop(key,None)
  if section['id']=='S05':data.pop('additional_run_metadata',None)
  fixed={tid:{k:tables[tid][k] for k in ['id','CSV','csv_SHA256','body_row_count','cites']} for tid in section['tables']}
  # Positions are a code-only contract, not model output responsibilities.
  model_contract={k:v for k,v in section.items() if k not in ['layout_plan','format']}
  # Exact source identifiers are source links, not model-authored reference numbers.
  # Their claim-level adequacy is still a mandatory independent review.
  model_contract['citation_rule']='Use only [cite: ID] from allowed_citations and only for supported claims. Do not use a fact tag for a source ID.'
  model_contract['format']={'protocol':'structured-blocks-v4','output_schema':{'items':{x['id']:{'text':'Solar scientific interpretation; use short facts only when essential','sources':x.get('required_cites',[])} for x in section['items']},'captions':{fid:{'text':'Solar caption from documented observations','sources':[]} for fid in section['figures']}},'rule':'Return one JSON object. Every block has text and sources. Source IDs are selected only when they support that block. Code formats citation numbers, facts and placement.'}
  user={'section_contract':model_contract,'evidence_data':data,'fixed_tables':fixed,
        'allowed_citations':{k:{field:registry[k][field] for field in ['title','url','supports'] if field in registry[k]} for k in section['allowed_citations']},
        'owned_figures':[f for f in figures if f['figure_id'] in section['figures']],
        'source_mode':'model-run' if _ACTIVE_OVERLAY else 'stored-evidence',
        'figure_pixels_sent':False,'data_keys_are_not_citations':True,
        'no_prior_manuscripts_or_Solar_sentences':True}
  user['fact_contract']={'version':CONTRACT_VERSION,'syntax':'[fact: short_alias] only; use aliases from this request',
       'aliases':contract.request_catalog(section),'source_scope':section['source_units']+['target'],
       'rules':'Write scientific interpretation. Code supplies exact numerical facts, settings, scores and structures in fixed tables. Do not repeat numerical table rows in prose. Use only listed short aliases when a name/value is essential. Never invent pointers, literals, placement markers or extra units. Captions describe only documented observations.'}
  user['fixed_tables']={tid:{**v,'placement':'automatic; do not emit a table marker','fact_source':'code-owned factual table; do not refer to row numbers in output'} for tid,v in fixed.items() if tid!='T_DECISION'}
  if 'T_DECISION' in fixed:user['interpretation_cells']={'table':'T_DECISION','source':'Only the designated DEC item texts are inserted. No empty cells or copied prior manuscript.','route_keys':list(linkage.ROUTES)}
  user['global_target']={key:units['target']['data'][key] for key in ['name','name_ko','formula','smiles','pubchem_cid']}
  if section['id']=='S05':user['harness_io_contract']=[{'run':row['run'],'request_assistant_role_present':'assistant' in row['roles'].split(','),'actual_response_present':row['response_present'],'request_byte_scope':row['request_bytes_basis'],'response_byte_scope':row['response_bytes_basis']} for row in tables['T_HARNESS']['rows']]
  req={'model':config['model'],'messages':[{'role':'system','content':system},{'role':'user','content':json.dumps(user,ensure_ascii=False,separators=(',',':'))}],
       'temperature':0,'reasoning_effort':'none','max_tokens':section['max_output_tokens'],'n':1,'stream':False}
  save(out/f'requests/{section["id"]}.json',req)
  c=cost_upper(req,config);c.update(section_id=section['id'],request_SHA256=digest(out/f'requests/{section["id"]}.json'));costs.append(c)
 total=sum((D(str(c['upper_USD_VAT'])) for c in costs),D(0));cum=latest_cumulative(config)
 report={'per_section':costs,'all_six_upper_USD_VAT':float(total),'price_basis':config['price'],'project_cumulative_USD':float(cum),'project_cap_USD':config['project_cap_USD'],'project_remaining_USD':float(D(str(config['project_cap_USD']))-cum),'fits_project_cap':cum+total<=D(str(config['project_cap_USD'])),'all_contexts_fit_512000':all(c['context_proxy']<=512000 for c in costs),'automatic_retries':0,'actual_calls':0,'approval_for_calls':False,'scope':'prepared bytes +2048 framing proxy; actual tokenizer/server not measured'}
 save(out/'cost-and-limits.json',report);save(out/'table-manifest.json',{k:{f:v for f,v in t.items() if f not in ['CSV','markdown','rows']} for k,t in tables.items()})
 return report

def span(text,tag):
 pat=r'\[\[BEGIN:'+re.escape(tag)+r'\]\](.*?)\[\[END:'+re.escape(tag)+r'\]\]'
 matches=list(re.finditer(pat,text,re.S))
 if len(matches)!=1:raise ValueError('Expected one fragment '+tag)
 return matches[0].group(1).strip(),matches[0].span()
def decode_section_output(section,text):
 if not text.lstrip().startswith('{'):return text
 def unique(pairs):
  result={}
  for key,value in pairs:
   if key in result:raise ValueError('DUPLICATE_JSON_KEY: '+key)
   result[key]=value
  return result
 data=json.loads(text,object_pairs_hook=unique)
 if set(data)!={'items','captions'} or not isinstance(data['items'],dict) or not isinstance(data['captions'],dict):raise ValueError('SECTION_JSON_SCHEMA')
 if set(data['items'])!={x['id'] for x in section['items']} or set(data['captions'])!=set(section['figures']):raise ValueError('SECTION_JSON_IDS')
 for group in ['items','captions']:
  for key,value in list(data[group].items()):
   if section.get('output_protocol')=='structured-blocks-v4':
    if not isinstance(value,dict) or set(value)!={'text','sources'} or not isinstance(value['text'],str) or not isinstance(value['sources'],list) or any(not isinstance(x,str) for x in value['sources']):raise ValueError('SECTION_TYPED_BLOCK: '+key)
    if len(value['sources'])!=len(set(value['sources'])) or set(value['sources'])-set(section['allowed_citations']):raise ValueError('SECTION_SOURCE_IDS: '+key)
    if re.search(r'\[cite:',value['text']):raise ValueError('INLINE_CITATION_NOT_TYPED: '+key)
    data[group][key]=value['text']+' '+ ' '.join('[cite: '+x+']' for x in value['sources'])
   value=data[group][key]
   if not isinstance(value,str) or re.search(r'\[\[|\[(?:/?caption|figure|table):?',value):raise ValueError('SECTION_JSON_NESTED_CONTROL')
 fragments=[]
 for i,tag in enumerate(section['fragments']):
  ids=section.get('fragment_item_ownership',{}).get(tag,[x['id'] for x in section['items']])
  parts=['[[item:'+key+']]\n'+data['items'][key]+'\n[[/item]]' for key in ids]
  if i==0:parts+=['[caption:'+key+']\n'+data['captions'][key]+'\n[/caption]' for key in section['figures']]
  fragments.append('[[BEGIN:'+tag+']]\n'+'\n\n'.join(parts)+'\n[[END:'+tag+']]')
 return '\n\n'.join(fragments)

def validate(section,text,config,units,registry,figures,tables):
 contract=Contract(config,units,registry,figures,tables)
 machine_events=[];source_errors=[]
 try:
  def unique(pairs):
   obj={}
   for key,value in pairs:
    if key in obj:raise ValueError('DUPLICATE_JSON_KEY: '+key)
    obj[key]=value
   return obj
  payload=json.loads(text,object_pairs_hook=unique)
  rawitems={k:(v.get('text','') if isinstance(v,dict) else v) for k,v in payload.get('items',{}).items()}
  rawcaps={k:(v.get('text','') if isinstance(v,dict) else v) for k,v in payload.get('captions',{}).items()}
  source_errors=linkage.semantic_issues(section,rawitems,rawcaps,contract)
  # Preserve response bytes; normalize only exact verified identity lexemes.
  for group in ['items','captions']:
   for key,value in payload.get(group,{}).items():
    original=value.get('text','') if isinstance(value,dict) else value
    normalized,events=linkage.normalize_surface(section,original,contract)
    machine_events += [{'block':key,**event} for event in events]
    if isinstance(value,dict):value['text']=normalized
    else:payload[group][key]=normalized
  canonical=decode_section_output(section,json.dumps(payload,ensure_ascii=False))
 except (ValueError,TypeError,AttributeError) as error:
  result=contract.validate(section,'');result['errors'].append('SECTION_PROTOCOL: '+str(error));result['structural_pass']=False
 else:result=contract.validate(section,canonical)
 result['scientific_errors']=source_errors
 result['machine_normalization']=machine_events
 if source_errors:
  result['errors'] += ['SOURCE_CONTRADICTION: '+x['item']+':'+x['code'] for x in source_errors]
  result['review_flags']=source_errors;result['structural_pass']=False
 result['protocol_raw_text_SHA256']=hashlib.sha256(text.encode()).hexdigest()
 return result

def assemble(results,config,units,registry,figures,tables):
 tables=json.loads(dumps(tables));contract=Contract(config,units,registry,figures,tables)
 if any(not r['structural_pass'] for r in results.values()):raise ValueError('Failed response: no dynamic table or document assembly')
 section=next(s for s in config['sections'] if s['id']=='S06')
 dynamic,trace=linkage.render_decisions(results,section,contract,table_record)
 tables['T_DECISION']=dynamic
 text,record=Contract(config,units,registry,figures,tables).assemble(results)
 record['dynamic_Solar_cells']=len(section['table_only_items']);record['dynamic_cell_fact_insertions']=trace
 return text,record

def audit_run(out,config):
 if load(Path(out)/'bundle.json')['bundle_SHA256']!=bundle_hash():raise ValueError('Bundle changed since request preparation')
 units,registry,figures,tables=context_data(config);results={}
 for section in config['sections']:
  p=Path(out)/'responses'/f'{section["id"]}.json'
  if not p.exists():raise ValueError('Missing actual response '+section['id'])
  r=load(p)
  if r.get('model') not in ['solar-pro4-260806','solar-pro-4-260806'] or r['choices'][0].get('finish_reason')!='stop':raise ValueError('Incomplete or wrong-model response')
  text=r['choices'][0]['message']['content']
  results[section['id']]=validate(section,text,config,units,registry,figures,tables)
  save(Path(out)/'validation'/f'{section["id"]}.json',results[section['id']])
 assembled,record=assemble(results,config,units,registry,figures,tables)
 save(Path(out)/'candidate.NOT-VERIFIED.md',assembled);save(Path(out)/'validation/assembly.json',record)
 save(Path(out)/'semantic-review-template.json',{'approved':False,'candidate_SHA256':digest(Path(out)/'candidate.NOT-VERIFIED.md'),'bundle_SHA256':bundle_hash(),'section_response_SHA256':{s['id']:digest(Path(out)/'responses'/f'{s["id"]}.json') for s in config['sections']},'required_review':['each required item actual source support','past run versus completed review versus unvalidated accuracy','BF3 reagent2 and correct D12 identity citation','harness actual setting differences','cross-section numeric/route/limitation consistency','caption/data/figure agreement'],'note':'Structural checks and markers do NOT establish scientific accuracy or semantic completeness. No final report export until independent review.'})
 return record

class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*args,**kwargs):return None
def execute(out,config,approval):
 """Future approved six-call run only. This function is never used by offline preparation/tests."""
 out=Path(out);auth=load(approval);cost=load(out/'cost-and-limits.json')
 if auth.get('approved') is not True or auth.get('bundle_SHA256')!=bundle_hash():raise PermissionError('Approval must match this exact bundle')
 if auth.get('max_calls')!=6 or auth.get('free_credit_only') is not True or auth.get('automatic_retries')!=0:raise PermissionError('Approval scope mismatch')
 if D(str(auth.get('project_cap_USD',0)))!=D(str(config['project_cap_USD'])):raise PermissionError('Project cap mismatch')
 workcap=D(str(auth['work_cap_USD_VAT']));total=D(str(cost['all_six_upper_USD_VAT']))
 if auth.get('combined_trial_cap_USD_VAT') is not None and D(str(auth.get('prior_trial_cost_USD_VAT',0)))+total>D(str(auth['combined_trial_cap_USD_VAT'])):raise ValueError('Combined trial cap insufficient')
 if total>workcap or latest_cumulative(config)+total>D(str(config['project_cap_USD'])):raise ValueError('Insufficient work/project budget')
 expires=datetime.fromisoformat(auth['free_credit_expiry_UTC'].replace('Z','+00:00'))
 if datetime.now(timezone.utc)>=expires or D(str(auth['free_credit_conservative_available_USD']))<total:raise ValueError('Free credits insufficient/expired')
 if auth.get('official_free_first_rule_confirmed') is not True:raise PermissionError('Credit-only basis missing')
 key=os.environ.get('UPSTAGE_API_KEY','').strip()
 if not key:raise RuntimeError('UPSTAGE_API_KEY is unavailable; no request sent')
 global_claim=HERE/'approval-claims'/f'{digest(approval)}.claim';global_claim.parent.mkdir(exist_ok=True)
 with global_claim.open('x') as f:f.write(datetime.now(timezone.utc).isoformat())
 units,registry,figures,tables=context_data(config);used=D(0);base=latest_cumulative(config)
 failed_sections=[]
 for call_number,(section,c) in enumerate(zip(config['sections'],cost['per_section']),1):
  sid=section['id'];requestfile=out/'requests'/f'{sid}.json'
  if digest(requestfile)!=c['request_SHA256']:raise ValueError('Request bytes changed')
  remaining=sum((D(str(x['upper_USD_VAT'])) for x in cost['per_section'] if x['section_id']>=sid),D(0))
  if used+remaining>workcap or latest_cumulative(config)+remaining>D(str(config['project_cap_USD'])):raise ValueError('Budget changed; stopped before POST')
  claim=out/'attempts'/f'{sid}.claim';claim.parent.mkdir(exist_ok=True)
  with claim.open('x') as f:f.write(datetime.now(timezone.utc).isoformat())
  raw=b'';http=None;error=None
  try:
   req=urllib.request.Request('https://api.upstage.ai/v1/chat/completions',data=requestfile.read_bytes(),headers={'Content-Type':'application/json','Authorization':'Bearer '+key},method='POST')
   with urllib.request.build_opener(NoRedirect).open(req,timeout=1200) as res:http=res.status;raw=res.read()
  except urllib.error.HTTPError as e:http=e.code;raw=e.read();error='HTTPError'
  except Exception as e:error=type(e).__name__
  raw=raw.replace(key.encode(),b'[REDACTED]');rp=out/'responses'/f'{sid}.json';rp.parent.mkdir(exist_ok=True);rp.write_bytes(raw)
  try:r=json.loads(raw)
  except ValueError:r={}
  usage=r.get('usage',{});it,ot=usage.get('prompt_tokens'),usage.get('completion_tokens');priced=None
  if isinstance(it,int) and isinstance(ot,int) and it>=0 and 0<=ot<=section['max_output_tokens']:priced=(D(it)*D(str(config['price']['input_per_M']))+D(ot)*D(str(config['price']['output_per_M'])))*D('1.10')/D(1000000)
  charge=priced if priced is not None else D(str(c['upper_USD_VAT']));used+=charge
  save(out/'execution/cumulative-ledger-after.json',{'prior_project_USD':float(base),'work_accounted_USD_VAT':float(used),'project_cumulative_conservative_USD':float(base+used),'project_cap_USD':config['project_cap_USD'],'remaining_reserved_USD_VAT':float(max(D(0),remaining-D(str(c['upper_USD_VAT'])))),'status':'RUNNING_OR_PENDING_REVIEW','actual_Console_debit':None,'calls':call_number,'retries':0,'Paid_with_credits':None,'Postpaid':None})
  save(out/'bundle.json',{'bundle_SHA256':bundle_hash(),'mode':'ACTUAL_SCOPED_CALL_RUN','Solar_calls':call_number,'semantic_status':'PENDING_INDEPENDENT_REVIEW'})
  save(out/'execution'/f'{sid}.json',{'http':http,'usage':usage,'usage_priced_USD_VAT':float(priced) if priced is not None else None,'accounted_USD_VAT':float(charge),'error':error,'POST_attempts':1,'retries':0})
  if http!=200 or priced is None or priced>D(str(c['upper_USD_VAT'])) or r.get('model') not in ['solar-pro4-260806','solar-pro-4-260806'] or (r.get('choices') or [{}])[0].get('finish_reason')!='stop':raise RuntimeError('Transport/usage/model failure; remaining calls stopped')
  text=r['choices'][0]['message']['content'];check=validate(section,text,config,units,registry,figures,tables);save(out/'validation'/f'{sid}.json',check)
  if not check['structural_pass'] or check.get('review_flags'):
   failed_sections.append(sid)
   save(out/'execution/section-progress.json',{'failed_sections':failed_sections,'calls':call_number,'policy':'Independent sections continue; failed responses are never retried or repaired'})
   continue
 if failed_sections:
  ledger=load(out/'execution/cumulative-ledger-after.json');ledger.update(closed=True,remaining_reserved_USD_VAT=0,status='INDEPENDENT_SECTIONS_COMPLETED_WITH_VALIDATION_FAILURES');save(out/'execution/cumulative-ledger-after.json',ledger)
  raise RuntimeError('Section validation failures preserved: '+', '.join(failed_sections)+'; no assembly/export and no retries')
 record=audit_run(out,config)
 ledger=load(out/'execution/cumulative-ledger-after.json');ledger.update(closed=True,remaining_reserved_USD_VAT=0,status='SIX_DRAFTS_PENDING_SEMANTIC_REVIEW');save(out/'execution/cumulative-ledger-after.json',ledger)
 return record

def main():
 parser=argparse.ArgumentParser();sub=parser.add_subparsers(dest='command',required=True)
 b=sub.add_parser('build');b.add_argument('--out',type=Path,required=True);b.add_argument('--execute',action='store_true');b.add_argument('--approval',type=Path)
 a=sub.add_parser('audit');a.add_argument('--out',type=Path,required=True)
 t=sub.add_parser('selftest')
 args=parser.parse_args();config=load(HERE/'config.json')
 if args.command=='selftest':
  import unittest
  suite=unittest.defaultTestLoader.discover(str(HERE/'tests'));result=unittest.TextTestRunner(verbosity=2).run(suite)
  save(HERE/'offline-test-results.json',{'tests':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'pass':result.wasSuccessful(),'fixtures':'synthetic only, not Solar-authored prose','Solar_calls':0});sys.exit(0 if result.wasSuccessful() else 1)
 if args.command=='audit':print(dumps(audit_run(args.out,config)));return
 # Never create a live request just because the default offline build was invoked.
 if args.execute and not args.approval:raise PermissionError('Explicit bundle-scoped approval required before --execute')
 report=prepare(args.out,config)
 if args.execute:
  try:print(dumps(execute(args.out,config,args.approval)))
  except Exception:
   ledger=args.out/'execution/cumulative-ledger-after.json'
   if ledger.exists():v=load(ledger);v.update(closed=True,remaining_reserved_USD_VAT=0,status='STOPPED_NO_RETRY');save(ledger,v)
   raise
 else:print(dumps(report))
if __name__=='__main__':main()
