"""Benzocaine-only factual tables and typed scientific/source guards. No network."""
import copy, hashlib, json, re

ROUTES=('route-01','route-02','route-05')
CELL_FIELDS={'ADV':'장점','LIMIT':'한계','PRIORITY':'실험 우선순위와 근거','CHECK':'추가 확인 사항'}

def transpose(record,table):
    """Keep lossless route rows; show four narrow columns for a readable page."""
    rows=[{'비교 항목':field,**{r['경로']:r[field] for r in table['rows']}} for field in table['columns'] if field!='경로']
    shown=record('display','S06',list(rows[0]),rows,[])
    table['markdown']=shown['markdown'];table['markdown_SHA256']=shown['markdown_SHA256']
    table['body_row_count']=len(rows);table['body_columns']=list(rows[0])
    return table

def decision_items():
    return [{'id':f'DEC_{route[-2:]}_{field}',
             'question':f'지정 경로 {route}의 {title}만 근거에 맞춰 간결하게 해석한다. 수치와 구조·원자 표시는 코드 표에 맡긴다. 다른 경로의 반응 유형을 이 경로에 부여하지 않는다.',
             'required_cites':['18','D16'] if route=='route-01' else ['D16'] if route=='route-02' else ['22','D16'],
             'route_scope':route} for route in ROUTES for field,title in CELL_FIELDS.items()]

def fact_comparison(units,record):
    d={k:v['data'] for k,v in units.items()};steps=d['routes_and_steps']['steps']
    rows=[]
    for route in ROUTES:
        selected=[s for s in steps if s['route_id']==route]
        precursors=[]
        for s in selected:
            for smiles in s['precursor_smiles']:
                if smiles not in precursors:precursors.append(smiles)
        names={x['recorded_smiles']:x['material_name'] for x in d['mapping']['atoms_and_components']}
        literature=d['primary_literature'] if route=='route-01' else []
        rows.append({'경로':route,'출발물질':' / '.join(names.get(x,x) for x in precursors),
          '단계 수':len(selected),'단계별 예측 수율 (%)':' / '.join(f"{float(s['yield_record']['yield_percent']):.2f}" for s in selected),
          '문헌 수율':'; '.join('–'.join(str(x) for x in r['stored_numeric_yield_percent_range'])+'%' if 'stored_numeric_yield_percent_range' in r else r['yield']['reported'] for r in literature) or '미확인',
          '문헌 수율 정의':'; '.join(r['yield']['basis'] for r in literature) or '미확인',
          '문헌 조건':'; '.join(r['key']+': '+r['catalyst']+'; '+r['solvent']+'; '+r['temperature']+'; '+r['pressure']+'; '+r['time'] for r in literature) if literature else
             f"McMaster: {d['mcmaster_procedure']['ethanol_percent']}% ethanol {d['mcmaster_procedure']['ethanol_volume_ml']} mL; H2SO4 {d['mcmaster_procedure']['concentrated_H2SO4_volume_ml']} mL; reflux {d['mcmaster_procedure']['reflux_minutes']} min" if route=='route-05' else '미확인',
          '조건 후보':'T_PARROT (model candidates; not experimentally validated)',
          '문헌 대응':'OrgSyn; US3037046A Example IV' if route=='route-01' else 'McMaster: step-02 only; supply step unvalidated' if route=='route-05' else 'Exact ethyl-ester deprotection experimental record not found within supplied review'})
    return transpose(record,record('T_COMPARISON_FACTS','S06',list(rows[0]),rows,['D1','D16','18','19','22']))

def mapping_table(units,record):
    d=units['mapping']['data'];elements={}
    for row in d['atoms_and_components']:
        if row['side']!='reactant':continue
        for symbol,index in re.findall(r'\[([A-Z][a-z]?|[cnosp])[^\]]*?:(\d+)\]',row['mapped_smiles']):
            elements[(row['route_id'],row.get('step_id'),index)]=symbol.upper() if len(symbol)==1 else symbol
    rows=[]
    for row in d['bond_differences']:
        r=copy.deepcopy(row)
        for suffix in ['a','b']:
            idx=r['atom_map_'+suffix];symbol=elements[(r['route_id'],r.get('step_id'),idx)]
            r['atom_label_'+suffix]=symbol+idx
        rows.append(r)
    cols=['route_id','step_id','atom_label_a','atom_label_b','bond_order_before','bond_order_after','comparison_class']
    return record('T_MAPPING','S01',cols,rows,['D13'])

