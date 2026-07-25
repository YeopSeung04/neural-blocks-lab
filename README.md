# Neural Blocks Lab

블록을 추가, 삭제, 정렬하면서 신경망 구조와 학습 결과를 실시간으로 확인하는 브라우저 기반 AI 교육 플랫폼 MVP입니다.

## 실행

의존성을 설치한 뒤 로컬 서버로 실행합니다.

```bash
cd ai-learning-platform
npm install
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
npm run serve
```

브라우저에서 다음 주소를 엽니다.

```text
http://127.0.0.1:8770
```

`npm run serve`는 FastAPI/Uvicorn ASGI 서버를 실행합니다. 개발 중 자동 재시작이 필요하면 다음 명령을 사용합니다.

```bash
.venv/bin/python run_server.py --bind 127.0.0.1 --port 8770 --reload
```

기존 `ThreadingHTTPServer` 구현은 회귀 검증용으로만 유지합니다.

```bash
.venv/bin/python run_server.py --legacy --bind 127.0.0.1 --port 8770
```

### Docker + PostgreSQL + Redis

```bash
docker compose up -d --build
docker compose logs -f app worker
```

Compose는 PostgreSQL 16, Redis 7, 일회성 Alembic migration job, FastAPI 애플리케이션, 백그라운드 워커를 함께 실행합니다. 운영 환경에서는 `docker-compose.yml`의 개발용 비밀번호와 payload 암호화 키를 사용하지 말고 `.env.example`을 기준으로 Secret Manager나 배포 플랫폼의 비밀 환경변수를 연결해야 합니다.

로컬 HTTPS와 Prometheus까지 함께 실행하려면 오버레이를 추가합니다.

```bash
docker compose \
  -f docker-compose.yml \
  -f docker-compose.https.yml \
  -f docker-compose.monitoring.yml \
  up -d --build
```

- HTTPS: `https://localhost:8443`
- HTTP redirect 확인: `http://localhost:8081`
- Prometheus: `http://127.0.0.1:9090`

로컬 Caddy는 내부 CA 인증서를 사용하고 HSTS를 보내지 않습니다. 실제 도메인 배포에서는 `Caddyfile.production.example`을 기준으로 `NBL_DOMAIN`을 설정하면 Caddy가 공개 인증서를 관리하고 HSTS를 적용합니다.

### Google Cloud 운영 배포

첫 유료 대학 파일럿의 권장 구성은 Cloud Run API, Cloud Run Worker Pool, Cloud Run migration job, Cloud SQL PostgreSQL, Memorystore Redis와 Secret Manager입니다.

```bash
cp deploy/gcp/runtime.env.example deploy/gcp/runtime.env
./deploy/gcp/bootstrap.sh deploy/gcp/runtime.env

# Cloud SQL, Memorystore와 secret version을 준비한 뒤 실행
./deploy/gcp/deploy.sh deploy/gcp/runtime.env
```

- 배포 절차: `deploy/gcp/README.md`
- Google Cloud와 네이버 클라우드 선택 근거: `docs/cloud-deployment-decision.md`
- GitHub 수동 배포: `.github/workflows/gcp-deploy.yml`

현재 신경망 학습은 브라우저 TensorFlow.js에서 실행되므로 API 서버에는 GPU가 필요하지 않습니다. 서버 기반 대규모 이미지·LLM 학습을 추가할 때는 API와 분리된 Vertex AI Custom Job 또는 격리된 GPU 작업으로 확장합니다.

## 현재 기능

