---
name: benzocaine-final-project
description: 벤조카인 입력과 저장된 실제 모델·추가 분석으로 Solar Pro 4 새 보고서 작성, 독립 검증과 20쪽 DOCX/PDF 생성 절차를 실행한다.
---

# 교수님·AI 에이전트 실행 진입점

저장소 루트에서 [README](README.md)의 문서 환경과 명령을 따른다. 실제 Solar system은 [절별 작성 스킬](authoring/writer/skill/SKILL.md)이며 이 안내나 과거 하네스 스킬을 system으로 합치지 않는다.

입력은 [벤조카인 JSON](inputs/benzocaine.json)이다. 이름·SMILES·분자식·CID·중성형을 검증하고 저장된 실제 모델 결과와 대조한다. 다른 물질이나 불일치 입력을 일반화해 처리하지 않는다. 기본 동작은 저장된 AiZynthFinder·Parrot·rxn_yields 결과를 읽는 것이며 새 모델 추론이 아니다.

## 실행 순서

1. README의 `prepare` 명령으로 새 폴더에 요청·비용·표·그림·출처·승인 양식을 만든다. 준비만으로 API는 호출되지 않는다.
2. 실제 호출이 요청·승인되고 현재 키·크레딧·누적 상한이 확인된 경우에만 `run --execute --approval ...`을 사용한다. 과거 승인이나 미승인 양식을 재사용하지 않는다. 승인 해시는 현재 입력 묶음에 맞아야 한다.
3. Solar는 기존 완성 원고나 과거 완성 문장 없이 본문·과학적 해석·캡션을 새로 쓴다. 코드는 고정 사실 표·13개 그림·출처·조판만 담당한다. 한국어 문체, 경로 비교, 구조식·그래프, 조건부 결론과 디자인 계약을 유지한다.
4. 구조검사와 수치 검토 목록은 과학적 정확도의 자동 판정이 아니다. 실제 출처·수치·인용·한계·절간 모순·캡션을 독립 검토하고 해시에 연결한다. 없거나 실패하면 후보 단계에서 중단한다. README의 `finish`로 재개할 수 있다.
5. 검토 통과 후 DOCX/PDF를 생성한다. Word 실제20쪽, 필수 내용·표·13개 그림·출처와 문서 손실을 검사한다. 전체 페이지 시각검토 전 최종 제출 완료로 선언하지 않는다. 원고 삭제·글자 축소·가짜 수치·자동 재시도는 없다.

새 입력 준비 파일은 `runs/<run>/requests/`, 실제 응답은 `responses/`, 독립검토/실패 기록은 해당 run, 문서는 `document/`에 저장한다. 기존 `report/`의 확정 PDF·DOCX를 덮어쓰지 않는다.

## 추가 분석과 공식 모델 출처

하네스 비교는 동일한 과거 스킬로 각1회 실행한 사례다. EPI는 순물질·문헌별 혼합물·후처리를 구별하며 Visualizer 내부 기하·정적 노출을 반응물 접근성 검증으로 바꾸지 않는다. 실제 입력은 `authoring/writer/data/bonus/`이며 원자료는 검토 전용 영역에 분리되어 프롬프트에 과거 보고서 문장을 보내지 않는다.

|교수님 지정 모델|공식 저장소|이 프로젝트의 범위|
|---|---|---|
|AiZynthFinder|https://github.com/MolecularAI/aizynthfinder|저장된 실제 역합성 결과|
|SynthEx|https://github.com/schwallergroup/synthex/tree/submission|어댑터 미구현·미실행을 유지|
|ASKCOS|https://gitlab.com/mlpds_mit/askcosv2/context_recommender|미실행을 유지|
|Parrot|https://github.com/wangxr0526/Parrot|저장된 실제 조건 후보|
|rxn_yields|https://github.com/rxn4chemistry/rxn_yields|저장된 Yield-BERT 예측·정규화|
|DRFP|https://github.com/reymond-group/drfp|반응 지문; 학습된 회귀기 없이 수율 모델로 취급하지 않음|

이 저장소의 실제 파일은 위치를 옮겨도 동작하도록 상대경로로 구성한다. 공개 사본에서 과거 PC 경로만 정리한 파일은 provenance에 원본/사본 해시를 남긴다. 과거 경로·추출 기록은 실행 의존성이 아니다. 새 작성 반복 재현성은 실제 독립 실행을 비교하기 전 미검증으로 유지한다.
