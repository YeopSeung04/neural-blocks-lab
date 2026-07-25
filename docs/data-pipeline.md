# 데이터 파이프라인

[문서 목차](README.md) | [프로젝트 README](../README.md)

## 처리 원칙

사용자가 선택한 CSV와 이미지 파일은 서버로 업로드하지 않고 현재 브라우저 메모리에서 전처리합니다.

전처리 Wizard는 다음 단계로 구성됩니다.

1. Source
2. Schema
3. Process
4. Split
5. Inspect

공통 기능:

- Train / validation / test 분할
- 고정 random seed
- Train 데이터로만 결측치 대체와 scaling 통계 계산
- 행 수, 클래스 수, 결측치, Tensor shape 검사
- 전처리 결과 미리보기
- MLP/CNN/RNN 실제 학습 세션 연결

## CSV 표 데이터

요구 형식:

- 숫자 feature 열 2개 이상
- binary target 열 1개

처리 기능:

- 여러 feature와 target 컬럼 매핑
- 모든 선택 feature를 MLP 학습에 사용
- 결정경계에 표시할 X/Y feature 별도 선택
- 표시하지 않는 feature는 Train 중앙값으로 고정
- Stratified random, random, chronological 분할

샘플:

```text
samples/tabular_binary.csv
```

## 이미지 폴더

두 개 class 폴더를 포함한 디렉터리를 선택합니다.

```text
dataset/
  class_a/
    image_001.png
  class_b/
    image_002.png
```

처리 기능:

- 8, 16, 28, 32 이미지 크기
- grayscale 1채널 변환
- `0~1` 또는 `-1~1` pixel normalization
- 클래스 비율을 유지하는 stratified split
- CNN 입력 shape 자동 연결

## 시계열 CSV

요구 형식:

- 숫자 signal 열 1개 이상
- binary target 열 1개
- 선택적 timestamp 또는 step 열

처리 기능:

- 여러 signal과 timestamp 컬럼 매핑
- 8, 12, 16, 24 step window
- stride 1, 2, 4, 8
- 시간순 chronological split
- timestamp 기준 정렬
- 시계열 행 무작위 셔플 방지
- RNN/LSTM/GRU 입력 shape 자동 연결

샘플:

```text
samples/time_series_binary.csv
```

## 현재 제한

- 실제 사용자 데이터 학습은 이진 분류를 지원합니다.
- 다중 분류와 회귀 Wizard 항목은 현재 비활성 상태입니다.
- 업로드 원본은 프로젝트 Snapshot에 포함하지 않습니다.
- Snapshot에는 모델 구조, 학습 설정, 데이터 요약과 지표만 저장됩니다.
- 프로젝트 복원 시 원본 데이터는 다시 선택해야 합니다.