- Dense + ReLU, Tanh, Sigmoid 블록 추가
- 은닉층 삭제 및 순서 변경
- 뉴런 수 1-32 조절
- XOR, 원형, 선형 분류 데이터
- 데이터 개수와 노이즈 조절
- SGD, Momentum, RMSProp, Adam
- 실제 forward pass / backpropagation
- 실시간 결정경계
- 선택 입력점의 뉴런 활성화와 연결 가중치
- Train / validation loss 곡선
- Train / validation accuracy
- MLP, CNN, RNN, GAN 모델 패밀리 템플릿
- CNN: Conv2D, Conv2DTranspose, pooling, flatten, global average pooling
- RNN: SimpleRNN, LSTM, GRU, Embedding
- 공통: Dense, Dropout, Batch Normalization, Reshape, Activation
- 13개 activation 함수
- 각 레이어의 tensor shape 실시간 검증
- CNN/RNN/GAN TensorFlow.js 모델 compile 및 파라미터 계산
- GAN Generator / Discriminator branch 개별 편집
- CNN 8x8 선 방향 이미지 분류 실시간 학습
- RNN 12-step 상승/하락 시계열 분류 실시간 학습
- GAN 2차원 원형 데이터 adversarial training
- CNN 레이어별 실제 feature map 및 채널 활성값
- RNN 입력 시계열과 time-step별 hidden state
- GAN 고정 noise 샘플의 Generator / Discriminator 레이어 활성값
- 검사 샘플과 레이어 선택, activation 통계 및 histogram
- GAN 목표 분포와 생성 샘플 실시간 비교
- 5단계 Dataset Setup Wizard: Source, Schema, Process, Split, Inspect
- CSV 표 데이터 업로드와 다중 feature / target 컬럼 매핑
- 이미지 폴더 업로드와 resize / grayscale / pixel normalization
- 시계열 CSV 업로드와 다중 signal, timestamp, sequence window 설정
- Train / validation / test 분할과 고정 random seed
- Train 데이터로만 결측치 대체 및 scaling 통계 계산
- 표/이미지 stratified split과 시계열 chronological split
- 행 수, 클래스 수, 결측치, Tensor shape, 데이터 미리보기 검사
- 업로드 데이터를 실제 MLP/CNN/RNN 학습 세션에 연결
- 가중치 hover 시 `activation x weight`, bias, `z`, activation output 표시
- CPU, RAM, GPU, VRAM 또는 unified memory 실시간 모니터
- TensorFlow.js backend, tensor 개수, tensor memory, JS heap 표시
- 실제 계정 로그인과 대학별 tenant 격리
- HttpOnly 세션 쿠키, CSRF 검증, 인증 요청 rate limit
- 대학 관리자·교수·학생 역할 기반 접근 제어
- 대학 가입 코드와 강좌 가입 코드
- 강좌와 과제 생성, 현재 실험을 과제 시작 템플릿으로 저장
- 학생 실험 프로젝트 버전 저장과 과제 제출
- 모델 패밀리와 목표 accuracy 자동 조건 검사
- 교수 점수·피드백 입력과 학생 제출 이력
- SQLite 기반 강좌·과제·프로젝트·제출 영구 저장
- PostgreSQL `DATABASE_URL` 전환
- 교수·학생 이메일 초대와 강좌 자동 배정
- 강좌 학생 명단, 제출 수, 이메일 인증·로그인 방식 확인
- 이메일 인증, 인증 메일 재발송, 비밀번호 재설정
- SMTP 발송과 로컬 JSONL 개발 메일함
- tenant 감사 로그
- 대학별 OIDC 공급자 설정과 Authorization Code callback
- LTI 1.3 OIDC login initiation, signed launch, context-to-course 매핑
- LTI NRPS 학생·교수 명단 페이지네이션 동기화
- LTI AGS LineItem 자동 생성과 교수 채점 결과 역전송
- LTI service token의 Client Secret Basic·Private Key JWT 인증
- OIDC/LTI 공급자 편집·활성화·비활성화
- FastAPI/Uvicorn ASGI API 서버와 선택적 다중 worker 실행
- Redis 기반 이메일·NRPS·AGS 비동기 작업 큐
- 작업 상태, 재시도 횟수, 결과와 오류의 PostgreSQL/SQLite 영구 저장
- 교수 화면의 백그라운드 작업 상태 확인과 완료 대기
- 민감한 큐 payload 암호화 및 성공 후 본문 제거
- Alembic 데이터베이스 revision 관리 기반
- 관리자·교수 TOTP MFA와 1회용 복구 코드
- MFA 로그인 챌린지 만료·재사용 차단과 감사 로그
- 환경변수 또는 `*_FILE` 기반 Secret Manager/Docker secret 로딩
- 모든 API 응답의 `X-Request-ID`와 JSON 구조화 access log
- Prometheus 요청 수·지연시간·진행 중 요청·작업 상태 metric
- API 오류율·p95 지연시간·백그라운드 작업 실패 경보 규칙
- Caddy HTTPS reverse proxy 로컬 배포 오버레이
- Cloud Run API·Worker Pool·migration job 배포 스크립트
- GitHub Workload Identity Federation 기반 수동 배포 workflow
- Worker `/healthz`·`/readyz`와 일시 장애 재시도 backoff
- Moodle·Canvas·Blackboard LTI 공급자 유형 감지와 연결 점검 작업
- LMS endpoint, 서비스 자격증명, JWKS 공개키, OIDC discovery 검사

