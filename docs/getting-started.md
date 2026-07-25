# 설치 및 실행

[문서 목차](README.md) | [프로젝트 README](../README.md)

## 로컬 실행

의존성을 설치한 뒤 FastAPI/Uvicorn 서버를 실행합니다.

```bash
npm install
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
npm run serve
```

브라우저에서 다음 주소를 엽니다.

```text
http://127.0.0.1:8770
```

개발 중 자동 재시작이 필요하면 다음 명령을 사용합니다.

```bash
.venv/bin/python run_server.py --bind 127.0.0.1 --port 8770 --reload
```

기존 `ThreadingHTTPServer` 구현은 회귀 검증용으로만 유지합니다.

```bash
.venv/bin/python run_server.py --legacy --bind 127.0.0.1 --port 8770
```

## Docker + PostgreSQL + Redis

```bash
docker compose up -d --build
docker compose logs -f app worker
```

Compose는 다음 서비스를 함께 실행합니다.

- PostgreSQL 16
- Redis 7
- 일회성 Alembic migration job
- FastAPI 애플리케이션
- 백그라운드 worker

운영 환경에서는 `docker-compose.yml`의 개발용 비밀번호와 payload 암호화 키를 사용하지 않습니다. `.env.example`을 기준으로 Secret Manager 또는 배포 플랫폼의 비밀 환경변수를 연결해야 합니다.

## 로컬 HTTPS와 Prometheus

```bash
docker compose \
  -f docker-compose.yml \
  -f docker-compose.https.yml \
  -f docker-compose.monitoring.yml \
  up -d --build
```

- HTTPS: `https://localhost:8443`
- HTTP redirect: `http://localhost:8081`
- Prometheus: `http://127.0.0.1:9090`

로컬 Caddy는 내부 CA 인증서를 사용하고 HSTS를 보내지 않습니다. 실제 도메인에서는 `Caddyfile.production.example`을 기준으로 `NBL_DOMAIN`을 설정합니다.

## Google Cloud 운영 배포

첫 유료 대학 파일럿의 현재 권장 구성은 다음과 같습니다.

- Cloud Run API
- Cloud Run Worker Pool
- Cloud Run migration job
- Cloud SQL PostgreSQL
- Memorystore Redis
- Secret Manager

```bash
cp deploy/gcp/runtime.env.example deploy/gcp/runtime.env
./deploy/gcp/bootstrap.sh deploy/gcp/runtime.env

# Cloud SQL, Memorystore, secret version을 준비한 뒤 실행
./deploy/gcp/deploy.sh deploy/gcp/runtime.env
```

관련 문서:

- [Google Cloud 배포 절차](../deploy/gcp/README.md)
- [Google Cloud와 네이버 클라우드 선택 근거](cloud-deployment-decision.md)
- GitHub 수동 배포 workflow: `../.github/workflows/gcp-deploy.yml`

현재 신경망 학습은 브라우저 TensorFlow.js에서 실행되므로 API 서버에는 GPU가 필요하지 않습니다. 서버 기반 대규모 이미지·LLM 학습은 API와 분리된 GPU 작업으로 확장해야 합니다.
