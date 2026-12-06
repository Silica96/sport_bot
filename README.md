# sport_bot

텔레그램에서 `/all`, `/baseball`, `/football`, `/volleyball`, `/kbo`, `/kleague` 명령으로 국내 경기 점수와 순위를 조회합니다.

## 점수 조회

- KBO 점수는 공식 전광판이 기본이고, 전광판을 읽을 수 없으면 네이버 경기 JSON을 조회합니다. K리그1은 한국프로축구연맹의 월간 일정에서 한국 시간 기준 오늘 경기를 조회합니다. 배구는 KOVO 공식 홈 일정에서 오늘 경기를 조회합니다. 두 종목 모두 네이버 JSON을 예비 경로로 사용하며, 순위는 네이버 JSON을 조회합니다.
- 날짜와 시즌은 한국 시간 기준입니다. 일시적 네트워크 오류는 한 번 재시도합니다. 마지막 정상 응답은 프로세스 메모리에 저장합니다. 30초 동안 재사용하고, 장애 중에는 같은 경기일의 6시간 이내 점수 또는 같은 시즌의 48시간 이내 순위에 마지막 확인 시각을 붙여 제공합니다.
- 독립 공급자가 있으면 `BASEBALL_FEED_URL`, `FOOTBALL_FEED_URL`, `VOLLEYBALL_FEED_URL`에 HTTPS 주소를 지정할 수 있습니다. 해당 주소를 기본 소스보다 먼저 조회합니다. 봇은 `?date=YYYY-MM-DD`를 보내며 응답 계약은 아래와 같습니다. 경기 없음은 빈 `games` 배열로 반환합니다. 시작 전 점수는 `null`을 사용합니다.

```json
{"code":200,"result":{"games":[{"homeTeamName":"서울","awayTeamName":"울산","homeTeamScore":0,"awayTeamScore":2,"statusInfo":"종료"}]}}
```

## Tailscale Docker 배포

PR에서 이미지 빌드와 테스트가 실행됩니다. `main`에 반영되거나 `main`에서 워크플로를 수동으로 실행하면 Linux amd64/arm64 이미지를 GHCR에 올립니다. 배포를 활성화하면 GitHub Actions가 Tailscale을 통해 Docker 호스트에 SSH로 접속하고 이미지 다이제스트로 Compose 서비스를 교체합니다. 새 컨테이너 시작 검증이 실패하면 직전 이미지로 복구를 시도합니다.

### Docker 호스트

1. Tailscale에서 GitHub Actions 러너의 `tag:sport-bot-ci`가 배포 호스트 TCP 22에 접근하도록 설정합니다. 이 워크플로는 호스트의 OpenSSH와 배포 전용 키를 사용합니다.
2. 배포 계정에 Docker와 Compose v2(`up --wait` 지원), Bash, `flock`을 사용할 권한을 부여합니다. 배포 디렉터리에 `deploy/compose.yaml`을 `compose.yaml`로 복사합니다. 같은 디렉터리에 `bot.env`를 만들고 `TOKEN=기존_텔레그램_봇_토큰`을 저장한 뒤 읽기 권한을 제한합니다. 공급자 주소가 있으면 이 파일에 함께 설정합니다.
3. 첫 이미지가 올라가면 GHCR 패키지를 공개로 바꾸거나, 배포 계정에서 `docker login ghcr.io`로 패키지에 읽기 권한이 있는 자격 증명을 등록합니다.
4. 첫 전환 때 기존 봇 컨테이너를 중지한 뒤 새 워크플로를 실행합니다. 같은 토큰으로 두 컨테이너가 폴링하면 Telegram 충돌이 발생합니다. 최초 전환이 실패하면 기존 컨테이너를 다시 시작할 수 있도록 보관합니다. 기존 Compose 프로젝트의 같은 `bot` 서비스를 교체하는 경우에는 같은 프로젝트 디렉터리를 사용합니다.

### GitHub Actions와 Tailscale 설정

GitHub에 `production` 환경을 만들고 배포 브랜치를 `main`으로 지정합니다. [Tailscale GitHub Action 문서](https://tailscale.com/docs/integrations/github/github-action?tab=federated+oidc+identity)에 따라 GitHub OIDC 인증을 설정합니다. Tailscale의 대상 저장소는 `Silica96/sport_bot`, OIDC subject는 `repo:Silica96/sport_bot:environment:production`, 태그는 `tag:sport-bot-ci`, 권한은 **Auth Keys > Write**를 사용합니다.

| 위치 | 이름 | 값 |
| --- | --- | --- |
| 저장소 변수 | `DEPLOY_ENABLED` | 호스트와 환경 설정을 마친 뒤 `true` |
| production 변수 | `TS_CLIENT_ID`, `TS_AUDIENCE` | Tailscale OIDC 클라이언트 ID와 audience |
| production 변수 | `DEPLOY_HOST` | Docker 호스트의 Tailscale IP 또는 MagicDNS 이름 |
| production 변수 | `DEPLOY_USER`, `DEPLOY_DIR` | 호스트 SSH 계정과 Compose 절대 경로 |
| production 시크릿 | `DEPLOY_SSH_KEY` | 배포 전용 OpenSSH 개인 키 |
| production 시크릿 | `DEPLOY_SSH_KNOWN_HOSTS` | 호스트 콘솔에서 검증한 `<DEPLOY_HOST> <키 유형> <공개 호스트 키>` 행 |

Actions에서 **Sport bot CI/CD → Run workflow → main**을 실행합니다. 컨테이너 헬스체크는 Telegram 초기 인증과 프로세스 시작을 확인합니다. 배포 직후 텔레그램에서 `/all`을 실행해 실제 조회를 확인할 수 있습니다.

Compose 설정이 바뀌면 호스트의 `compose.yaml`도 갱신합니다. 수동 롤백은 해당 디렉터리에서 직전 성공 배포의 다이제스트를 `SPORT_BOT_IMAGE`로 지정하고 `docker compose up -d --wait bot`을 실행합니다.

## 로컬 테스트

```bash
python3 -m pip install -r requirements.txt
PYTHONPATH=python python3 -m unittest discover -s tests
```
