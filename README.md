# AI 신약 유기합성 기말 프로젝트 — 20251312 리야마

> **v4 최종 실제 재현 시험: 미통과.** 6개 요청을 각각 1회 실행했으며, 형식·검증기 문제와 실제 전구체 연결 오류가 확인돼 새 DOCX/PDF를 생성하지 않았습니다. 추가 호출 없이 종료했습니다. 기존 22쪽 제출본은 변경하지 않았습니다. 전체 실패 원고는 공개 구성에서 제외하고 진단·해시·필요한 오류 발췌만 제공합니다. [최종 시험 결과](validation/final-v4-trial-results.md) · [입력 모드·출력 계약·한계](references/linkage-contract.md)

검증된 보완과 제출 구성은 [v4 오프라인 검사 결과](validation/linkage-v4-results.md), [현재 비용 계획](validation/linkage-v4-cost.json), [반영 예정 파일](validation/linkage-v4-files.json)을 확인하세요. 아래 과거 시험 기록과 구분합니다.

> **이전 v3 재현 시험 기록.** 2026-12-20 전체 새 작성 1회(6개 요청) 후 원자 매핑·경로 분류·요청/응답 구분 오류로 검증에 실패했습니다. 아래 22쪽 보고서는 기존 검증본이며 v3·v4의 새 작성 성공 결과가 아닙니다. [이전 시험 결과](validation/retest-final-summary.json) · [이전 출처 대조](validation/retest-independent-findings.json)

현재 누적 보수 비용은 **$1.64177615 / $2.00**입니다. 최종 v4 시험은 VAT 포함 보수 계산 $0.04766553으로 종료했습니다. 실제 Console 차감액·종료 후 잔액은 직접 확인하지 않았습니다. 추가 시험·호출 계획은 없습니다. 저장 원고 재조판과 오프라인 검사 통과는 실제 새 작성 성공을 의미하지 않습니다.


벤조카인의 AI 합성 경로·조건·수율과 추가 분석을 정리한 기말 프로젝트입니다.

**[최신 22쪽 PDF](report/20251312_리야마_벤조카인_최종보고서.pdf)** · **[DOCX](report/20251312_리야마_벤조카인_최종보고서.docx)** · **[AI 에이전트 시작점](SKILL.md)**

제출 전용 저장소의 최종 자료입니다. 기존 연구용 저장소와 로컬 원본은 보존했습니다. 보고서는 내용과 가독성을 우선한 **22쪽**이며 과제의 기존 20쪽 기준은 충족하지 않습니다.

## 스킬 구분

|구분|위치와 상태|
|---|---|
|제출 보고서의 실제 작성·교정 이력|[마지막 부분 보완 사용 스킬](provenance/authoring/solar-three-call-skill.used.md), [문장 재사용·작성 이력](provenance/authoring/README.md)|
|2026-12-20 실제 전체 재현 시험 사용본|[고정 스킬](provenance/authoring/retest-20261220/SKILL.used.md), [실행 요약](provenance/authoring/retest-20261220/execution-summary.json). 6회 응답 수신 후 검증 실패, 두 번째 시험 보류|
|최신 재현용 스킬|[실제 system 파일](authoring/writer/skill/SKILL.md). v4 최종 시험 6회에 실제 사용했으나 미통과. [당시 고정본·기록](provenance/authoring/final-v4-singletrial-20261220-01/execution-summary.json). 위 v3 및 22쪽 작성 스킬과 구분|
|에이전트 진입점|최상단 [SKILL.md](SKILL.md). 입력·실행·검증·문서 생성 절차 연결|

## 교수님·AI 에이전트 실행

저장소와 함께 **“대표 SKILL.md를 읽고 벤조카인 입력과 저장된 실제 근거로 Solar Pro 4가 보고서를 새로 작성하도록 준비해 줘”**라고 요청합니다. 동일한 벤조카인만 지원합니다. 기본은 저장된 실제 결과 사용이며 새 화학 모델 추론이 아닙니다.

### 환경·입력

Windows, Python3.13, Microsoft Word16, 맑은 고딕이 필요합니다. 새 PC에서 설치할 명령이며 이번 로컬 보완 중에는 설치하지 않았습니다.

