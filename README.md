# AI 신약 유기합성 기말 프로젝트 — 20251312 리야마

벤조카인의 AI 합성 경로·조건·수율 예측과 추가 분석을 정리한 기말 프로젝트입니다.

**[확정 20쪽 PDF](report/20251312_리야마_벤조카인_최종보고서.pdf)** · **[DOCX](report/20251312_리야마_벤조카인_최종보고서.docx)** · **[AI 에이전트 시작점](SKILL.md)**

## 보고서 새로 작성하기

에이전트에게 이 저장소와 함께 **“대표 SKILL.md를 읽고, 벤조카인 입력과 저장된 실제 근거로 보고서를 새로 작성해 줘”**라고 요청합니다. 기존 완성 원고는 새 작성 프롬프트에 사용하지 않습니다. 교수님 평가는 동일 물질인 벤조카인을 대상으로 하며 새 물질 일반화는 지원하지 않습니다.

### 1. 문서 환경 준비

저장소 루트에서 실행합니다. Python 3.13, Windows, Microsoft Word 16, 맑은 고딕이 필요합니다. Word는 PDF 변환과 실제 쪽수 검사에 사용합니다.

```powershell
py -3.13 -m venv .venv-report
& ./.venv-report/Scripts/python.exe -m pip install -r authoring/requirements-report.txt
```

기본 작성 경로는 저장된 실제 결과를 사용하므로 모델 가중치·화학 모델 환경을 설치하거나 새로 추론할 필요가 없습니다.

### 2. 벤조카인 입력과 오프라인 준비

[입력 파일](inputs/benzocaine.json)의 핵심 정보입니다.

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

```powershell
& ./.venv-report/Scripts/python.exe -B -X utf8 authoring/pipeline.py prepare --input inputs/benzocaine.json --out runs/prepare-01
```

이 명령은 **Solar를 호출하지 않습니다.** `runs/prepare-01/`에 6개 요청, 사실 표, 그림 13개, 출처 대응, 비용 계획과 미승인 양식이 생성됩니다. 다른 물질·변조된 근거·기존 출력 경로는 거부합니다.

### 3. 승인 후 실제 새 작성

실제 호출은 별도 승인을 받고 API 키를 `UPSTAGE_API_KEY` 환경변수로 제공한 뒤 실행합니다. 준비된 `approval.example.json`에 현재 묶음 해시·무료 크레딧·만료·작업 및 누적 상한을 확인하여 `private/approval.json`으로 별도 작성합니다. 양식 자체는 승인이 아닙니다.

```powershell
& ./.venv-report/Scripts/python.exe -B -X utf8 authoring/pipeline.py run --input inputs/benzocaine.json --out runs/live-01 --execute --approval private/approval.json --reviewer authoring/review_interactive.py
```

Solar Pro 4의 6개 절별 새 작성 → 구조·수치 검토 목록 → 독립 검토 → 표·그림 조립 → DOCX/PDF로 이어집니다. 독립 검토자는 실제 출처와 수치·인용·캡션을 확인해야 하며 자동 통과하지 않습니다. 검토자 없이 실행하면 후보 상태에서 멈추고, 검토 후 다음 명령으로 재개합니다.

```powershell
& ./.venv-report/Scripts/python.exe -B -X utf8 authoring/pipeline.py finish --out runs/live-01 --review runs/live-01/review.json
```

결과는 `runs/live-01/document/report.docx`, `report.pdf`와 검증 기록·전체 페이지 미리보기입니다. 실제 20쪽 초과·그림/표/출처 누락·검증 실패 시 중단하며 문장 삭제나 글자 축소로 우회하지 않습니다. 생성 뒤 전체 페이지 시각검토가 필요합니다.

## 포함 자료

|폴더|내용|
|---|---|
|`report/`|원본과 바이트가 같은 확정 PDF·DOCX, 그림 13개와 보고서 링크 대응 자료|
|`authoring/`|최신 작성 스킬·자동 연결 코드·저장 모델 결과·출처 및 그림 계약|
|`analyses/`|하네스·EPI·Visualizer 보완 분석, EPI 응답, MOPAC 25개 작업과 측정 근거|
|`scripts/`, `configs/`|모델 실행 코드와 환경변수 기반 설정·모델 자산 체크섬|
|`references/`|문헌 위치·인용 레지스트리·과학 근거 추출 자료|
|`validation/`, `provenance/`|깨끗한 사본 재검증 결과·파일 무결성·공개 사본 변환 기록|

모델 재실행 환경과 공식 저장소는 [환경 안내](references/environments.md), 보고서의 기존 인용 연결은 [출처 대응표](report/records/source-index.md)에 정리했습니다. 대용량 가중치·stock·가상환경은 포함하지 않았습니다. 강의/문헌 원문 중 미포함 자료는 출처와 확보 방법으로 안내합니다.

## 검증과 한계

```powershell
& ./.venv-report/Scripts/python.exe -B -X utf8 scripts/validate_submission.py
```

[로컬 패키지 검증 결과](validation/RESULTS.md)를 확인하세요. 이번 제출 준비에서는 Solar 호출·새 모델 계산·설치·GitHub 생성/push를 하지 않았습니다. 저장 원고 문서화 및 시험 조판과 **새 Solar 원고의 반복 재현성**은 다르며, 새 작성은 아직 실제 호출로 검증하지 않았습니다.

현재 6회 호출 계획은 VAT 포함 약 **$0.10**입니다. 실제 요금·무료 크레딧·기존 누적 상한을 실행 전에 재확인하며 과거 원장을 초기화하지 않습니다. 자세한 금액은 준비 결과의 `cost-and-limits.json`을 따릅니다.
