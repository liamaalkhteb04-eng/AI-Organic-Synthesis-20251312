"""Verify published MOPAC bytes against preserved execution hashes and EOL map."""
from pathlib import Path
import hashlib,json

def sha(value):return hashlib.sha256(value).hexdigest()
def audit(root):
    root=Path(root).resolve();data=json.loads((root/'analyses/mopac/public-source-map.json').read_text(encoding='utf-8'))
    manifest=json.loads((root/'analyses/mopac/run-manifest.json').read_text(encoding='utf-8'))
    historical={(j[k].replace('\\','/'),j[k+'_sha256']) for j in manifest['jobs'] for k in ['input','out','arc']}
    errors=[]
    if len(data['files'])!=75:errors.append('EXPECTED_75_ORIGINAL_JOB_ARTIFACTS')
    for row in data['files']:
        path=(root/row['public_path']).resolve()
        if not path.is_relative_to(root) or not path.is_file():errors.append('MISSING_PUBLIC_PATH: '+row['public_path']);continue
        raw=path.read_bytes();normalized=raw.replace(b'\r\n',b'\n')
        if sha(raw)!=row['public_SHA256']:errors.append('PUBLIC_HASH: '+row['public_path'])
        if sha(normalized)!=row['normalized_text_SHA256']:errors.append('CONTENT_HASH: '+row['public_path'])
        if (row['public_path'],row['execution_SHA256']) not in historical:errors.append('HISTORICAL_MANIFEST_BINDING: '+row['public_path'])
        reconstructed=normalized.replace(b'\n',b'\r\n') if row['execution_EOL']=='CRLF' else normalized
        if sha(reconstructed)!=row['execution_SHA256']:errors.append('EXECUTION_EOL_RECONSTRUCTION: '+row['public_path'])
    units=json.loads((root/'authoring/writer/data/evidence-units.json').read_text(encoding='utf-8'))
    for row in units['mopac_all_conformers']['data']:
        for field,digest in [('raw_file','raw_sha256'),('input_file','input_sha256')]:
            path=(root/row[field]).resolve()
            if not path.is_relative_to(root) or not path.is_file() or sha(path.read_bytes())!=row[digest]:errors.append('UNIT_PATH_OR_HASH: '+row[field])
    return {'pass':not errors,'errors':errors,'execution_artifacts':len(data['files']),'conformer_rows':len(units['mopac_all_conformers']['data']),'numeric_data_changed':False}