## 사용자 데이터

업로드 파일은 서버로 전송하지 않고 현재 브라우저 메모리에서 전처리합니다.

### CSV 표 데이터

- 숫자 feature 열 2개 이상
- binary target 열 1개
- 모든 선택 feature를 MLP 학습에 사용
- 결정경계에 표시할 X/Y feature를 별도로 선택
- 표시하지 않는 feature는 Train 중앙값으로 고정
- Stratified random, random, chronological 분할 선택
- 샘플: `samples/tabular_binary.csv`

### 이미지 폴더

다음 구조로 두 개 class 폴더를 준비합니다.

```text
dataset/
  class_a/
    image_001.png
  class_b/
    image_002.png
```

- 8, 16, 28, 32 크기 선택
- grayscale 1채널 변환
- `0~1` 또는 `-1~1` pixel normalization
- 클래스 비율을 유지하는 stratified train / validation / test 분할
- CNN 입력 shape와 자동 연결

### 시계열 CSV

- 숫자 signal 열 1개 이상
- binary target 열 1개
- 선택적 timestamp 또는 step 열
- 8, 12, 16, 24 step window
- stride 1, 2, 4, 8
- 시간순 chronological train / validation / test 분할
- 시계열 행은 무작위로 섞지 않음
- RNN/LSTM/GRU 입력 shape와 자동 연결
- 샘플: `samples/time_series_binary.csv`

현재 사용자 데이터 학습은 이진 분류를 지원합니다. Wizard의 다중 분류와 회귀 항목은 지원 범위를 오해하지 않도록 비활성 상태로 표시합니다.

## 교육 운영 MVP

상단 `수업 운영` 버튼에서 대학 수업 흐름을 시험할 수 있습니다.

### 대학 관리자·교수

- 새 대학 워크스페이스 개설
- 대학 가입 코드 확인
- 강좌 생성과 강좌별 학생 가입 코드 발급
- 강좌명, 강좌 코드, 학기 설정
- 과제 설명, 마감일, 필수 모델 패밀리, 목표 validation accuracy 설정
- 현재 신경망 구조를 과제 시작 템플릿으로 포함
- 학생 제출 결과와 자동 조건 검사 확인
- 0-100점 점수와 교수 피드백 저장
- 인증 앱 TOTP MFA 활성화·해제
- 복구 코드 발급과 1회 사용

### 학생

- 대학 가입 코드로 계정 생성
- 강좌 가입 코드로 수업 참여
- 현재 신경망 구조, optimizer, 데이터 설정, 학습 지표를 프로젝트로 저장
- 같은 프로젝트의 여러 버전 저장
- 과제 시작 템플릿 불러오기
- 현재 실험을 과제에 제출
- 제출 시도, 점수와 교수 피드백 확인

교육 운영 데이터는 `.data/neural_blocks.db` SQLite 데이터베이스에 저장됩니다. 모든 강좌·과제·프로젝트·제출 쿼리는 로그인 사용자의 `tenant_id`로 제한되며, 학생에게는 대학·강좌 가입 코드가 다시 노출되지 않습니다.

