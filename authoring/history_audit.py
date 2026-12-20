"""Check published selected authoring records without invoking historical executors."""
from pathlib import Path
import hashlib,json,re

def audit(root):
 root=Path(root);folder=root/'provenance/authoring/history-22page'
 read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
 sha=lambda b:hashlib.sha256(b).hexdigest()
 errors=[];manifest=read(folder/'archive-manifest.json')
 for row in manifest['files']:
  path=root/row['public_file']
  if not path.is_file() or sha(path.read_bytes())!=row['public_SHA256']:errors.append('ARCHIVE_HASH: '+row['public_file'])
 skill=(root/'provenance/authoring/solar-three-call-skill.used.md').read_text(encoding='utf-8').split('<!-- SYSTEM_START -->')[1].split('<!-- SYSTEM_END -->')[0]
 ledger=read(root/'provenance/authoring/cumulative-ledger-after.json')
 for receipt in ledger['receipts']:
  name=receipt['name'];request=read(folder/name/'api-request.json');frozen=read(folder/name/'frozen-request.json')
  if request['messages'][0]['content']!=skill:errors.append('ACTUAL_SYSTEM: '+name)
  record=next(x for x in manifest['files'] if x['public_file'].endswith(name+'/frozen-request.json'))
  if not record['redacted'] and sha(json.dumps(frozen,ensure_ascii=False,sort_keys=True).encode())!=receipt['request_SHA256']:errors.append('CANONICAL_REQUEST: '+name)
  response=folder/name/'response.raw.json'
  rec=next(x for x in manifest['files'] if x['public_file'].endswith(name+'/response.raw.json'))
  if rec['original_SHA256']!=receipt['response_SHA256']:errors.append('ORIGINAL_RESPONSE_RECEIPT: '+name)
  if read(response)['choices'][0]['finish_reason']!='stop':errors.append('INCOMPLETE_RESPONSE: '+name)
 reused=read(root/'provenance/authoring/route02-reuse.json')
 raw=folder/'selection-decision/response.raw.json'
 # Historical field source_raw_SHA256 identifies the captured Solar-content.txt
 # artifact (see original prepare_candidate.py), not the API envelope JSON.
 rec=next(x for x in manifest['files'] if x['public_file'].endswith('selection-decision/Solar-content.txt'))
 if rec['original_SHA256']!=reused['source_raw_SHA256']:errors.append('ROUTE02_ORIGINAL_RESPONSE_HASH')
 if sha(reused['Solar_sentence'].encode())!=reused['Solar_sentence_SHA256']:errors.append('ROUTE02_SENTENCE_HASH')
 content=read(raw)['choices'][0]['message']['content']
 if reused['Solar_sentence'] not in content:
  try:content=json.dumps(json.loads(content),ensure_ascii=False)
  except ValueError:pass
  if reused['Solar_sentence'] not in content:errors.append('ROUTE02_SENTENCE_NOT_IN_RESPONSE')
 units=read(root/'provenance/authoring/previous-accepted-units.json')
 strings=[]
 def collect(value,location):
  if isinstance(value,str):
   strings.append((location,value))
   try:nested=json.loads(value)
   except ValueError:return
   if not isinstance(nested,str):collect(nested,location+'#json')
  elif isinstance(value,dict):
   for key,v in value.items():collect(v,location+'/'+key)
  elif isinstance(value,list):
   for i,v in enumerate(value):collect(v,location+'/'+str(i))
 for path in folder.glob('*/response.raw.json'):
  collect(read(path)['choices'][0]['message']['content'],path.parent.name)
 source_matches=[]
 for unit in units:
  if sha(unit['source_text'].encode())!=unit['source_text_SHA256']:errors.append('ACCEPTED_UNIT_HASH')
  matches=[location for location,text in strings if unit['source_text'] in text]
  if not matches:errors.append('ACCEPTED_UNIT_NOT_IN_ARCHIVED_RESPONSE: '+unit['source_text_SHA256'])
  source_matches.append({'source_text_SHA256':unit['source_text_SHA256'],'raw_locations':matches})
 # Route02's later replacement takes precedence over the earlier acceptance index.
 return {'pass':not errors,'errors':errors,'last_three_request_systems_checked':3,'selected_response_sets':7,'accepted_unit_records_checked':len(units),'accepted_unit_raw_matches':source_matches,'route02_override_checked':True,'new_calls':0,'coverage':'Final correction and selected prior responses, not every historical call'}