def semantic_issues(section,items,captions,contract):
    """Specific source contradictions, independent of strict format checks.

    These guards reject known errors; they never certify unrestricted scientific
    meaning. Mandatory independent source review remains in force.
    """
    issues=[]
    def add(key,code,detail):issues.append({'item':key,'code':code,'detail':detail})
    for key,raw in {**items,**{'caption/'+k:v for k,v in captions.items()}}.items():
        text=raw
        if key=='Y_INPUT':
            for sentence in re.split(r'(?<=[.!?])\s+',raw):
                labels=re.findall(r'(?<![A-Za-z0-9_])(max_seq_length|num_train_epochs|evaluate_during_training)(?![A-Za-z0-9_])',sentence)
                markers=list(re.finditer(r'\[fact:\s*([^\]]+)\]',sentence))
                if len(labels)==len(markers) and labels:
                    for label,marker in zip(labels,markers):
                        try:ref,f=contract.allowed(section,marker[1].strip())
                        except ValueError:continue
                        field=f['pointer'].rsplit('/',1)[-1]
                        m=re.fullmatch(r'/rows/(\d+)/value',f['pointer'])
                        if f['source']=='table.T_MODEL' and m:field=contract.sources[f['source']]['rows'][int(m[1])]['field'].rsplit('.',1)[-1]
                        field={'saved_epochs':'num_train_epochs','current_default_epochs':'num_train_epochs'}.get(field,field)
                        if field!=label:add(key,'SETTING_REFERENCE_FIELD_MISMATCH',label+' refers to '+field)
        if key.startswith('H_'):
            for marker in re.finditer(r'\[fact:\s*([^\]]+)\]',raw):
                if 'assistant_bytes' in marker[1] or 'request_assistant_context_bytes' in marker[1]:
                    prefix=raw[max(0,marker.start()-50):marker.start()]
                    if re.search(r'(?:출력|응답)(?:은|이|의\s*크기는)?\s*$',prefix):add(key,'HARNESS_REQUEST_AS_RESPONSE_SIZE','Request assistant context is not generated response content')
        for marker in list(re.finditer(r'\[fact:\s*([^\]]+)\]',raw)):
            try:ref,f=contract.allowed(section,marker[1].strip())
            except ValueError:continue
            route=next((s['route_id'] for s in contract.sources['routes_and_steps']['steps'] if s['reaction_smiles']==f['raw']),None)
            value=route if route else str(f['display'])
            text=text.replace(marker[0],value)
        if re.search(r'사용자.{0,12}(?:지정|선정)|작성\s*지시|동기를\s*생성|개인적?\s*(?:사유|동기).{0,14}(?:아니라|포함하지)',text):
            add(key,'INTERNAL_AUTHORING_INSTRUCTION','Authoring process must not appear as report prose')
        # Token identity is checked against the recorded route-specific mapping.
        if key=='MAPPING':
            for route,pattern in [('route-01',r'\[N\+:10\]\(=\[O:13\]\)\[O-:14\]'),('route-02',r'\[NH:10\]\[C:13\]\(\[CH3:14\]\)=\[O:15\]')]:
                for sentence in re.split(r'(?<=[.!?])\s+',text):
                    if route not in sentence:continue
                    wrong=['N13','N14'] if route=='route-01' else ['C15']
                    if any(re.search(r'(?<!\w)'+x+r'(?!\d)',sentence) for x in wrong):add(key,'ATOM_ELEMENT_ID_MISMATCH',route)
            if re.search(r'N10과\s*N13|N10과\s*N14|C13[–-]C15',text):add(key,'ATOM_ELEMENT_ID_MISMATCH','O13/O14/O15 labels in recorded structures')
        # Known association error: route02 is a deprotection, not nitro reduction.
        for sentence in re.split(r'(?<=[.!?])\s+',text):
            if 'route-02' in sentence and re.search(r'(?:nitro|니트로).{0,12}환원',sentence,re.I) and '탈보호' not in sentence:
                if not re.search(r'환원.{0,10}(?:아니|구분|달리)|(?:아닌|아니라).{0,8}탈보호',sentence):
                    add(key,'ROUTE02_REACTION_CLASS_MISMATCH','Stored route02 has N-acetyl deprotection and preserved ethyl ester')
        if key.startswith('DEC_02_') and re.search(r'(?:니트로|nitro).{0,10}환원',text,re.I) and not re.search(r'아니|달리|구분',text):add(key,'ROUTE02_SCOPE_CONFLICT','This cell is only for route02')
        if key=='Y_INPUT' and all(not s['yield_record']['input_truncated'] for s in contract.sources['routes_and_steps']['steps']):
            if re.search(r'잘렸|잘렸다|절단되었|truncated\s*=\s*true',text,re.I):add(key,'TRUNCATION_FLAG_CONTRADICTION','All recorded inputs have input_truncated=false')
        if key.startswith('H_'):
            for sentence in re.split(r'(?<=[.!?])\s+',text):
                if re.search(r'\bPi\b',sentence,re.I) and re.search(r'assistant\s*응답.{0,25}없|어시스턴트\s*(?:출력|응답).{0,25}없|응답\s*자체가.{0,12}없',sentence,re.I):
                    add(key,'HARNESS_RESPONSE_EXISTENCE_CONTRADICTION','Pi actual response content exists; missing assistant input role is different')
        if key=='A_MOPAC' and re.search(r'단일점\s*MS|single.point\s*MS',text,re.I):add(key,'MOPAC_METHOD_MISIDENTIFIED','Recorded geometry optimization; MS is not the single-point keyword')
        if key=='A_EPI' and re.search(r'(?:개별\s*EPI\s*요청.{0,30}(?:문제|실패)|당시\s*EPI\s*요청\s*처리가\s*정상\s*상태가\s*아니)',text):add(key,'GLOBAL_HEALTH_OVERINTERPRETATION','Global health flag is not per-request failure evidence')
        if key=='Y_METHOD':
            for m in re.finditer(r'백분위.{0,12}(?:복원|역정규화)',text):
                if not re.search(r'아니|구별|다르',text[max(0,m.start()-10):m.end()+15]):add(key,'PERCENTILE_PERCENT_CONFUSION','Recorded inverse scale is percent yield, not percentile')
        if key=='A_PHASE' and '3 atm' in contract.sources['primary_literature'][0]['pressure']:
            for sentence in re.split(r'(?<=[.!?])\s+',text):
                if re.search(r'L1|OrgSyn',sentence) and re.search(r'온도와\s*압력을\s*수치로\s*주지\s*않',sentence) and not re.search(r'본문|도해|diagram',sentence,re.I):add(key,'LITERATURE_PRESSURE_SCOPE_MISMATCH','Diagram pressure and absence of prose pressure are different scopes')
        for name in ['SynthEx','ASKCOS','DRFP']:
            for m in re.finditer(re.escape(name)+r'[^.!?]{0,35}(?:실행했다|실행하였다|추론했다|예측했다)',text,re.I):
                if not re.search(r'미실행|않|아니|없',m[0]):add(key,'MODEL_EXECUTION_STATE_CONTRADICTION',name+' has no actual execution evidence')
    return issues