비밀번호는 PBKDF2-HMAC-SHA256으로 해시하고 세션 원문은 데이터베이스에 저장하지 않습니다. 브라우저 세션은 JavaScript가 읽을 수 없는 HttpOnly 쿠키를 사용하며, 데이터 변경 API는 별도 CSRF 토큰을 확인합니다.

신규 비밀번호 계정은 이메일 인증 전까지 강좌 데이터 변경이 차단됩니다. SMTP 환경변수가 없으면 `.data/mail-outbox.jsonl`에 메일이 기록됩니다. 로컬 개발에서는 응답과 UI에 검증 토큰이 표시되지만 운영에서는 반드시 `NBL_EXPOSE_DEV_TOKENS=0`으로 설정해야 합니다.

### 관리자·교수 MFA

`수업 운영 > 계정 보안`에서 인증 앱에 Secret을 등록하고 6자리 TOTP를 확인하면 MFA가 활성화됩니다.

- MFA 활성화 후 비밀번호 로그인은 5분짜리 MFA 챌린지를 먼저 발급합니다.
- TOTP 또는 아직 사용하지 않은 복구 코드가 확인돼야 HttpOnly 세션 쿠키가 생성됩니다.
- 복구 코드는 활성화 시 한 번만 표시되고 각 코드도 한 번만 사용할 수 있습니다.
- MFA Secret은 `NBL_MFA_KEY`로 Fernet 암호화해 DB에 저장합니다.
- `NBL_MFA_KEY`를 잃거나 임의로 교체하면 기존 MFA Secret을 복호화할 수 없습니다.
- OIDC/LTI 계정 MFA는 대학 Identity Provider에서 관리하며 로컬 TOTP 설정 대상에서 제외합니다.

### PostgreSQL

`NBL_DATABASE_URL`이 있으면 PostgreSQL을 사용하고, 없으면 `NBL_DATABASE_PATH` 또는 `.data/neural_blocks.db` SQLite를 사용합니다.

```bash
export NBL_DATABASE_URL='postgresql://user:password@host:5432/neural_blocks'
export NBL_BASE_URL='https://ai-lab.example.edu'
export NBL_SECURE_COOKIES=1
export NBL_EXPOSE_DEV_TOKENS=0
```

스키마를 현재 Alembic revision으로 맞춥니다.

```bash
.venv/bin/python migrate.py
```

기존 데이터베이스는 현재 애플리케이션 스키마를 먼저 보강한 뒤 Alembic revision을 적용합니다. 운영 배포에서는 애플리케이션 인스턴스를 교체하기 전에 백업을 생성하고 이 명령을 별도 migration job으로 한 번 실행해야 합니다.

### Secret 파일

민감한 설정은 직접 환경변수 대신 같은 이름의 `*_FILE` 변수로 파일 경로를 지정할 수 있습니다. 직접 값이 설정되어 있으면 그 값이 우선합니다.

```bash
export NBL_DATABASE_URL_FILE=/run/secrets/database_url
export NBL_REDIS_URL_FILE=/run/secrets/redis_url
export NBL_MFA_KEY_FILE=/run/secrets/mfa_key
export NBL_JOB_PAYLOAD_KEY_FILE=/run/secrets/job_payload_key
export NBL_SMTP_PASSWORD_FILE=/run/secrets/smtp_password
export NBL_LTI_PRIVATE_KEY_FILE=/run/secrets/lti_private_key
```

Google Secret Manager, 네이버 클라우드 Secret Manager 또는 Docker secret에서 파일이나 환경변수로 주입하고, secret 원문이나 `secrets/` 디렉터리는 Git에 추가하지 않습니다.

### 비동기 작업

운영에서는 API 프로세스와 Redis worker를 분리합니다.

```bash
export NBL_JOB_MODE=redis
export NBL_REDIS_URL='redis://127.0.0.1:6379/0'
export NBL_JOB_PAYLOAD_KEY='Fernet-compatible-key'

.venv/bin/python run_server.py --bind 0.0.0.0 --port 8080 --workers 2
.venv/bin/python job_worker.py
```

키는 다음처럼 생성합니다.