```powershell
py -3.13 -m venv .venv-report
& ./.venv-report/Scripts/python.exe -m pip install -r authoring/requirements-report.txt
```

[벤조카인 입력](inputs/benzocaine.json)의 핵심 정보입니다.

```json
{
  "target_id": "benzocaine",
  "name": "Benzocaine",
  "smiles": "CCOC(=O)c1ccc(N)cc1",
  "expected_formula": "C9H11NO2",
  "pubchem_cid": 2337,
  "chemical_form": "neutral free base"
}
```

모델 재실행용 별도 환경·가중치·stock은 [환경 및 자산 안내](references/environments.md)를 따릅니다. 저장 근거로 작성할 때는 필요하지 않습니다.

### 1. 오프라인 준비·검증

```powershell
& ./.venv-report/Scripts/python.exe -B -X utf8 authoring/pipeline.py prepare --input inputs/benzocaine.json --source-mode stored-evidence --out runs/prepare-01
& ./.venv-report/Scripts/python.exe -B -X utf8 scripts/validate_submission.py
```

API를 호출하지 않습니다. prepare 결과에 요청6개·사실 참조·자동 표 배치·그림13개·출처·비용 계획·미승인 양식이 생깁니다. 다른 물질·변조된 근거·기존 출력 폴더는 거부합니다. 완성 보고서와 과거 Solar 문장은 새 작성 입력으로 읽지 않습니다.

### 별도로 실행한 모델 결과를 사용할 때

```powershell
& ./.venv-report/Scripts/python.exe -B -X utf8 authoring/pipeline.py prepare --input inputs/benzocaine.json --source-mode model-run --model-run results/benzocaine-new-run --out runs/from-models-01
```

이 명령은 모델을 실행하지 않습니다. 완전한 실행 기록·원시 출력·해시·정확히 같은 대표 반응과 검토한 체크포인트를 확인합니다. 누락·실패·다른 반응·미검토 조건이면 이유를 보고하고 중단합니다. 기존 예측으로 채우지 않습니다. 기존 MOPAC·EPI·Visualizer·하네스·문헌은 저장 보충 근거로 출처를 구분합니다. 자세한 조건은 [연결 계약](references/linkage-contract.md)을 따릅니다.

### 2. 별도 승인 후 새 작성

**v4 최종 시험은 6회 요청 후 미통과로 종료했습니다. 누적 보수 비용 $1.64177615, 전체 한도 $2.00, 잔여 $0.35822385입니다. 추가 시험·호출 계획과 승인은 없습니다.** 아래는 실행 절차 참고이며 현재 실행 승인이 아닙니다. 현재 report의 22쪽 제출본은 보존된 기존 결과이며 v4의 새 실행 결과가 아닙니다.

새 실행이 승인되고 예산을 충족한 경우에만 준비 결과의 approval.example.json을 현재 묶음 해시에 맞게 검토하여 private/approval.json으로 만듭니다. 양식은 승인이 아닙니다. 키는 Git에 저장하지 않고 UPSTAGE_API_KEY 환경변수로만 제공합니다.

```powershell
& ./.venv-report/Scripts/python.exe -B -X utf8 authoring/pipeline.py run --input inputs/benzocaine.json --out runs/live-01 --execute --approval private/approval.json --reviewer authoring/review_interactive.py
```

Solar 절별 본문·캡션·비교표 해석 칸 작성 → 출처·사실·형식 검사 → 독립 출처 검토 → 표·그림 조립 → DOCX/PDF로 이어집니다. 표·그림·물질 정보·수치는 코드가 고정 근거에서 삽입하고 과학 본문·해석·결론·캡션은 Solar가 작성합니다. 자동 재시도는 없습니다. 독립 절의 내용 실패는 보존하며 다른 절은 승인 범위에서 진행합니다. 전송·요금·모델 이상은 중단합니다.

검토자 없이 실행하면 후보 상태에서 멈춥니다. 실제 독립 검토 후 재개합니다.

