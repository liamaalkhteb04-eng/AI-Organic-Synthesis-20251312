"""Human independent source review hook. No model/API calls; no default pass."""
from pathlib import Path
import argparse,json,sys
def main():
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 if a.output.exists():raise FileExistsError('Preserve previous review')
 r=json.loads((a.run/'independent-review.example.json').read_text(encoding='utf-8'))
 print('실제 독립 검토를 기록합니다. 먼저 candidate.NOT-VERIFIED.md, provenance/, validation/numeric-claims.json 및 그림을 읽으세요.')
 print('이 프로그램은 내용을 대신 검증하거나 자동 통과시키지 않습니다. 미확인 항목에서 중단할 수 있습니다.')
 r['reviewer']=input('검토자 이름/식별자: ').strip()
 if input('작성자와 독립적으로 원근거를 검토했으면 INDEPENDENT 입력: ').strip()!='INDEPENDENT':raise RuntimeError('독립 검토 미확인')
 r['independent_of_author']=True
 def inspect(label):
  print('\n검토 대상:',label)
  text=input('정확한 근거 파일#절/행/표 위치와 지지 이유 (미확인은 빈칸): ').strip()
  if not text or input('수치·단위·인용·의미·한계/완전성을 대조해 맞으면 PASS 입력: ').strip()!='PASS':raise RuntimeError('미확인/실패: '+label)
  return [text]
 for x in r['item_reviews']:
  x['evidence_locations']=inspect(x['section']+'/'+x['item']);x['verdict']='pass';x['checks']={k:'pass' for k in x['checks']}
 for fid,x in r['figure_reviews'].items():
  x['evidence_locations']=inspect('그림/새 Solar 캡션 '+fid);x.update(verdict='pass',caption_source_support='pass')
 for x in r['numeric_reviews']:
  x['evidence_locations']=inspect('수치 주장 '+x['section']+' 행'+str(x['line']));x['verdict']='pass'
 for key in ['cross_section_consistency','Korean_style_and_conditional_conclusion']:
  inspect(key);r[key]='pass'
 r['approved']=True;a.output.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':
 try:main()
 except Exception as e:print('REVIEW BLOCKED:',e,file=sys.stderr);sys.exit(2)
