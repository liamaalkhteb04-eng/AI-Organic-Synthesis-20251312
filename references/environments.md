# 실행 환경과 외부 자산

보고서 새 작성은 저장 결과를 사용하므로 문서 환경만 필요하다. authoring/requirements-report.txt에 고정된 python-docx1.2.0, markdown-it-py4.2.0, PyMuPDF1.28.2, Pillow13.0.0을 사용한다. Windows·Python3.13·Word16·맑은고딕에서 오프라인 검증한다. 다른 OS의 Word 없는 PDF 변환은 검증하지 않았다.

## 선택 사항: 모델 실행 코드 재현

기본 보고서 작성에는 필요하지 않다. 이 제출 작업에서는 실행하지 않았다. 환경은 분리해서 준비해야 한다.

|역할|환경·설정|외부 자산|
|---|---|---|
|드라이버/구조검사|requirements-driver.txt|RDKit 등|
|AiZynthFinder|Python3.12, requirements-aizynth.txt, configs/aizynthfinder.json|ONNX·templates·stock bucket|
|Parrot|Python3.8, requirements-parrot.txt, configs/parrot.json|공식 저장소와 checkpoint|
|수율|Python3.8, requirements-yields.txt, configs/yield-normalization.json|USPTO gram-scale checkpoint/tokenizer|
|재고 준비|requirements-stock-preparation.txt|대용량 원본 stock 및 파생 bucket|

공식 주소는 [대표 스킬](../SKILL.md)에 있으며 자산의 버전·commit·SHA256은 [모델 자산 lock](../configs/model-assets.lock.json)에 있다. 가중치와 stock은 저장소에 넣지 않았고 다운로드 완료를 가정하지 않는다. .env.example의 AIZYNTH_PYTHON, AIZYNTH_MODEL_DIR, AIZYNTH_STOCK_BUCKETS, PARROT_PYTHON, PARROT_REPOSITORY, PARROT_CHECKPOINT, RXN_YIELDS_PYTHON, RXN_YIELDS_CHECKPOINT를 각 PC 환경변수로 설정한다. .env 파일은 자동으로 읽지 않으므로 PowerShell 환경변수로 내보내야 한다.

필요한 외부 환경을 준비한 뒤에만 사전검사와 별도 새 run을 사용한다. 아래는 모델 재실행을 명시적으로 요청받았을 때의 명령이며 제출본의 기본 실행이 아니다.

```powershell
python -B -X utf8 scripts/preflight_models.py --input inputs/benzocaine.json --output runs/model-preflight.json
python -B -X utf8 scripts/run_pipeline.py --input inputs/benzocaine.json --run-id benzocaine-new-run
```

모델 재실행 결과는 `results/<run-id>/`에 생긴다. 자동 작성용 고정 사실 묶음을 임의로 덮어쓰지 않는다. SynthEx·ASKCOS·DRFP 수율 회귀기는 구현/실행되지 않은 상태를 그대로 표시하며 임의 값을 넣지 않는다.

## 문헌·강의 자료

[문헌 확인 기록](literature-check.md)과 [보고서 출처 대응](../report/records/source-index.md)에 공식 URL·문헌 위치를 남긴다. 확보되지 않았거나 재배포 범위가 불명확했던 강의 원문/문헌 스캔은 포함하지 않는다. 출처를 실제로 확보하지 않은 파일을 있는 것으로 표시하지 않는다. 공개 원문 링크는 네트워크가 있을 때 확인할 수 있으며 이번 오프라인 검증은 원격 사이트 가용성을 검사하지 않는다.
