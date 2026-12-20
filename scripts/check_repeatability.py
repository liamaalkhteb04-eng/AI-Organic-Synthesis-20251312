"""Prepare two identical-input runs offline; comparison never sends requests."""
from pathlib import Path
import argparse,json,sys,hashlib
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'authoring'),str(ROOT/'authoring/writer')]
import pipeline as p
import report_pipeline as w
def main():
    cli=argparse.ArgumentParser(description=__doc__);sub=cli.add_subparsers(dest='mode',required=True)
    a=sub.add_parser('prepare');a.add_argument('--out',type=Path,required=True)
    a=sub.add_parser('compare');a.add_argument('--a',type=Path,required=True);a.add_argument('--b',type=Path,required=True);a.add_argument('--out',type=Path,required=True)
    args=cli.parse_args()
    if args.out.exists():raise FileExistsError('Preserve previous record; choose a new output')
    args.out.mkdir(parents=True)
    if args.mode=='prepare':
        costs=[]
        for name in ['independent-A','independent-B']:
            costs.append(p.prepare(ROOT/'inputs/benzocaine.json',args.out/name))
            p.verify_prepared(args.out/name)
        a,b=[args.out/n for n in ['independent-A','independent-B']]
        hashes=lambda root:{x.name:w.digest(x) for x in (root/'requests').glob('*.json')}
        result={'status':'OFFLINE_PREPARATION_ONLY','same_bundle':p.load(a/'bundle.json')==p.load(b/'bundle.json'),'same_input':p.load(a/'input.json')==p.load(b/'input.json'),'identical_request_bytes':hashes(a)==hashes(b),'new_Solar_calls':0,'independent_complete_generations':0,'per_generation_upper_USD_VAT':costs[0]['all_six_upper_USD_VAT'],'two_generation_upper_USD_VAT':2*costs[0]['all_six_upper_USD_VAT'],'project_remaining_USD':costs[0]['project_remaining_USD'],'fits_current_project_cap':costs[0]['project_cumulative_USD']+2*costs[0]['all_six_upper_USD_VAT']<=1.5,'status_limit':'Two preparations are not two generations. Do not reset the project ledger.'}
    else:
        result={'status':'NOT_VERIFIED','issues':[],'new_Solar_calls':0}
        if args.a.resolve()==args.b.resolve():result['issues'].append('Distinct run folders required')
        for name,run in [('A',args.a),('B',args.b)]:
            try:
                p.verify_prepared(run)
                p.verify_review(run,run/'independent-review.json')
                if p.load(run/'bundle.json').get('Solar_calls')!=6:raise ValueError('Not a complete six-call actual generation')
                claim=list((run/'attempts').glob('*.claim'))
                if len(claim)!=6:raise ValueError('Actual call claims missing')
                bindings=p.load(run/'execution/response-bindings.json')
                for section in p.load(ROOT/'authoring/writer/config.json')['sections']:
                    sid=section['id'];execution=p.load(run/'execution'/f'{sid}.json')
                    response=run/'responses'/f'{sid}.json';request=run/'requests'/f'{sid}.json'
                    if execution.get('http')!=200 or execution.get('POST_attempts')!=1 or execution.get('retries')!=0:raise ValueError('Missing independent actual execution record: '+sid)
                    if bindings[sid]['request_SHA256']!=w.digest(request) or bindings[sid]['response_SHA256']!=w.digest(response):raise ValueError('Actual request/response binding changed: '+sid)
                    raw=p.load(response)
                    if raw.get('model') not in ['solar-pro4-260806','solar-pro-4-260806'] or raw['choices'][0].get('finish_reason')!='stop':raise ValueError('Incomplete or wrong-model response: '+sid)
            except Exception as error:result['issues'].append(name+': '+str(error))
        if not result['issues']:
            ha={x.name:w.digest(x) for x in (args.a/'requests').glob('*.json')};hb={x.name:w.digest(x) for x in (args.b/'requests').glob('*.json')}
            if ha!=hb:result['issues'].append('Different system/prompt/input/settings')
            if p.load(args.a/'input.json')!=p.load(args.b/'input.json'):result['issues'].append('Different target input')
        if not result['issues']:
            result.update(status='PENDING_PAIRWISE_CONTENT_REVIEW',criteria={x:'pending' for x in ['target_identity','three_routes_four_steps','four_yield_predictions','conditions_by_literature','yield_definitions','model_execution_status','MOPAC_scope','EPI_MP_pairing_phase','Visualizer_scope','historical_harness16','selection_and_failures','13_figures_and_captions','references_and_claim_support','recommendation_direction','readability']},note='Independent per-run reviews do not replace pairwise scientific consistency review. Sentence identity is not the acceptance criterion.')
    w.save(args.out/'result.json',result)
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
