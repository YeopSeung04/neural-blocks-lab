# Neural Blocks Lab

블록을 추가, 삭제, 정렬하면서 신경망 구조와 학습 결과를 실시간으로 확인하는 브라우저 기반 AI 교육 플랫폼입니다.

MLP, CNN, RNN, GAN의 실제 학습과 레이어 내부 활성값을 시각화하며, 대학·강좌·과제·제출·LMS 연동까지 하나의 교육 환경으로 구성합니다.

## 빠른 실행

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

Docker로 PostgreSQL과 Redis를 함께 실행하려면 다음 명령을 사용합니다.

```bash
docker compose up -d --build
docker compose logs -f app worker
```

자세한 실행 방법은 [설치 및 실행](docs/getting-started.md)을 참고합니다.

## 문서

| 문서 | 설명 |
| --- | --- |
| [문서 전체 목차](docs/README.md) | 프로젝트 문서 구조와 읽는 순서 |
| [설치 및 실행](docs/getting-started.md) | 로컬 서버, Docker, HTTPS, Google Cloud 실행 |
| [기능과 모델](docs/features-and-models.md) | MLP·CNN·RNN·GAN, activation, 실시간 시각화 |
| [데이터 파이프라인](docs/data-pipeline.md) | CSV, 이미지 폴더, 시계열 업로드와 전처리 |
| [교육 운영](docs/education-platform.md) | 대학, 강좌, 과제, 프로젝트, 제출, 채점 |
| [플랫폼 운영](docs/platform-operations.md) | PostgreSQL, Redis worker, secret, 로그, 모니터링 |
| [인증과 LMS](docs/identity-and-lms.md) | 이메일 인증, MFA, OIDC, LTI 1.3, NRPS, AGS |
| [테스트](docs/testing.md) | 전체 검증 명령과 테스트 파일별 범위 |
| [클라우드 선택](docs/cloud-deployment-decision.md) | Google Cloud와 네이버 클라우드 비교 |
| [로컬 연산 비용 절감](docs/local-compute-cost-optimization.md) | 사용자 기기 학습과 저비용 클라우드 운영안 |
| [Google Cloud 배포](deploy/gcp/README.md) | Cloud Run 기반 운영 배포 절차 |

## 현재 구성

- 브라우저: TensorFlow.js 기반 MLP/CNN/RNN/GAN 학습
- 시각화: 결정경계, 뉴런 계산, feature map, hidden state, GAN activation
- API: FastAPI/Uvicorn
- 데이터베이스: PostgreSQL 또는 SQLite
- 작업 큐: Redis worker 또는 로컬 inline 실행
- 교육 기능: Multi-tenant 대학·강좌·과제·제출·채점
- 인증: HttpOnly 세션, CSRF, 이메일 인증, TOTP MFA, OIDC
- LMS: LTI 1.3 Launch, NRPS 명단 동기화, AGS 성적 전송
- 운영: Alembic migration, Prometheus, JSON 로그, Caddy HTTPS

## 원본 README 백업

문서를 분할하기 전 전체 README는 다음 파일에 보존되어 있습니다.

- [README 전체 백업 - 2026-07-25](docs/archive/README-2026-07-25.md)

새 기능을 추가할 때는 루트 README를 길게 확장하지 않고 해당 주제의 `docs/*.md` 파일을 갱신합니다.
