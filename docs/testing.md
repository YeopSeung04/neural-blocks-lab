# 테스트

[문서 목차](README.md) | [프로젝트 README](../README.md)

## 전체 테스트

```bash
npm run test:all
```

## 학습 엔진

### `test.mjs`

- 선형, XOR, 원형 데이터
- 학습 전후 손실 감소
- validation accuracy
- 업로드 MLP 데이터 분할과 학습

### `catalog-test.mjs`

- MLP, CNN, RNN TensorFlow.js 모델 생성
- 모든 activation 함수 compile
- GAN Generator / Discriminator 생성
- 입력과 출력 tensor shape
- 파라미터 수

### `tf-training-test.mjs`

- CNN/RNN 실제 손실 감소
- validation accuracy
- 레이어별 activation snapshot
- 업로드 RNN의 chronological tensor split
- GAN Generator/Discriminator activation shape
- 유한한 Generator/Discriminator loss
- 학습 중 모델 교체 시 지연된 메모리 해제

## 데이터

### `data-pipeline-test.mjs`

- CSV parsing
- 여러 feature
- Train-only scaling
- 명시적 train/validation/test 분할
- binary label mapping
- timestamp 정렬
- 시계열 window
- 이미지 폴더 label 구조

## 프런트엔드 API 클라이언트

### `education-api-test.mjs`

- Same-origin 요청
- CSRF 헤더
- MFA API
- LMS 공급자 점검
- 서버 오류 변환

## 백엔드

### `backend_test.py`

- 계정 생성과 로그인
- 두 대학 tenant 격리
- TOTP MFA와 복구 코드
- 대학·강좌 가입
- 프로젝트 버전과 제출
- 자동 과제 조건 검사
- NRPS 명단 반영
- AGS 성적 전송 계획
- 공급자 업데이트

### `server_api_test.py`

- 실제 HTTP 서버
- HttpOnly·SameSite 세션 쿠키
- CSRF 차단
- 레거시 MFA 로그인
- 공급자 수정
- LTI 강좌 연결 조회
- 모의 LMS NRPS·AGS
- 인증 세션 종료

### `asgi_test.py`

- FastAPI 인증과 MFA
- request ID와 Prometheus
- 정적 파일 보호
- 상태 응답
- 비동기 공급자 점검
- NRPS와 AGS 흐름

## 작업 큐와 Worker

### `job_queue_test.py`

- 암호화된 payload
- 성공 후 본문 제거
- tenant 범위 조회
- 재시도와 최종 실패

### `job_worker_test.py`

- Worker liveness/readiness
- 복구된 작업 수
- 연속 오류에 따른 readiness 저하
- 정상 작업 후 회복

## 데이터베이스와 설정

### `migration_test.py`

- 빈 SQLite 데이터베이스 초기화
- Alembic revision 적용

### `config_secrets_test.py`

- 직접 환경변수 우선순위
- `*_FILE` secret 로딩
- 오류 메시지의 경로 비노출
- 로컬 MFA 키 지속성

### `postgres_test.py`

`NBL_TEST_POSTGRES_URL`이 있을 때 실제 PostgreSQL을 검증합니다.

```bash
NBL_TEST_POSTGRES_URL='postgresql://postgres:password@127.0.0.1:5432/testdb' \
NBL_TEST_POSTGRES_RESET=1 \
.venv/bin/python postgres_test.py
```

검증 범위:

- PostgreSQL 스키마
- 이메일 인증
- TOTP MFA 로그인
- 강좌와 교수 초대
- 학생 명단
- LTI 공급자 설정

## OIDC와 LTI

### `lms_interop_test.py`

- 모의 Canvas JWKS
- OIDC discovery
- 공급자 준비 상태
- 실패한 공개키 응답

### `federation_test.py`

- OIDC/LTI authorization URL
- LTI claim
- RSA 서명 ID Token
- nonce
- Private Key JWT
- NRPS 페이지네이션
- AGS LineItem과 Score 요청

PyJWT crypto 의존성이 없으면 서명 검증 테스트만 건너뜁니다.

## 시스템 자원

### `server_test.py`

- CPU/RAM/GPU metric 응답 구조
- 측정값 범위
