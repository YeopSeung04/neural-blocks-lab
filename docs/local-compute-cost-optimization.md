# 로컬 연산 기반 비용 절감안

[문서 목차](README.md) | [프로젝트 README](../README.md)

> 작성 기준일: 2026-07-28  
> 아래 금액은 서울 리전, 클라우드 GPU 미사용, 사용자 로컬 CPU/GPU 학습을 전제로 한 예산 추정치입니다. 실제 배포 전에는 각 공급자 계산기로 다시 확인해야 합니다.

## 목표

클라우드는 인증, 대학·강좌·과제·제출, 모델 설정과 결과 동기화만 담당합니다.

사용자 기기는 다음 작업을 담당합니다.

- 신경망 학습
- CPU/GPU/RAM 사용
- 실시간 결정경계와 activation 렌더링
- 원본 CSV·이미지·시계열 데이터 보관
- 전체 학습 로그와 checkpoint 보관

이 구조에서는 클라우드 GPU 인스턴스를 상시 운영하지 않습니다.

## 가장 효과가 큰 절감 순서

### 1. 관리형 Redis 제거

초기 대학 파일럿에서는 Memorystore Redis를 사용하지 않습니다.

다음 작업은 `Cloud Tasks + Cloud Run Job` 형태로 실행합니다.

- 이메일 발송
- LMS 명단 동기화
- LMS 성적 전송
- LMS 공급자 연결 점검

상시 Redis와 Worker를 제거하면 초기 고정비를 크게 줄일 수 있습니다.

### 2. 상시 Worker Pool 제거

Worker 프로세스를 계속 실행하지 않고 작업이 발생할 때만 실행합니다.

```text
API 요청
   ↓
Cloud Tasks
   ↓
Cloud Run Job
   ↓
작업 완료 후 종료
```

이메일, NRPS 동기화, AGS 성적 전송은 상시 프로세스가 필요하지 않습니다.

### 3. WebSocket을 학습 중에만 연결

Local Compute Agent는 하루 종일 클라우드와 연결하지 않습니다.

- 학습 시작 시 연결
- Loss와 accuracy를 2~5초 간격으로 전송
- Feature map과 activation은 로컬에서 렌더링
- 교수가 학생의 진행 화면을 보고 있을 때만 상세값 전송
- 학습 종료 시 연결 해제

원본 activation 배열 전체를 매 프레임 전송하지 않고 평균, 표준편차, loss, accuracy 같은 요약값을 전송합니다.

### 4. 정적 프런트엔드 분리

HTML, CSS, JavaScript와 TensorFlow.js 파일은 정적 호스팅에서 제공합니다.

```text
Firebase Hosting 또는 정적 CDN
   └── UI 파일

Cloud Run
   └── /api 요청
```

API 서버가 정적 파일까지 처리하지 않도록 분리하면 Cloud Run 실행시간과 전송량을 줄일 수 있습니다.

### 5. Cloud SQL만 관리형으로 유지

유료 대학 서비스에서 관리형으로 유지할 가치가 가장 큰 서비스는 PostgreSQL입니다.

초기 파일럿 권장 설정:

- Single-zone
- 소형 인스턴스
- 읽기 복제본 없음
- HA 없음
- 자동 백업 활성화
- 대학별 DB를 만들지 않고 하나의 Multi-tenant DB 사용

개발·데모 DB는 사용하지 않는 시간에 중지하고, 유료 운영 DB는 중단 없이 유지합니다.

### 6. 학습 데이터와 Checkpoint를 로컬에 저장

클라우드에 저장하는 정보:

- 모델 구조 JSON
- optimizer와 학습 설정
- 최종 loss와 accuracy
- 데이터 요약
- 과제 제출 결과
- 교수 피드백

사용자 기기에 저장하는 정보:

- CSV와 이미지 원본
- 전체 Feature map
- 매 Step activation
- 모델 checkpoint
- 상세 학습 로그

교수에게 모델 파일 제출이 필요한 경우에만 압축 checkpoint를 업로드합니다.

### 7. 로그 저장량 제한

- 정상 API 요청은 sampling
- 오류와 보안 감사 로그는 전체 저장
- 학습 Step 로그는 사용자 기기에 저장
- Cloud Logging 보존 기간 제한
- Feature map과 activation 배열을 서버 로그에 기록하지 않음

## 최저비용 권장 구성

```text
Firebase Hosting
    └── 정적 UI

Cloud Run API
    └── min instances = 0

Cloud SQL PostgreSQL
    └── Single-zone 소형 인스턴스

Cloud Tasks
    └── 이메일과 LMS 작업 예약

Cloud Run Jobs
    └── 요청이 있을 때만 작업 실행

Local Compute Agent
    └── 학습, GPU, CPU, RAM, 데이터, Checkpoint
```

## 월 예상 비용

### 개발과 교수 데모

| 항목 | 월 예상 |
| --- | ---: |
| 정적 호스팅 | 0원 |
| Cloud Run API | 0~1만원 |
| 개발 DB | 1~4만원 |
| 로그·스토리지·이메일 | 0~2만원 |
| **합계** | **1~7만원** |

### 대학 1곳 유료 파일럿

| 항목 | 월 예상 |
| --- | ---: |
| 정적 호스팅 | 0원 |
| Cloud Run API | 0~2만원 |
| Cloud Tasks / Run Jobs | 0~1만원 |
| Cloud SQL | 5~10만원 |
| 로그·스토리지·이메일 | 1~3만원 |
| **합계** | **7~15만원** |

비용 경보는 월 20만원에 설정하고, 사용자 수보다 동시 접속 수와 실시간 연결 시간을 중심으로 확인합니다.

## 더 낮은 비용의 단일 서버 방식

작은 VM 한 대에 API, PostgreSQL과 작업 처리를 함께 구성하면 월 4~8만원 수준까지 낮출 수 있습니다.

하지만 다음 위험이 있습니다.

- VM 장애 시 전체 서비스 중단
- 데이터베이스 백업과 복구를 직접 운영
- 무중단 배포 어려움
- 대학 서비스에 필요한 가용성 부족
- 사용자 증가 시 수직 확장 필요

따라서 단일 서버 구성은 개발, 데모, 폐쇄형 파일럿까지만 사용하고 유료 정식 서비스에서는 관리형 PostgreSQL을 권장합니다.

## 권장 예산

- 개발·데모 목표: 월 5만원
- 대학 1곳 파일럿 목표: 월 10만원
- 파일럿 예산 상한: 월 20만원
- 고가용성 전환 시점: 여러 대학 또는 중요 수업의 동시 운영이 시작될 때

## 참고

- [Google Cloud Run 가격](https://cloud.google.com/run/pricing)
- [Google Cloud Tasks 가격](https://cloud.google.com/tasks/pricing)
- [Cloud SQL 가격](https://cloud.google.com/sql/pricing)
- [Firebase Hosting 사용량과 가격](https://firebase.google.com/docs/hosting/usage-quotas-pricing)
- [클라우드 배포 선택](cloud-deployment-decision.md)
