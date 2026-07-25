# 기능과 모델

[문서 목차](README.md) | [프로젝트 README](../README.md)

## 공통 학습 기능

- 블록 추가, 삭제, 순서 변경
- 레이어 파라미터 수정
- SGD, Momentum, RMSProp, Adam
- Train / validation loss
- Train / validation accuracy
- 데이터 개수와 노이즈 조절
- Tensor shape propagation과 잘못된 연결 차단
- 실제 파라미터 수 계산
- CPU, RAM, GPU, VRAM 또는 unified memory 모니터
- TensorFlow.js backend, tensor 개수, tensor memory, JS heap 표시

## MLP / Dense

MLP는 자체 JavaScript forward pass와 backpropagation 엔진으로 학습합니다.

- Dense + ReLU, Tanh, Sigmoid 블록
- 뉴런 수 1-32 조절
- XOR, 원형, 선형 분류
- 실제 입력 공간 결정경계
- 선택 입력점의 뉴런 활성화
- 연결 가중치의 부호와 크기
- 가중치 hover 시 `activation x weight`, bias, `z`, activation output
- 업로드한 여러 표 feature 학습

## CNN

CNN 레이어 편집 결과는 실제 TensorFlow.js 모델과 학습 세션에 연결됩니다.

- Conv2D
- Conv2DTranspose
- Max/Average Pooling
- Flatten
- Global Average Pooling
- Batch Normalization
- Dropout
- Dense

기본 교육 데이터는 8x8 선 방향 이미지입니다. 학습 중 validation 이미지를 선택하고 각 Conv2D 레이어의 실제 feature map과 채널 활성값을 확인할 수 있습니다.

## RNN / LSTM / GRU

- SimpleRNN
- LSTM
- GRU
- Embedding
- Dense
- Dropout
- Batch Normalization

기본 교육 데이터는 12-step 상승/하락 시계열입니다. 선택한 validation sequence와 RNN 레이어의 time-step별 hidden state를 실시간으로 확인할 수 있습니다.

## GAN

Generator와 Discriminator를 별도 브랜치로 편집합니다.

- 브랜치별 레이어 추가, 삭제, 순서 변경
- Generator/Discriminator 개별 optimizer 학습
- 2차원 원형 목표 분포와 생성 샘플 비교
- 고정 noise 샘플 선택
- Generator와 Discriminator의 레이어별 실제 activation
- 브랜치 전환 시 기존 학습 Step 유지

## 레이어 활성값 검사

CNN, RNN, GAN은 다음 정보를 표시합니다.

- 검사 샘플
- 검사 레이어
- 레이어 출력 shape
- 평균과 표준편차
- 최솟값과 최댓값
- 0에 가까운 activation 비율
- 값이 적은 레이어의 activation bar
- 값이 많은 레이어의 histogram

레이어 선택은 드롭다운 또는 activation canvas의 레이어 카드를 사용합니다.

## Activation 함수

- ReLU
- Leaky ReLU
- ELU
- SELU
- Tanh
- Sigmoid
- Softmax
- Linear
- Swish
- GELU
- Hard Sigmoid
- Softplus
- Softsign

## 시각화 원칙

은닉층이 있는 신경망의 손실 함수는 수십에서 수천 차원의 파라미터 공간에 존재합니다. 이를 하나의 고정된 3D 표면이라고 표시하면 실제 학습과 다른 그림이 될 수 있습니다.

현재 플랫폼은 다음 실제 값을 우선 시각화합니다.

- 입력 공간의 결정경계
- 각 레이어의 실제 활성값
- 실제 연결 가중치
- hover한 연결의 현재 forward 계산식
- 실제 train / validation loss
- 학습 중 디바이스와 TensorFlow.js 메모리

추후 3D 손실 지형은 `두 파라미터 고정 slice`, `PCA trajectory`, `loss landscape projection`처럼 투영 방식을 명시한 별도 모듈로 확장합니다.

## 디바이스 성능 측정

FastAPI 서버가 OS 값과 브라우저 값을 결합합니다.

- macOS: `top`, `IOAccelerator`
- NVIDIA GPU: `nvidia-smi`
- Windows/Linux: `psutil`
- 브라우저: TensorFlow.js `tf.memory()`, backend, JS heap

표준 브라우저는 시스템 전체 GPU 사용률과 실제 VRAM을 직접 제공하지 않습니다. OS bridge가 지원되지 않으면 UI thread 부하, JS heap, TensorFlow.js tensor memory만 표시합니다.
