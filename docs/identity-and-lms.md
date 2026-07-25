# 인증과 LMS

[문서 목차](README.md) | [프로젝트 README](../README.md)

## 비밀번호 계정과 세션

- 비밀번호는 PBKDF2-HMAC-SHA256으로 해시합니다.
- 세션 원문은 데이터베이스에 저장하지 않습니다.
- 브라우저 세션은 HttpOnly 쿠키를 사용합니다.
- 데이터 변경 API는 별도 CSRF 토큰을 확인합니다.
- 인증 요청에는 rate limit을 적용합니다.
- 신규 비밀번호 계정은 이메일 인증 전까지 강좌 데이터 변경이 차단됩니다.
- 이메일 인증 메일 재발송과 비밀번호 재설정을 지원합니다.

로컬 개발에서는 검증 토큰을 응답과 UI에 표시할 수 있지만 운영에서는 다음 값을 사용합니다.

```bash
export NBL_EXPOSE_DEV_TOKENS=0
export NBL_SECURE_COOKIES=1
```

## 관리자와 교수 MFA

`수업 운영 > 계정 보안`에서 인증 앱 Secret을 등록하고 6자리 TOTP를 확인합니다.

- MFA 로그인은 5분짜리 챌린지를 발급합니다.
- TOTP 또는 사용하지 않은 복구 코드가 확인돼야 세션을 생성합니다.
- 복구 코드는 활성화 시 한 번만 표시합니다.
- 각 복구 코드는 한 번만 사용할 수 있습니다.
- MFA Secret은 `NBL_MFA_KEY`로 Fernet 암호화합니다.
- `NBL_MFA_KEY`를 잃으면 기존 MFA Secret을 복호화할 수 없습니다.
- OIDC/LTI 계정 MFA는 대학 Identity Provider에서 관리합니다.

## OIDC

관리자 화면에서 다음 정보를 등록합니다.

- issuer
- client ID
- authorization endpoint
- token endpoint
- JWKS URI
- client secret 환경변수 이름

Client secret 원문은 DB에 저장하지 않습니다.

```text
Callback URL: https://서비스주소/api/auth/oidc/callback
Login start:  https://서비스주소/api/auth/oidc/start
```

OIDC ID Token은 다음 항목을 검증합니다.

- JWKS 서명
- issuer
- audience
- 만료
- nonce

## LTI 1.3

LMS 플랫폼에 다음 Tool URL을 등록합니다.

```text
OIDC login initiation: https://서비스주소/api/auth/lti/login
Launch redirect URI:   https://서비스주소/api/auth/lti/launch
```

LTI Launch 검증:

- 서명된 ID Token
- nonce
- deployment ID
- LTI version
- message type
- LTI context와 내부 강좌 매핑

Launch의 NRPS와 AGS service claim은 강좌 연결 정보에 저장합니다.

## NRPS 명단 동기화

교수 화면의 `LMS 명단 동기화`는 백그라운드 작업을 생성합니다.

- Membership Container 전체 페이지 조회
- 교수와 학생 계정 생성 또는 갱신
- 내부 강좌 배정 갱신
- 비활성 사용자와 명단에서 제거된 사용자 배정 제외

## AGS 성적 전송

채점이 완료된 제출은 `LMS로 성적 전송` 작업을 실행할 수 있습니다.

- AGS LineItem 생성 또는 기존 LineItem 재사용
- `/scores` endpoint로 점수 전달
- 작업 상태와 오류 저장
- 교수 화면에서 전송 결과 확인

## LTI 서비스 인증

지원 방식:

- `client_secret_basic`
- `private_key_jwt`

Private Key JWT 예시:

```bash
export NBL_LTI_PRIVATE_KEY="$(cat /run/secrets/lti-private-key.pem)"
```

관리자 화면의 `연결 점검`은 다음 내용을 검사합니다.

- Moodle·Canvas·Blackboard 유형
- LMS endpoint URL
- 서비스 secret
- JWKS 공개키
- 선택적 OIDC discovery
- LMS에 등록할 login initiation URL
- launch redirect URI
- target link URI

연결 점검은 공개 설정과 키 준비 상태를 확인합니다. 실제 Launch, NRPS, AGS 상호운용은 대학의 테스트 LMS에서 Client ID, Deployment ID, 서비스 자격증명을 발급받아 검증해야 합니다.

## 참조 규격

- [OpenID Connect Core 1.0](https://openid.net/specs/openid-connect-core-1_0.html)
- [1EdTech LTI 1.3 Core](https://www.imsglobal.org/spec/lti/v1p3/)
- [1EdTech Names and Role Provisioning Services 2.0](https://www.imsglobal.org/spec/lti-nrps/v2p0/)
- [1EdTech Assignment and Grade Services 2.0](https://www.imsglobal.org/spec/lti-ags/v2p0/)
- [1EdTech Security Framework](https://www.imsglobal.org/spec/security/v1p0/)