```bash
.venv/bin/python -c \
  "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

API는 이메일 발송, LMS 명단 동기화, LMS 성적 전송 요청을 DB에 `queued` 상태로 기록하고 Redis에 전달합니다. 워커는 작업을 `running`, `succeeded`, `failed`로 갱신하며 실패 작업을 설정된 최대 횟수까지 재시도합니다. Redis를 사용하지 않는 로컬 실행은 작업을 같은 프로세스에서 즉시 처리하는 `inline` 모드로 동작합니다.

### 로그와 Prometheus

API는 요청마다 `X-Request-ID`를 생성하거나 유효한 클라이언트 값을 유지하고, stdout에 JSON 한 줄 로그를 기록합니다. 로그에는 method, route, status, duration, client IP와 request ID가 포함되며 query string과 요청 본문은 기록하지 않습니다.

`NBL_METRICS_TOKEN`이 설정되면 `/metrics`는 다음 Bearer 인증을 요구합니다.

```bash
curl \
  -H "Authorization: Bearer ${NBL_METRICS_TOKEN}" \
  http://127.0.0.1:8770/metrics
```

`docker-compose.monitoring.yml`은 Prometheus `3.13.1`을 실행하고 다음 경보 규칙을 로드합니다.

- 10분 동안 API 5xx 비율 5% 초과
- 10분 동안 API p95 응답시간 2초 초과
- 실패한 백그라운드 작업이 15분 동안 존재

### 이메일

```bash
export NBL_SMTP_HOST='smtp.example.edu'
export NBL_SMTP_PORT=587
export NBL_SMTP_USER='neural-blocks'
export NBL_SMTP_PASSWORD='secret'
export NBL_SMTP_FROM='no-reply@example.edu'
export NBL_SMTP_TLS=1
```

### OIDC

관리자 화면에서 issuer, client ID, authorization endpoint, token endpoint, JWKS URI와 client secret 환경변수 이름을 등록합니다. Client secret 값 자체는 DB에 저장하지 않습니다.

```text
Callback URL: https://서비스주소/api/auth/oidc/callback
Login start:  https://서비스주소/api/auth/oidc/start
```

OIDC ID Token은 공급자의 JWKS로 서명, issuer, audience, 만료, nonce를 검증합니다.

### LTI 1.3

LMS 플랫폼에는 다음 Tool URL을 등록합니다.

```text
OIDC login initiation: https://서비스주소/api/auth/lti/login
Launch redirect URI:   https://서비스주소/api/auth/lti/launch
```

LTI launch는 서명된 ID Token, nonce, deployment ID, LTI version과 message type을 확인하고 LTI context를 내부 강좌에 매핑합니다. Launch의 NRPS·AGS service claim은 강좌 연결 정보에 저장됩니다.

- 교수 화면의 `LMS 명단 동기화`는 작업을 큐에 넣고 NRPS Membership Container의 모든 페이지를 읽어 교수·학생 계정과 강좌 배정을 갱신합니다.
- 비활성 또는 명단에서 사라진 LMS 사용자는 해당 강좌 배정에서 제외됩니다.
- 채점이 완료된 제출은 `LMS로 성적 전송` 작업을 큐에 넣고 AGS LineItem을 생성하거나 기존 LineItem을 재사용한 뒤 `/scores`로 전달합니다.
- 서비스 토큰은 `client_secret_basic`과 `private_key_jwt`를 지원합니다. 운영 LMS에서는 플랫폼 등록 방식에 맞는 인증 방식을 선택해야 합니다.
- 관리자 화면의 `연결 점검`은 Moodle·Canvas·Blackboard 유형을 감지하고 endpoint URL, 서비스 secret, JWKS 공개키, 선택적 OIDC discovery를 백그라운드 작업으로 검사합니다.
- 점검 결과에는 LMS에 등록할 OIDC login initiation URL, launch redirect URI와 target link URI가 포함됩니다.
- 이 점검은 공개 설정과 키 준비 상태를 확인합니다. 실제 launch·NRPS·AGS 상호운용은 해당 대학의 테스트 LMS에서 Client ID, Deployment ID와 서비스 자격증명을 발급받아 실행해야 합니다.

Private Key JWT 예시:

```bash
export NBL_LTI_PRIVATE_KEY="$(cat /run/secrets/lti-private-key.pem)"
```

참조 규격:

- [OpenID Connect Core 1.0](https://openid.net/specs/openid-connect-core-1_0.html)
- [1EdTech LTI 1.3 Core](https://www.imsglobal.org/spec/lti/v1p3/)
- [1EdTech Names and Role Provisioning Services 2.0](https://www.imsglobal.org/spec/lti-nrps/v2p0/)
- [1EdTech Assignment and Grade Services 2.0](https://www.imsglobal.org/spec/lti-ags/v2p0/)
- [1EdTech Security Framework](https://www.imsglobal.org/spec/security/v1p0/)

### 운영 전 추가 보강

현재 백엔드는 파일럿과 제한된 대학 검증을 위한 ASGI/worker 기반입니다. 유료 대학 서비스 운영 전에는 관리형 PostgreSQL 백업·복구, Redis 고가용성, 실제 도메인 인증서, 운영 SMTP, 관리자 MFA 의무화 정책, 세션 강제 종료, 감사 로그 보존·내보내기, tenant 침투 테스트, 실제 Moodle·Canvas·Blackboard 인증 상호운용, CI/CD와 부하 테스트가 추가로 필요합니다.

사용자가 업로드한 CSV와 이미지 원본은 실험 Snapshot에 포함하지 않습니다. Snapshot에는 모델 구조, 학습 설정, 데이터 요약과 지표만 저장되며 원본 데이터는 복원 시 다시 선택해야 합니다.

## 디바이스 성능 측정

FastAPI 서버가 OS 값과 브라우저 값을 결합합니다.

- macOS: `top`, `IOAccelerator`
- NVIDIA GPU: `nvidia-smi`
- Windows/Linux: `psutil` 사용 권장
- 브라우저: TensorFlow.js `tf.memory()`, backend, JS heap

Windows/Linux에서 더 정확한 CPU/RAM 측정을 사용하려면 설치합니다.

```bash
python3 -m pip install -r requirements.txt
```

표준 브라우저는 시스템 전체 GPU 사용률과 실제 VRAM을 직접 제공하지 않습니다. OS bridge가 지원되지 않으면 UI thread 부하, JS heap, TensorFlow.js tensor memory만 표시하며 해당 값을 시스템 전체 사용률로 표시하지 않습니다.

## 모델 패밀리 실행 범위

### MLP

현재 실제 학습 엔진까지 연결되어 있습니다.

- 블록 수정
- 역전파
- optimizer
- 결정경계
- 활성화
- train / validation 지표

### CNN / RNN / GAN

레이어 편집 결과를 실제 TensorFlow.js 모델과 학습 세션에 연결합니다.

- 레이어 카탈로그
- 레이어 추가, 삭제, 순서 변경
- 레이어 파라미터 수정
- tensor shape propagation
- 잘못된 shape 조합 차단
- TensorFlow.js 모델 생성
- 실제 파라미터 수 계산
- GAN branch별 모델 생성
- CNN/RNN `model.fit()` 기반 분류 학습
- GAN Generator/Discriminator 개별 optimizer 기반 적대적 학습
- 실제 loss 및 accuracy 실시간 표시
- 레이어 구조를 유지한 가중치 초기화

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

은닉층이 있는 신경망의 손실 함수는 수십에서 수천 차원의 파라미터 공간에 존재합니다. 이를 하나의 고정된 3D 표면이라고 표시하면 실제 학습과 다른 그림이 됩니다.

이 MVP에서는 다음 정보를 직접 시각화합니다.

- 입력 공간의 실제 결정경계
- 각 레이어의 실제 활성화
- 실제 연결 가중치의 부호와 크기
- hover한 연결의 현재 forward 계산식
- 실제 train / validation loss
- 학습 중 디바이스 및 TensorFlow.js 메모리 변화

추후 3D 기능은 `두 파라미터 고정 slice`, `PCA trajectory`, `loss landscape projection`처럼 표현 방식을 명시한 별도 모듈로 추가하는 것이 맞습니다.

## 검증

```bash
npm run test:all
```

`test.mjs`는 선형, XOR, 원형 데이터에서 학습 전후 손실 감소와 validation accuracy를 확인합니다.

`data-pipeline-test.mjs`는 CSV parsing, 다중 feature, Train-only scaling, 명시적 train/validation/test 분할, binary label mapping, timestamp 정렬, 시계열 window, 이미지 폴더 label 구조를 검증합니다.

`education-api-test.mjs`는 API 클라이언트의 same-origin 요청, CSRF 헤더, MFA, LMS 공급자 점검과 서버 오류 변환을 검증합니다.

`backend_test.py`는 계정 생성과 로그인, 두 대학 tenant 격리, TOTP MFA·복구 코드, 학생의 대학·강좌 가입, 프로젝트 버전, 제출 자동 검사, NRPS 명단 반영, AGS 성적 전송 계획과 공급자 업데이트를 검증합니다.

`server_api_test.py`는 실제 HTTP 서버에서 HttpOnly·SameSite 세션 쿠키, CSRF 차단, 레거시 MFA 로그인, 공급자 수정, LTI 강좌 연결 조회, 모의 LMS를 사용한 NRPS 동기화·AGS 성적 전송과 인증 세션 종료를 검증합니다.

`asgi_test.py`는 FastAPI 포트의 인증·MFA·request ID·Prometheus·정적 파일 보호·상태 응답과 비동기 공급자 점검·NRPS·AGS 흐름을 검증합니다.

`job_queue_test.py`는 암호화된 작업 payload, 성공 후 본문 제거, tenant 범위 조회, 재시도와 최종 실패 상태를 검증합니다.

`job_worker_test.py`는 worker liveness/readiness 응답, 복구된 작업 수, 연속 오류에 따른 readiness 저하와 정상 작업 후 회복을 검증합니다.

`migration_test.py`는 빈 SQLite 데이터베이스의 스키마 초기화와 Alembic revision 적용을 검증합니다.

`config_secrets_test.py`는 직접 환경변수 우선순위, `*_FILE` secret 로딩, 오류 메시지의 경로 비노출과 로컬 MFA 키 지속성을 검증합니다.

`lms_interop_test.py`는 모의 Canvas JWKS·OIDC discovery를 사용해 공급자 준비 상태와 실패한 공개키 응답을 검증합니다.

`federation_test.py`는 OIDC/LTI authorization URL, LTI claim, RSA 서명 ID Token, nonce, Private Key JWT 토큰 인증, NRPS 페이지네이션, AGS LineItem·Score 요청을 확인합니다. PyJWT crypto 의존성이 없으면 서명 검증 테스트만 건너뜁니다.

`postgres_test.py`는 `NBL_TEST_POSTGRES_URL`이 있을 때 PostgreSQL 스키마, 이메일 인증, TOTP MFA 로그인, 강좌, 교수 초대, 명단, LTI 공급자 설정을 실제 DB에서 검증합니다.

```bash
NBL_TEST_POSTGRES_URL='postgresql://postgres:password@127.0.0.1:5432/testdb' \
NBL_TEST_POSTGRES_RESET=1 \
.venv/bin/python postgres_test.py
```

`catalog-test.mjs`는 다음을 검증합니다.

- MLP, CNN, RNN 모델의 실제 TensorFlow.js 생성
- 모든 activation 함수 compile
- GAN Generator / Discriminator 생성
- 입력과 출력 tensor shape
- 파라미터 수

`tf-training-test.mjs`는 CNN/RNN의 실제 손실 감소와 validation accuracy, 레이어별 activation snapshot, 업로드 RNN의 명시적 chronological tensor split, GAN Generator/Discriminator의 activation shape와 유한한 loss, 학습 중 모델 교체 시 지연된 메모리 해제를 검증합니다.

`server_test.py`는 CPU/RAM/GPU 시스템 metric 응답 구조와 값 범위를 검증합니다.