def render_decisions(results,section,contract,record):
    rows=[];ledger=[]
    for route in ROUTES:
        row={'경로':route}
        for field,title in CELL_FIELDS.items():
            key=f'DEC_{route[-2:]}_{field}'
            raw=results['S06']['items'][key]
            value,trace=contract.expand(section,raw,'S06/table/'+key);ledger+=trace
            row[title]=value
        rows.append(row)
    return transpose(record,record('T_DECISION','S06',list(rows[0]),rows,[])),ledger

def normalize_surface(section,text,contract):
    """Only verified identity labels -> references; never replace scientific claims.

    Exact recognized names, recorded route IDs and method/model labels may be
    emitted by Solar as literal text. Resolve those from the bounded registry;
    numeric quantities, atom labels and structures remain strict.
    """
    catalog=contract.request_catalog(section);choices={}
    for alias in catalog:
        _,f=contract.allowed(section,alias)
        key=f['pointer'].rsplit('/',1)[-1]
        if f['kind']=='identity' or key in ['route_id','model','method','run','formula','rdkit_formula']:
            value=str(f['display'])
            if len(value)>=3 and '\n' not in value:
                choices.setdefault(value.casefold(),(value,alias,key in ['formula','rdkit_formula']))
    choices.update({str(contract.sources['target'][k]).casefold():(str(contract.sources['target'][k]),a,False) for k,a in [('name_ko','target_name'),('name','target_name_en')]})
    events=[]
    pieces=re.split(r'(\[fact:[^\]]+\]|\[cite:[^\]]+\])',text)
    for i,part in enumerate(pieces):
        if part.startswith(('[fact:','[cite:')):continue
        if 'checkpoint_eval' in section['source_units']:
            part,n=re.subn(r'(?<![A-Za-z0-9_])R2(?![A-Za-z0-9_])','R²',part,flags=re.I)
            if n:events.append({'operation':'recorded_metric_label_typography','from':'R2','to':'R²','count':n})
        for _,(value,alias,case_sensitive) in sorted(choices.items(),key=lambda x:len(x[1][0]),reverse=True):
            pattern=r'(?<![A-Za-z0-9_])'+re.escape(value)+r'(?![A-Za-z0-9_])'
            part,n=re.subn(pattern,lambda m:'[fact: '+alias+']',part,flags=0 if case_sensitive else re.I)
            if n:events.append({'operation':'verified_identity_reference','literal':value,'alias':alias,'count':n})
        pieces[i]=part
    normalized=''.join(pieces)
    def duplicate(m):
        try:
            _,a=contract.allowed(section,m[1].strip());_,b=contract.allowed(section,m[2].strip())
        except ValueError:return m[0]
        if a['raw']==b['raw']:
            events.append({'operation':'identical_reference_deduplication','first':m[1],'second':m[2]})
            return '[fact: '+m[1].strip()+']'
        return m[0]
    normalized=re.sub(r'\[fact:\s*([^\]]+)\]\s*\[fact:\s*([^\]]+)\]',duplicate,normalized)
    return normalized,events
