"""Code-owned facts/layout. No network, manuscript repair, or scientific inference."""
from collections import Counter
from decimal import Decimal,InvalidOperation
import hashlib,json,re

VERSION='linkage-v4'
FACT=re.compile(r'\[fact:\s*([^\]\n]+)\]')
ITEM=re.compile(r'^\[\[item:([^\]\n]+)\]\][ \t]*\n(.*?)^\[\[/item\]\][ \t]*$',re.M|re.S)
CAPTION=re.compile(r'^\[caption:\s*([^\]\n]+)\][ \t]*\n(.*?)^\[/caption\][ \t]*$',re.M|re.S)
LEGACY_CAPTION=re.compile(r'^\[figure:\s*([^\]\n]+)\][ \t]*\n[ \t]*\n?캡션:[ \t]*([^\n]+)',re.M)
NAME_KEYS={'name','name_ko','identity','material_name','species','species_id','substrate','product','starting_material','chemical_form','method','environment','unit','energy_unit','atoms_visualizer_names','atom_ids','measurement_id','visualizer_version','conformer_index','route_id','step_id','formula','rdkit_formula','smiles','pubchem_smiles','recorded_smiles','mapped_smiles','reaction_smiles','forward_mapped_reaction_smiles','catalyst','solvent','temperature','pressure','time','melting_point','reported','순물질','온도','압력','시간','조성','대상 구분','별도 문헌/기존외부비교 °C','비교 항목','필드','입력값'}
def pointer_escape(value):return str(value).replace('~','~0').replace('/','~1')

# Atomic element symbols are typed labels from the stored charge records.
NAME_KEYS.add('element')
def scalar_number(value):
 if isinstance(value,bool) or value is None:return None
 if isinstance(value,(int,float)):return Decimal(str(value))
 if isinstance(value,str) and re.fullmatch(r'[-+−]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?',value.strip()):return Decimal(value.replace('−','-'))
 return None
def sha_text(value):return hashlib.sha256(value.encode()).hexdigest()
def clean(value):return re.sub(r'<!--.*?-->','',value,flags=re.S)

def harness_record(source,path,value):
 """Allow only typed harness metadata, never arbitrary old narrative fields."""
 if not isinstance(value,str) or '\n' in value:return False
 if source=='table.T_HARNESS' and re.fullmatch(r'/rows/\d+/(run|model|reasoning_effort|roles|containers)',path):
  key=path.rsplit('/',1)[1]
  rules={'run':r'(opencode|pi)-trial-\d+','model':r'solar-pro-?4-\d+','reasoning_effort':r'none|low|medium|high','roles':r'(system|user|assistant)(,(system|user|assistant))*','containers':r'(str|list)(,(str|list))*'}
  return re.fullmatch(rules[key],value) is not None
 if source=='bonus_harness' and path in ['/identity-and-settings/historical_skill_sha256','/identity-and-settings/bundle_sha256']:
  return re.fullmatch(r'[0-9a-fA-F]{64}',value) is not None
 if source=='bonus_harness' and path=='/identity-and-settings/historical_version':
  return len(value)<=180 and re.match(r'^\d{4}-\d{2}-\d{2} trial-\d+',value) is not None
 return False

