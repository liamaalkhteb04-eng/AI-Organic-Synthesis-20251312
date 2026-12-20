# 반복 재현성 — 준비와 실제 실행의 구분

> 최신 실제 결과: 수정 스킬로 전체 새 작성 1회(6개 요청)를 실행했으나 과학 검증에 실패했다. 두 번째는 보류했고 성공한 반복 생성 2회는 확보하지 못했다. [실제 결과](retest-final-summary.json) · [근거 대조](retest-independent-findings.json). 아래 준비 기록과 실제 성공을 구분한다.

두 오프라인 준비 폴더에서 입력·번들·요청6개 바이트 일치를 검사했다. 이는 독립 생성2회의 증거가 아니다. 과거 실제 호출들은 스킬·프롬프트·교정 범위가 달라 동일 최신 조건의 완전 새 보고서2회로 재사용할 수 없다.

```powershell
python -B -X utf8 scripts/check_repeatability.py prepare --out runs/repeatability-new
```

새 결과의 result.json이 현재 묶음·입력·요청 일치와 비용 상한을 기록한다. 전체6요청의 보수적 상한은1회$0.23916321,2회$0.47832642이다. UTF-8 바이트+2048 입력 토큰 대용치와 최대 출력, 공식 입력$0.30/출력$1.20(각100만토큰),VAT10% 기준이며 실제 토큰·청구액이 아니다. 최종 코드 변경 후 prepare 결과를 우선한다. 누적$1.47141200의 잔여$0.02858800을 초과하므로 현재 한도에서 실제2회 실행은 차단된다.

별도 승인·예산 조건을 충족한다면 서로 다른 새 run/승인으로 각6회 호출하고, 개별 독립 검토를 마친 후 비교한다. 자동 재시도는 없다.

```powershell
python -B -X utf8 scripts/check_repeatability.py compare --a runs/actual-A --b runs/actual-B --out runs/compare-A-B
```

비교는 별도 run·실제6회 실행 기록·입력/스킬/요청 해시·개별 검토를 확인한다. 핵심 수치·세 경로·네 단계·조건/수율 정의·실행 모델·4종 분석·13개 그림·출처·결론 방향은 쌍별 내용 검토로 확인한다. 문장 완전 일치는 요구하지 않는다. 두 개의 승인 플래그만으로 과학적 일관성을 완료 처리하지 않는다.

[최종 준비 기록](repeatability-preparation.json)과 [과거 실행 적격성 대조](history-eligibility.json)에 현재 요청 해시와 판정을 남겼다.
