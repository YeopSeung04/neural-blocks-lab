# Neural Blocks Lab cloud decision

결정일: 2026-07-25

## 결론

첫 유료 파일럿은 Google Cloud를 사용합니다.

```mermaid
flowchart LR
    U["Professor / Student browser"] --> CR["Cloud Run API"]
    CR --> SQL["Cloud SQL PostgreSQL"]
    CR --> R["Memorystore Redis"]
    WP["Cloud Run Worker Pool"] --> R
    WP --> SQL
    J["Cloud Run Migration Job"] --> SQL
    CR --> SM["Secret Manager"]
    WP --> SM
    CR --> LOG["Cloud Logging / Monitoring"]
    WP --> LOG
    U --> TF["TensorFlow.js local training"]
```

현재 모델 학습은 대부분 브라우저 TensorFlow.js에서 실행됩니다. 서버는
인증, 강좌, 실험 상태, 제출, LTI와 작업 큐를 처리하므로 GPU VM을 항상
켜 둘 필요가 없습니다.

## Google Cloud를 우선하는 이유

1. Cloud Run API가 수업 시간 외에 0개 인스턴스까지 줄어들 수 있습니다.
2. 비HTTP Redis worker는 Cloud Run Worker Pool로 분리할 수 있습니다.
3. PostgreSQL, Redis, secret, 로그와 metric을 한 프로젝트에서 운영합니다.
4. GitHub Actions는 장기 service account key 대신 Workload Identity
   Federation으로 배포할 수 있습니다.
5. 향후 서버 GPU 학습은 Vertex AI Custom Job이나 별도 GPU 서비스로
   분리할 수 있습니다.

## 네이버 클라우드가 더 적합한 경우

다음 조건이 계약에서 중요하면 NAVER Cloud Platform을 다시 선택합니다.

- 국내 리전과 한국어 엔터프라이즈 지원이 우선
- 대학 또는 공공기관의 기존 네이버 클라우드 계약이 있음
- 기관 구매·정산 절차가 Google Cloud보다 간단함
- NCP Server/NKS, Cloud DB for PostgreSQL, Cloud DB for Cache,
  Secret Manager를 이미 사용함

NCP에서는 API와 worker를 Server 또는 NKS에 배포하는 구성이 자연스럽지만,
초기 트래픽이 작아도 compute가 상시 실행되어야 하는 구조가 되기 쉽습니다.
현재처럼 트래픽이 강의 시간에 집중되는 서비스는 Cloud Run의 요청 기반
API와 수동 인스턴스 worker pool 조합이 운영 부담이 더 낮습니다.

## 비용 판단

정확한 월 비용은 사용자 수보다 다음 설정에 더 크게 좌우됩니다.

- Cloud SQL single-zone 또는 HA
- Memorystore Basic 또는 HA
- Worker Pool 상시 인스턴스 수
- Cloud Run API 최소 인스턴스
- 업로드 파일과 로그 보존 기간
- 외부 LMS 호출량과 네트워크 송신량

### 개발

- 로컬 Docker Compose
- 클라우드 비용 없음
- 외부 LMS sandbox만 필요할 때 임시 staging 사용

### 첫 대학 파일럿

- Cloud Run API: 최소 인스턴스 0
- Worker Pool: 1 vCPU, 512 MiB, 1인스턴스
- Cloud SQL: single-zone, 소형 인스턴스, 자동 백업
- Memorystore: Basic 최소 용량
- 파일 업로드는 Cloud Storage 수명 주기 정책 적용

이 단계에서는 API보다 항상 켜져 있는 PostgreSQL, Redis, worker가 월 비용의
대부분을 차지합니다.

### 유료 운영

- Cloud SQL HA, PITR, 별도 staging DB
- Redis HA
- API 최소 인스턴스 1 이상
- Load Balancer, Cloud Armor, Monitoring 알림
- 운영/개발 프로젝트와 secret 분리
- 로그 export와 대학별 감사 로그 보존 정책

## 피해야 할 구성

- 처음부터 GPU VM을 24시간 실행
- API, worker, PostgreSQL, Redis를 한 VM에 넣고 유료 운영
- production secret을 GitHub Actions secret에 모두 복제
- migration과 API revision을 동시에 배포
- 브라우저 업로드 원본을 API 컨테이너 로컬 디스크에 저장

## 다음 인프라 단계

1. GCP 프로젝트와 결제 계정 확정
2. VPC, private Cloud SQL, Memorystore 생성
3. Secret Manager 버전 등록
4. staging 배포와 부하 테스트
5. 실제 Moodle 또는 Canvas sandbox 연결
6. 대학 도메인, SMTP, SSO 메타데이터 등록
7. 첫 파일럿 비용과 장애 기록을 바탕으로 HA 전환
