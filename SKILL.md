---
name: benzocaine-final-project
description: 동일 벤조카인의 저장 실제 근거로 Solar Pro 4 새 보고서를 작성·검증·문서화하는 진입점. 저장 원고 재조판과 새 작성을 구분한다.
---

# 교수님·AI 에이전트 시작점

최신 수정 스킬의 실제 새 작성 시험도 과학 검증에 실패했다. 두 번째 시험은 보류했고 추가 호출 승인은 종료했다. [실제 결과](validation/retest-final-summary.json)를 먼저 읽는다. 저장된 22쪽 보고서를 새 생성 결과로 표시하지 않는다.

[README](README.md)의 환경과 명령을 따른다. [벤조카인 입력](inputs/benzocaine.json)의 이름·중성형·SMILES·분자식·CID를 실제 저장 모델 결과와 대조한다. 다른 물질로 일반화하지 않는다. 기본은 저장 근거 사용이며 새 모델 추론이 아니다.

## 실행 연결

1. authoring/pipeline.py prepare로 새 폴더에 요청6개·사실 참조·표/그림 배치·출처·비용을 만든다. API 호출은 없다.
2. 실제 Solar system은 [새 작성용 스킬](authoring/writer/skill/SKILL.md)이다. 코드는 이 파일을 system으로 사용한다. 완성 원고·과거 Solar 문장·하네스 응답은 새 작성 입력에 넣지 않는다.
3. 호출은 현재 묶음 해시와 무료 크레딧·예산을 확인한 별도 승인 후 README의 run 명령으로만 진행한다. **누적 $1.59411062, 한도 $2.00이다. 첫 시험 A의 6회 응답은 검증 실패했고 B는 보류했다. 이전 시험 승인은 종료됐으며 이 수정 사본의 새 호출은 미승인이다.** 원장을 초기화하지 않는다. 자동 재시도·추가 호출·결제·충전은 없다.
4. Solar는 과학 본문·해석·결론·캡션을 작성한다. 코드는 검증된 물질명/SMILES/수치·표·그림13개를 삽입한다. 배치는 응답의 표식 여부에 의존하지 않는다. 정확한 literal의 형식 위반과 사실 오류는 구별하고 실제 내용·인용은 독립 검토한다.
5. 응답·입력·스킬·코드 해시에 연결한 독립 검토 없이는 finish가 문서를 생성하지 않는다. 필수 내용·수치·조건·수율 정의·한계·출처·캡션·절간 일관성을 확인한다. 편집자가 과학 문장을 고치거나 오류를 통과시키지 않는다.
6. DOCX/PDF 생성 후 원문 손실·그림13개·기존 참고문헌29개·잘림과 전체 페이지를 검토한다. 20쪽 강제 압축은 없고 기존20쪽 충족 여부를 기록한다. 제출본을 자동 교체하지 않는다.

결과는 runs 아래 요청·응답·검증과 document 아래 DOCX/PDF다. [모델 환경·자산](references/environments.md)은 모델 재실행을 별도 요청받았을 때만 준비한다.

## 현재 보고서·스킬·반복 검증

[현재22쪽 보고서](report/20251312_리야마_벤조카인_최종보고서.pdf)는 실제 Solar 작성·교정 결과를 조립한 검토본이다. 마지막 부분 보완의 [실제 사용 스킬](provenance/authoring/solar-three-call-skill.used.md)과 [이력](provenance/authoring/README.md)을 보존했다. 최신 새 작성용 스킬은 그 경험을 반영한 별도 버전이며 과거 응답을 이 버전의 새 실행이라고 표시하지 않는다.

authoring/assemble_saved.py는 저장 원고 재조판 전용이다. 최신 동일 스킬·입력의 실제 전체 생성2회는 없다. [반복 검증](validation/repeatability.md)의 준비·실행·비교를 구분한다.

route-02는 N-아세틸 탈보호와 기존 에틸 에스터 보존을 구분한다. route-05 최종 에스터화 절차와 미검증 공급 가지를 섞지 않는다. 예측 수율은 실험값이 아니다. OrgSyn 수소3당량 흡수와 도해3atm을 구분한다. 서로 다른 문헌의 온도·압력·수율 정의를 합치지 않는다.

하네스는 동일 과거 스킬의 각1회·16기준, MOPAC은 고립분자 배좌, EPI는 순물질/혼합물/후처리, Visualizer는 기존 내부 실측과 정성노출 범위다. PABA C6와 ethanol O3의 분자 간 검증은 미실행이다. 추가 Visualizer 측정·MOPAC 해석은 생략하고 기존 분석 결과와 한계를 유지한다. 보고서 내용 수정·새 계산을 진행하지 않는다. [재현 시험 계획](validation/reproduction-plan.md)과 [GitHub 변경 예정 목록](validation/github-change-plan.md)에 따라 오프라인 준비만 한다.

## 교수님 지정6개 모델

|역할|공식 저장소|실제 상태|
|---|---|---|
|합성 경로|[AiZynthFinder](https://github.com/MolecularAI/aizynthfinder)|실행;12개 탐색 경로|
|합성 경로|[SynthEx submission](https://github.com/schwallergroup/synthex/tree/submission)|어댑터 미구현·미실행|
|합성 조건|[ASKCOS context_recommender](https://gitlab.com/mlpds_mit/askcosv2/context_recommender)|미실행|
|합성 조건|[Parrot](https://github.com/wangxr0526/Parrot)|실행;조건 후보60개|
|산출율|[rxn_yields / Yield-BERT](https://github.com/rxn4chemistry/rxn_yields)|실행;4단계 예측·역정규화|
|반응 지문|[DRFP](https://github.com/reymond-group/drfp)|참고용;실제 실행 수율 회귀기로 표시하지 않음|

공식 주소는2026-12-19 확인했다. SynthEx submission은 Git 원격 브랜치로 확인했으며 웹 본문 접근은 실패했다. ASKCOS는 프로젝트 정보 수준만 열렸다. 공식 주소는 프로젝트 실행 사실을 대신하지 않는다.