class Contract:
 def __init__(self,config,units,registry,figures,tables):
  self.config=config;self.units=units;self.registry=registry;self.figures={f['figure_id']:f for f in figures};self.tables=tables;self.facts={}
  self.sources={k:v['data'] for k,v in units.items()}
  self.sources.update({'table.'+k:{'rows':v['rows']} for k,v in tables.items()})
  self.aliases={'target_name':'target#/name_ko','target_name_en':'target#/name','target_smiles':'target#/smiles','target_formula':'target#/formula','target_cid':'target#/pubchem_cid'}
  for key,data in self.sources.items():self._walk(key,data,'',None)
  self._derived()
  for i,s in enumerate(self.sources['routes_and_steps']['steps']):
   suffix=s['route_id'].replace('-','_')+'_'+s['step_id'].replace('-','_')
   self.aliases['yield_'+suffix]='routes_and_steps#/steps/'+str(i)+'/yield_record/yield_percent'
   self.aliases['reaction_'+suffix]='routes_and_steps#/steps/'+str(i)+'/reaction_smiles'
  for k in self.facts:
   if k.startswith('derived#/'):self.aliases[k.split('/',1)[1]]=k
  self.literal_names=set()
  for key in ['name','name_ko']:
   self.literal_names.add(self.sources['target'][key])
  for row in self.sources.get('token_identity',[]):
   name=row['identity'].split(' (',1)[0].split(' /',1)[0]
   if len(name)>3:self.literal_names.add(name)
  self.smiles=set()
  for f in self.facts.values():
   if f['kind']=='structure':self.smiles.add(str(f['raw']))
  # Preserve descriptive aliases; add compact typed source keys where needed.
  for ref,fact in sorted(self.facts.items()):
   key=fact['pointer'].rsplit('/',1)[-1]
   if fact['kind']=='identity' or key in {'route_id','step_id','formula','rdkit_formula','atoms_visualizer_names','measurement_id','element','method','model','run','roles','containers','max_seq_length','num_train_epochs','evaluate_during_training'}:
    alias='F'+hashlib.sha256(ref.encode()).hexdigest()[:12]
    self.aliases[alias]=ref
  self._validate_layout()

 def _cites(self,source):
  if source.startswith('table.'):return list(self.tables[source[6:]]['cites'])
  if source=='target':return ['1']
  return [k for k,v in self.registry.items() if source in v.get('source_unit_ids',[])]

 def _walk(self,source,value,path,parent):
  if isinstance(value,dict):
   for k,v in value.items():self._walk(source,v,path+'/'+pointer_escape(k),value)
   return
  if isinstance(value,list):
   for i,v in enumerate(value):self._walk(source,v,path+'/'+str(i),value)
   return
  key=path.rsplit('/',1)[-1].replace('~1','/').replace('~0','~');number=scalar_number(value)
  if number is not None:kind='number';display=str(value)
  elif value is None:kind='missing';display='미제공'
  elif isinstance(value,bool):kind='boolean';display=str(value).lower()
  elif harness_record(source,path,value):kind='record';display=value
  elif isinstance(value,str) and ('smiles' in key or key in ['catalyst1','solvent1','solvent2','reagent1','reagent2'] or isinstance(parent,dict) and parent.get('필드')=='SMILES'):kind='structure';display=value or '모델 출력 공란'
  elif isinstance(value,str) and key in NAME_KEYS and len(value)<=180 and '\n' not in value and len(value.split())<=20:kind='identity' if key in ['name','name_ko','identity','material_name','species','species_id','순물질','substrate','product'] else 'record';display=value or '모델 출력 공란'
  else:return
  if number is not None:
   precision={'yield_percent':2,'raw_value':8,'sequence_score':4}.get(key)
   if precision is not None:display=f'{number:.{precision}f}'
  unit=next((str(parent[k]) for k in ['unit','energy_unit','units'] if isinstance(parent,dict) and parent.get(k)),None)
  if 'celsius' in key or '°C' in key:unit='°C'
  if key=='net_atomic_charge_e':unit='e'
  if number is not None:
   if key.endswith('_ml'):unit='mL'
   elif key.endswith('_minutes'):unit='min'
   elif 'percent' in path:unit='%'
   elif key.endswith('_kcal_mol'):unit='kcal/mol'
  self.facts[source+'#'+path]={'source':source,'pointer':path,'raw':value,'display':display,'kind':kind,'unit':unit,'cites':self._cites(source),'source_value_SHA256':sha_text(json.dumps(value,ensure_ascii=False,sort_keys=True))}

 def _derived(self):
  props=self.sources['bonus_epi']['properties'];b=next((i,r) for i,r in enumerate(props) if r['순물질'].lower()=='benzocaine');index,row=b
  match=re.match(r'MP(\d+(?:\.\d+)?)–(\d+(?:\.\d+)?) \(L1\)',row['별도 문헌/기존외부비교 °C'])
  if not match:raise ValueError('Derived MP comparison has no unambiguous literature interval')
  low,high=map(Decimal,match.groups());estimate=Decimal(row['MP추정 °C'])
  primary=self.sources['primary_literature'][0]['yield']['melting_point']
  if [Decimal(x) for x in re.findall(r'\d+(?:\.\d+)?',primary)]!=[low,high]:raise ValueError('MP interval sources conflict')
  records={'benzocaine_mp_estimate':estimate,'benzocaine_mp_literature_low':low,'benzocaine_mp_literature_high':high,'benzocaine_mp_error_low':low-estimate,'benzocaine_mp_error_high':high-estimate,'benzocaine_mp_error_midpoint':(low+high)/2-estimate}
  for key,v in records.items():
   self.facts['derived#/'+key]={'source':'derived','pointer':'/'+key,'raw':str(v),'display':format(v,'f'),'kind':'number','unit':'°C','cites':['B_E','18'],'operands':['bonus_epi#/properties/'+str(index)+'/MP추정 °C','bonus_epi#/properties/'+str(index)+'/별도 문헌~1기존외부비교 °C','primary_literature#/0/yield/melting_point'],'formula':'literature minus MPBPWIN estimate' if 'error' in key else 'verified operand','source_value_SHA256':sha_text(str(v))}

 def allowed(self,section,ref):
  ref=self.aliases.get(ref,ref);fact=self.facts.get(ref)
  if fact is None:raise ValueError('UNKNOWN_FACT: '+ref)
  allowed=set(section['source_units'])|{'target'}|{'table.'+x for x in section['tables']}
  if fact['source']=='derived' and 'bonus_epi' in allowed:return ref,fact
  if fact['source'] not in allowed:raise ValueError('FOREIGN_FACT: '+ref)
  return ref,fact

 def request_catalog(self,section):
  out={}
  for alias,ref in self.aliases.items():
   try:_,f=self.allowed(section,ref)
   except ValueError:continue
   out[alias]={'meaning':f['source']+f['pointer'],'value':f['display'],'unit':f['unit']}
  return out

 def reference_catalog(self,section):
  """Give exact eligible pointers, including typed metadata, instead of guessed paths."""
  out={}
  for ref in self.facts:
   try:_,fact=self.allowed(section,ref)
   except ValueError:continue
   out[ref]={'value':fact['display'],'unit':fact['unit']}
  return out

 def _validate_layout(self):
  seen_tables=[];seen_figures=[]
  for section in self.config['sections']:
   ids={x['id'] for x in section['items']};plan=section['layout_plan']
   for e in plan:
    if e['after_item'] not in ids:raise ValueError('Invalid code-owned layout anchor')
    if e['type']=='table':
     if e['id'] not in section['tables'] or self.tables[e['id']]['owner']!=section['id']:raise ValueError('Wrong table layout owner')
     seen_tables.append(e['id'])
    elif e['type']=='figure':
     if e['id'] not in section['figures']:raise ValueError('Wrong figure layout owner')
     seen_figures.append(e['id'])
    else:raise ValueError('Unknown layout type')
  if Counter(seen_tables)!=Counter(self.tables.keys()):raise ValueError('Layout must place every table exactly once')
  if Counter(seen_figures)!=Counter(self.figures.keys()):raise ValueError('Layout must place every figure exactly once')

 def audit_literals(self,section,text):
  errors=[];uses=[]
  if self.config.get('authoring_protocol') in {'short-facts-v3','linkage-v4'}:
   for m in FACT.finditer(text):
    if m[1].strip() not in self.request_catalog(section):errors.append('UNLISTED_SHORT_ALIAS: '+m[1].strip())
  if re.search(r'`[^`\n]*\[fact:',text):errors.append('WRAPPED_FACT_REFERENCE: code formats facts; do not add inline code delimiters')
  for m in FACT.finditer(text):
   try:
    ref,f=self.allowed(section,m[1].strip());uses.append({'ref':ref,'source':f['source'],'pointer':f['pointer'],'display':f['display'],'unit':f['unit'],'start':m.start(),'end':m.end()})
   except ValueError as e:errors.append(str(e))
  residue=FACT.sub('',text)
  residue=re.sub(r'\[cite:\s*[^\]]+\]','',residue)
  residue=re.sub(r'^\[\[/?(?:item:)?[^\]\n]*\]\][ \t]*$','',residue,flags=re.M)
  residue=re.sub(r'^\[(?:/?caption|figure|table):?[^\]\n]*\][ \t]*$','',residue,flags=re.M)
  for name in self.literal_names:
   if re.search(re.escape(name),residue,re.I):errors.append('LITERAL_MATERIAL_NAME: use a fact reference for '+name)
  if re.search(r'\d',residue):errors.append('LITERAL_NUMBER: values/atom IDs/route IDs/versions must use fact references')
  if re.search(r'°C|℃|Å|kcal/mol|psig|%',residue):errors.append('LITERAL_UNIT: recorded physical units are inserted by code')
  for structure in sorted(self.smiles,key=len,reverse=True):
   if len(structure)>=2 and structure!='모델 출력 공란' and re.search(r'(?<![A-Za-z0-9])'+re.escape(structure)+r'(?![A-Za-z0-9])',residue):errors.append('LITERAL_STRUCTURE: '+structure)
  grammar=r'(?<!\w)(?:\[[A-Za-z][^\]\s]*\]|Cl|Br|[BCNOPSFIbcnops]|\d|[()=#@+\\/.:\-]){2,}(?!\w)'
  for m in re.finditer(grammar,residue):
   token=m[0]
   if token in {'BP','MP','No','In','As','I','P','C','N','O','S','C=O'}:continue
   if any(c in token for c in '=()[]') or (re.search(r'[A-Z]',token) and re.search(r'[BCNOPSFI]',token) and not token.isdigit()):errors.append('RAW_STRUCTURE_TOKEN: '+token)
  if re.search(r'\[fact:',residue):errors.append('MALFORMED_FACT_REFERENCE')
  return sorted(set(errors)),uses

 def validate(self,section,text):
  errors=[];fragments={};spans=[]
  for tag in section['fragments']:
   matches=list(re.finditer(r'\[\[BEGIN:'+re.escape(tag)+r'\]\](.*?)\[\[END:'+re.escape(tag)+r'\]\]',text,re.S))
   if len(matches)!=1:errors.append('Expected one fragment '+tag)
   else:fragments[tag]=matches[0][1].strip();spans.append(matches[0].span())
  outside=text
  for a,b in sorted(spans,reverse=True):outside=outside[:a]+outside[b:]
  if outside.strip():errors.append('Output outside owned fragments')
  items={};captions={};uses=[]
  body='\n\n'.join(fragments.values());visible=clean(body)
  matches=list(ITEM.finditer(visible));counts=Counter(m[1] for m in matches)
  if counts!=Counter(x['id'] for x in section['items']):errors.append('Missing, duplicate or foreign required item IDs')
  for m in matches:items[m[1]]=m[2].strip()
  for item in section['items']:
   prose=items.get(item['id'],'')
   for cite in item.get('required_cites',[]):
    if not re.search(r'\[cite:\s*'+re.escape(cite)+r'\]',prose):errors.append('Missing item-specific citation '+item['id']+':'+cite)
   explanatory=re.sub(r'\[(?:fact|cite):[^\]]+\]','',prose)
   explanatory=LEGACY_CAPTION.sub('',explanatory);explanatory=CAPTION.sub('',explanatory)
   if len(re.sub(r'[\W\d_]','',explanatory))<20:errors.append('No explanatory body in '+item['id'])
  for tag,expected in section.get('fragment_item_ownership',{}).items():
   if Counter(m[1] for m in ITEM.finditer(fragments.get(tag,'')))!=Counter(expected):errors.append('Item in wrong fragment '+tag)
  capmatches=list(CAPTION.finditer(visible))+list(LEGACY_CAPTION.finditer(visible))
  if Counter(m[1].strip() for m in capmatches)!=Counter(section['figures']):errors.append('Missing, duplicate or foreign Solar caption IDs')
  for m in capmatches:
   captions[m[1].strip()]=m[2].strip()
   if len(re.sub(r'\[(?:fact|cite):[^\]]+\]','',m[2]).strip())<10:errors.append('Empty Solar caption '+m[1])
  # Code places all tables; absence of old table markers is never an error.
  markerids=re.findall(r'^\[table:\s*([^\]]+)\][ \t]*$',visible,re.M)
  if any(k not in section['tables'] for k in markerids) or any(n>1 for n in Counter(markerids).values()):errors.append('Foreign/duplicate legacy table marker')
  if re.search(r'^\s*\||!\[|<img',visible,re.M):errors.append('MODEL_REWROTE_CODE_OWNED_TABLE_OR_IMAGE')
  residue=visible
  for m in sorted(matches+capmatches,key=lambda m:m.start(),reverse=True):
   # Captions nested in an item are consumed together with that item.
   if any(a.start()<=m.start() and a.end()>=m.end() and a is not m for a in matches):continue
   residue=residue[:m.start()]+residue[m.end():]
  residue=re.sub(r'^\[table:[^\]]+\][ \t]*$','',residue,flags=re.M)
  if residue.strip():errors.append('UNOWNED_PROSE: every scientific paragraph must belong to an item or caption')
  cites=re.findall(r'\[cite:\s*([^\]\n]+)\]',visible)
  if set(cites)-set(section['allowed_citations']):errors.append('Unknown/foreign citation ID')
  if re.search(r'^#{1,6}\s*참고문헌',visible,re.M):errors.append('Model rewrote code-owned bibliography')
  literal_errors,uses=self.audit_literals(section,visible);errors+=literal_errors
  return {'structural_pass':not errors,'errors':sorted(set(errors)),'review_flags':[],
          'semantic_status':'PENDING_INDEPENDENT_REVIEW','fragments':fragments,'items':items,'captions':captions,
          'fact_uses':uses,'cited_IDs':sorted(set(cites)),'table_placement':'CODE_OWNED','contract_version':VERSION,
          'raw_response_text_SHA256':sha_text(text)}

 def expand(self,section,text,label):
  errors,_=self.audit_literals(section,text)
  if errors:raise ValueError('Unvalidated text must not be repaired: '+json.dumps(errors,ensure_ascii=False))
  record=[]
  def replace(m):
   ref,f=self.allowed(section,m[1].strip());value=f['display']
   if f['kind']=='number' and f['unit']:
    unit={'angstrom':'Å','degrees':'°','celsius':'°C'}.get(f['unit'],f['unit']);value+=('' if unit in ['%','°'] else ' ')+unit
   if f['kind']=='structure':value='`'+value+'`'
   else:value=value.replace('|','\\|')
   record.append({'location':label,'ref':ref,'source':f['source'],'pointer':f['pointer'],'rendered':value,'raw_start':m.start(),'raw_end':m.end(),'source_value_SHA256':f['source_value_SHA256']})
   return value
  return FACT.sub(replace,text),record

 def assemble(self,results):
  if set(results)!={s['id'] for s in self.config['sections']}:raise ValueError('Missing section results')
  if any(not r['structural_pass'] for r in results.values()):raise ValueError('A failed scientific response cannot be assembled')
  sections={s['id']:s for s in self.config['sections']};fragments={};allcites=set();seen_t=Counter();seen_f=Counter();insertions=[];events=[];paragraphs={}
  for s in self.config['sections']:
   r=results[s['id']]
   for tag in s['fragments']:
    item_ids=s.get('fragment_item_ownership',{}).get(tag,[i['id'] for i in s['items']]);parts=[]
    for item in item_ids:
     raw=r['items'][item]
     if item in s.get('table_only_items',[]):continue
     # Only control syntax is removed. Literal wrong values are rejected before this step.
     prose=CAPTION.sub('',raw);prose=LEGACY_CAPTION.sub('',prose);prose=re.sub(r'^\[table:[^\]]+\][ \t]*$','',prose,flags=re.M).strip()
     for para in clean(prose).split('\n\n'):
      key=re.sub(r'\s+','',para)
      if len(key)>50 and key in paragraphs and paragraphs[key]!=s['id']:raise ValueError('Duplicate prose across sections')
      paragraphs[key]=s['id']
     rendered,ledger=self.expand(s,prose,s['id']+'/'+item)
     body_start=len(parts)
     if item in self.config.get('display_titles',{}):parts.append('### '+self.config['display_titles'][item])
     parts.append(rendered);insertions+=ledger
     for entry in s['layout_plan']:
      if entry['after_item']!=item:continue
      ident=entry['id'];events.append({'section':s['id'],'after_item':item,**entry})
      if entry['type']=='table':
       t=self.tables[ident];addition=['### '+entry['title'],t['markdown'],' '.join('[cite: '+c+']' for c in t['cites'])]
       if entry.get('position')=='before':parts[body_start:body_start]=addition;body_start+=len(addition)
       else:parts+=addition
       allcites.update(t['cites']);seen_t[ident]+=1
      else:
       f=self.figures[ident];caption,ledger=self.expand(s,r['captions'][ident],s['id']+'/caption/'+ident);insertions+=ledger
       parts+=['!['+ident+']('+f['asset_path']+')',caption];seen_f[ident]+=1
    fragments[tag]='\n\n'.join(parts)
  if seen_t!=Counter(self.tables.keys()) or seen_f!=Counter(self.figures.keys()):raise ValueError('Code layout lost/duplicated an owned asset')
  output='\n\n'.join(fragments[tag] for tag in self.config['assembly_order'])
  allcites.update(re.findall(r'\[cite:\s*([^\]]+)\]',output))
  output=re.sub(r'\[cite:\s*([^\]]+)\]',lambda m:'['+m[1]+'](#ref-'+m[1]+')',output)
  allcites.update(self.config.get('required_reference_ids',[]))
  mapping=self.config.get('reference_number_map',{})
  if mapping:
   if set(allcites)-set(mapping):raise ValueError('Unmapped citation identifier')
   if len(set(mapping.values()))!=len(mapping):raise ValueError('Duplicate reference display number')
   keys=sorted(mapping,key=len,reverse=True)
   pattern=r'\[('+('|'.join(map(re.escape,keys)))+r')\]\(#ref-\1\)'
   output=re.sub(pattern,lambda m:'['+mapping[m[1]]+'](#ref-'+mapping[m[1]]+')',output)
  output+='\n\n## 참고문헌\n\n'
  for key in sorted(allcites,key=lambda k:int(mapping[k]) if mapping else (not k.isdigit(),int(k) if k.isdigit() else k)):
   ref=self.registry[key];number=mapping.get(key,key)
   output+='<a id="ref-'+number+'"></a>\n\n- ['+number+'] '+ref['title']+(' [원문]('+ref['url']+')' if ref.get('url','').startswith('http') else '')+' [근거 대응](provenance/source-index.md#ref-'+key+')\n\n'
  return output,{'figures':dict(seen_f),'tables':dict(seen_t),'fragments':list(fragments),'layout_events':events,'fact_insertions':insertions,'scientific_prose_rewritten':False,'literal_scientific_values_repaired':False,'semantic_status':'PENDING_INDEPENDENT_REVIEW','contract_version':VERSION}
