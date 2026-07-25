# Google Cloud production deployment

이 디렉터리는 Neural Blocks Lab을 다음 구조로 배포합니다.

- Cloud Run service: FastAPI와 정적 프런트엔드
- Cloud Run worker pool: Redis 백그라운드 작업
- Cloud Run job: Alembic 데이터베이스 migration
- Cloud SQL for PostgreSQL: 사용자, 강좌, 과제, 제출, 감사 로그
- Memorystore: 작업 큐와 인증 rate limit
- Secret Manager: DB URL, Redis URL, MFA/작업 암호화 키, metric 토큰
- Artifact Registry: 애플리케이션 컨테이너 이미지

Cloud SQL, Memorystore, VPC는 과금과 네트워크 범위를 결정하므로
스크립트가 자동 생성하지 않습니다. 먼저 Google Cloud 콘솔 또는 조직의
Terraform 저장소에서 생성한 뒤 이 배포 구성을 사용합니다.

## 1. 사전 준비

- 결제가 연결된 Google Cloud 프로젝트
- `gcloud` CLI와 Docker
- 서울 리전 `asia-northeast3`의 VPC와 subnet
- private IP가 설정된 PostgreSQL 16 Cloud SQL
- 같은 VPC의 Memorystore Redis

Cloud SQL 연결 문자열은 Unix socket을 사용합니다.

```text
postgresql://USER:URL_ENCODED_PASSWORD@/neural_blocks?host=/cloudsql/PROJECT:REGION:INSTANCE
```

Memorystore 연결 문자열은 다음 형태입니다.

```text
redis://PRIVATE_REDIS_IP:6379/0
```

## 2. IAM과 Secret 컨테이너

```bash
cp deploy/gcp/runtime.env.example deploy/gcp/runtime.env
# runtime.env의 프로젝트, 네트워크, 서비스 이름을 수정

./deploy/gcp/bootstrap.sh deploy/gcp/runtime.env
```

`bootstrap.sh`는 API 활성화, Artifact Registry, runtime/deploy service
account, Secret Manager secret 컨테이너와 선택적 GitHub Workload Identity
Federation을 설정합니다. Cloud SQL과 Memorystore는 만들지 않습니다.

## 3. Secret 버전 등록

민감값은 셸 기록이나 저장소에 남기지 말고 표준 입력으로 추가합니다.

```bash
read -rsp "Database URL: " VALUE
printf %s "$VALUE" | gcloud secrets versions add \
  neural-blocks-database-url --data-file=-
unset VALUE

read -rsp "Redis URL: " VALUE
printf %s "$VALUE" | gcloud secrets versions add \
  neural-blocks-redis-url --data-file=-
unset VALUE
```

다음 secret에도 활성 버전이 필요합니다.

- `neural-blocks-job-payload-key`
- `neural-blocks-mfa-key`
- `neural-blocks-metrics-token`
- 선택적 `neural-blocks-smtp-password`

두 Fernet 키는 서로 다른 값을 사용합니다.

```bash
python3 -c \
  "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

## 4. 수동 배포

```bash
./deploy/gcp/deploy.sh deploy/gcp/runtime.env
```

배포 순서는 고정되어 있습니다.

1. linux/amd64 컨테이너 빌드와 Artifact Registry push
2. migration job 배포와 완료 대기
3. 공개 Cloud Run API 배포
4. Cloud Run worker pool 1인스턴스 배포

Migration이 실패하면 API와 worker의 새 revision 배포가 시작되지 않습니다.

## 5. GitHub Actions

`.github/workflows/gcp-deploy.yml`은 자동 push 배포가 아니라
`workflow_dispatch` 수동 실행만 허용합니다.

GitHub production environment에 다음 secret을 등록합니다.

- `GCP_WIF_PROVIDER`
- `GCP_DEPLOY_SERVICE_ACCOUNT`

나머지 값은 같은 environment의 repository variable로 등록하며 이름은
`runtime.env.example`과 같습니다. 실제 애플리케이션 secret 값은 GitHub에
저장하지 않고 Google Secret Manager 이름만 등록합니다.

## 6. 운영 전 변경

- 파일럿은 Cloud SQL single-zone과 Memorystore Basic으로 시작
- 유료 대학 운영은 Cloud SQL HA, 자동 백업, PITR와 Redis HA 적용
- LMS Redirect URI를 `NBL_PUBLIC_BASE_URL` 기준으로 다시 등록
- 운영 SMTP와 발신 도메인 SPF, DKIM, DMARC 설정
- Cloud Monitoring 알림 채널과 로그 보존 기간 설정
- custom domain 앞에 External Application Load Balancer와 Cloud Armor 적용
- 배포 전 staging 프로젝트에서 migration과 LMS launch 회귀 테스트

## 7. 서버 학습 확장

현재 TensorFlow.js 학습은 사용자의 브라우저에서 수행되므로 Cloud Run
API에 GPU가 필요하지 않습니다. 향후 대규모 이미지·LLM 학습을 서버에서
실행할 때는 API 컨테이너에 GPU를 붙이지 말고 학습 요청을 별도 Vertex AI
Custom Job 또는 격리된 GPU 작업으로 전송합니다.