```powershell
& ./.venv-report/Scripts/python.exe -B -X utf8 authoring/pipeline.py finish --out runs/live-01 --review runs/live-01/independent-review.json
```

결과는 runs/live-01/document/report.docx와 report.pdf, 원시 응답·검증 기록·전체 페이지 미리보기입니다. 전체 페이지 시각 검토가 필요하며 20쪽 충족 여부를 별도로 기록합니다. report 폴더의 제출 후보를 덮어쓰지 않습니다.

## 저장 원고 조립과 새 작성의 구분

현재22쪽 보고서는 실제 Solar 응답의 검증된 문장·캡션을 보존하고 route-02의 부정확한 두 표현을 **기존 Solar 문장으로 재사용 교정**한 결과입니다. 해당 22쪽 교정 작업은 당시 추가 호출0회였으며, 오늘의 별도 재현 시험6회와 구분합니다. [작성 이력·스킬 구분](provenance/authoring/README.md)을 확인하세요.

다음 명령은 저장 원고 재조판이며 새 작성 시험이 아닙니다.

```powershell
& ./.venv-report/Scripts/python.exe -B -X utf8 authoring/assemble_saved.py --out runs/saved-layout-01 --pdf
```

## 자료와 검증

- [검증·남은 한계](validation/RESULTS.md), [근거 점검표](validation/evidence-inventory.md), [평가 기준 점검](validation/rubric-review.md)
- [반복 재현성](validation/repeatability.md): 준비2회와 실제 생성2회를 구분합니다. 최신 스킬의 전체 생성2회는 미실행입니다.
- Visualizer 추가 측정과 MOPAC 추가 해석은 생략합니다. 기존 결과와 한계를 유지하며 분자 간 측정은0건입니다.
- [재현 시험 비용·승인 전 조건](validation/reproduction-plan.md), [GitHub 변경 예정 목록](validation/github-change-plan.md)을 확인하세요.

|폴더|내용|
|---|---|
|report|최신22쪽 PDF·DOCX, 검증된 Solar 저장 원고, 원본 그림13개·출처 대응|
|authoring|최신 작성 스킬, 사실 삽입·자동 배치, 작성/검토/조판 코드, 실제 저장 모델 결과|
|analyses|하네스16기준, EPI7종, MOPAC25건·전하/배좌, Visualizer 기존 구조·실측·한계|
|scripts, configs|모델 실행·사전검사·반복 비교와 외부 자산 lock|
|references|문헌·공식 출처와 입력 근거|
|provenance, validation|작성 이력·해시·보존·오프라인 이동 실행 검사|

API 키·가상환경·대용량 모델 자산·재배포 범위가 불명확한 문헌/강의 원문·과거 실패 원고는 공개 구성에서 제외합니다. 미제공 자료를 확보했다고 표시하지 않습니다.

## 작성 이력과 현재 연결

- [기존 22쪽의 실제 요청·응답 및 병합 흐름](provenance/authoring/history-22page/process-map.json)과 [과거 사용 스킬](provenance/authoring/solar-three-call-skill.used.md)을 보존했습니다. 추적·검토 전용이며 새 프롬프트에 넣지 않습니다.
- [MOPAC 공개 경로·해시 대응](analyses/mopac/public-source-map.json)은 원본 실행 해시, 공개 사본 해시와 개행 차이를 구분합니다. 기존 raw 파일과 run-manifest는 변경하지 않았습니다.
- [현재 실행 상태](provenance/current-execution-state.json)는 과거 원시 보고서의 미완료 상태·옛 계획과 구분합니다. 새 본문은 이력 기록의 문장을 복사하지 않습니다.
- 오프라인 검사에서는 형식 fixture와 기존 실패 응답을 사용합니다. 과학적 의미·인용 지원·전체 페이지 검토를 대신하거나 실제 재현 성공으로 세지 않습니다.

현재 v4 저장 근거 모드의 실제 작성 준비 비용은 [계산 기록](validation/linkage-v4-cost.json)을 확인합니다. 6회 전체 새 작성 1회의 보수적 VAT 포함 상한은 $0.15359256이며 실제 사용 비용은 아직 없습니다.
