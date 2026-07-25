# 플랫폼 운영

[문서 목차](README.md) | [프로젝트 README](../README.md)

## PostgreSQL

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

운영 배포에서는 애플리케이션 인스턴스를 교체하기 전에 데이터베이스 백업을 생성하고 migration을 별도 job으로 한 번 실행합니다.

## Secret 파일

민감한 설정은 직접 환경변수 대신 같은 이름의 `*_FILE` 변수로 파일 경로를 지정할 수 있습니다. 직접 값이 설정되어 있으면 직접 값이 우선합니다.

```bash
export NBL_DATABASE_URL_FILE=/run/secrets/database_url
export NBL_REDIS_URL_FILE=/run/secrets/redis_url
export NBL_MFA_KEY_FILE=/run/secrets/mfa_key
export NBL_JOB_PAYLOAD_KEY_FILE=/run/secrets/job_payload_key
export NBL_SMTP_PASSWORD_FILE=/run/secrets/smtp_password
export NBL_LTI_PRIVATE_KEY_FILE=/run/secrets/lti_private_key
```

Secret Manager, Docker secret 또는 배포 플랫폼 환경변수로 주입합니다. secret 원문이나 `secrets/` 디렉터리는 Git에 추가하지 않습니다.

## 비동기 작업

운영에서는 API와 Redis worker를 분리합니다.

```bash
export NBL_JOB_MODE=redis
export NBL_REDIS_URL='redis://127.0.0.1:6379/0'
export NBL_JOB_PAYLOAD_KEY='Fernet-compatible-key'

.venv/bin/python run_server.py --bind 0.0.0.0 --port 8080 --workers 2
.venv/bin/python job_worker.py
```

Fernet 키 생성:

```bash
.venv/bin/python -c \
  "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

큐 작업:

- 이메일 발송
- LMS 명단 동기화
- LMS 성적 전송
- LMS 공급자 연결 점검

작업 상태는 `queued`, `running`, `succeeded`, `failed`로 관리합니다. 실패 작업은 설정된 횟수까지 재시도하며, 민감한 payload는 암호화하고 성공 후 본문을 제거합니다.

Redis를 사용하지 않는 로컬 실행은 같은 프로세스에서 처리하는 `inline` 모드로 동작합니다.

## 로그와 Prometheus

API는 요청마다 `X-Request-ID`를 생성하거나 유효한 클라이언트 값을 유지합니다.

JSON 로그에는 다음 정보가 포함됩니다.

- method
- route
- status
- duration
- client IP
- request ID

Query string과 요청 본문은 기록하지 않습니다.

`NBL_METRICS_TOKEN`이 설정되면 `/metrics`는 Bearer 인증을 요구합니다.

```bash
curl \
  -H "Authorization: Bearer ${NBL_METRICS_TOKEN}" \
  http://127.0.0.1:8770/metrics
```

Prometheus 경보:

- 10분 동안 API 5xx 비율 5% 초과
- 10분 동안 API p95 응답시간 2초 초과
- 실패한 백그라운드 작업이 15분 동안 존재

## 이메일

```bash
export NBL_SMTP_HOST='smtp.example.edu'
export NBL_SMTP_PORT=587
export NBL_SMTP_USER='neural-blocks'
export NBL_SMTP_PASSWORD='secret'
export NBL_SMTP_FROM='no-reply@example.edu'
export NBL_SMTP_TLS=1
```

SMTP 환경변수가 없으면 개발 메일은 `.data/mail-outbox.jsonl`에 기록됩니다.

## 운영 전 보강 항목

- 관리형 PostgreSQL 자동 백업과 복구 훈련
- Redis 고가용성
- 실제 도메인과 공개 인증서
- 운영 SMTP
- 관리자 MFA 의무화 정책
- 세션 강제 종료
- 감사 로그 보존과 내보내기
- Tenant 침투 테스트
- 실제 Moodle·Canvas·Blackboard 상호운용 테스트
- CI/CD와 부하 테스트

클라우드 구성은 [클라우드 배포 선택](cloud-deployment-decision.md)을 참고합니다.
