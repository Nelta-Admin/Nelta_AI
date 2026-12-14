# Nelta AWS·Android (PWA) 배포 안내

이 패키지에는 Android에서 앱처럼 설치할 수 있는 웹앱(PWA)과 Windows 앱 사이의 비공개 동기화 기능이 들어 있습니다. AWS Lambda Function URL 한 개와 DynamoDB 테이블 한 개를 사용합니다. 배포 스크립트는 직접 실행하기 전까지 AWS에 아무것도 만들지 않습니다.

## 배포하면 만들어지는 AWS 리소스

- Lambda 함수 `OrbitAiStudioCloud`: Python 3.13, 메모리 512MB, 제한 시간 120초. 실제 토큰 스트리밍을 위해 공개 AWS Lambda Web Adapter 레이어를 연결하고 Function URL을 `RESPONSE_STREAM` 모드로 설정합니다. 동시 실행은 계정 기본 한도를 사용합니다.
- 공개 HTTPS Lambda Function URL: 앱 화면을 제공하는 주소입니다. 화면은 누구나 열 수 있지만 대화, 설정, 모델 API는 개인 연결 암호가 있어야 이용할 수 있습니다. 인증되지 않은 API 요청은 본문을 읽기 전에 즉시 차단되며, 같은 컨테이너에서 짧은 시간 내 잘못된 암호를 반복 시도하면 일시 제한(HTTP 429)이 적용됩니다.
- DynamoDB 테이블 `OrbitAiStudioSync`: 기본값은 초당 읽기 25회·쓰기 25회의 프로비저닝 용량입니다. 계정에 다른 테이블이 이미 무료 용량을 쓰고 있다면 `-ReadCapacityUnits 5 -WriteCapacityUnits 5`처럼 용량을 낮춰 배포할 수 있습니다.
- 해당 DynamoDB 테이블에만 접근하는 IAM 실행 역할을 만듭니다. CloudWatch Logs 기록 권한은 부여하지 않습니다.
- 256비트 개인 연결 암호를 생성합니다. 배포 스크립트는 현재 Windows 계정의 DPAPI로 암호화한 사본을 `%LOCALAPPDATA%\Orbit AI Studio\aws-sync-token.dpapi`에 보관하고, 배포 완료 후 암호를 화면에 표시합니다.

S3, API Gateway, NAT Gateway, 사용자 지정 도메인, 네이버 클라우드 리소스는 만들지 않습니다. Lambda Function URL 자체에는 별도 주소 요금이 없지만 Lambda 요청·실행 요금은 적용됩니다. DynamoDB 저장 용량과 프로비저닝 용량도 무료 한도를 넘으면 과금될 수 있습니다.

## 답변 스트리밍

채팅 답변은 생성된 토큰을 PC와 Android 화면에 순서대로 표시합니다. OpenRouter, OpenAI, Meta, Anthropic, Google의 스트림 형식을 앱 내부 이벤트로 바꿔 같은 UI에서 처리합니다. Lambda Web Adapter와 Function URL 응답 스트리밍은 이 기능에 필요합니다. 배포 스크립트가 어댑터 계층과 URL 모드를 함께 설정합니다. AWS가 Function URL 스트리밍을 지원하지 않는 VPC 안에 Lambda를 넣지 마세요.

스트리밍 중 휴대폰이나 PC가 연결을 끊어도 Lambda 요청이 즉시 중단되지 않을 수 있습니다. Lambda는 응답이 끝날 때까지 실행 요금을 계산합니다. [Lambda 응답 스트리밍 안내](https://docs.aws.amazon.com/lambda/latest/dg/configuration-response-streaming.html)와 [Function URL 설정](https://docs.aws.amazon.com/lambda/latest/dg/config-rs-invoke-furls.html)을 확인하세요.

## Windows에서 배포하기

1. AWS CLI v2를 설치합니다. 새 AWS 프로젝트 계정은 프로젝트에 배정된 리전에 리소스를 만듭니다. AWS Settings의 Project에서 리전을 확인하고, 아래 예시처럼 로그인합니다. AWS CLI 2.32.0 이상이 필요합니다.

   ```powershell
   aws login --region ap-southeast-2
   ```

   브라우저에서 사용할 프로젝트를 선택합니다. 다른 리전으로 배정된 프로젝트라면 `ap-southeast-2`를 해당 리전 코드로 바꾸세요. AWS CLI 로그인 자격 증명을 채팅이나 ORBIT 앱에 넣지 마세요.
2. ORBIT 압축을 푼 폴더에서 PowerShell을 열고 프로젝트 리전을 지정해 다음 명령을 실행합니다.

   ```powershell
   Set-ExecutionPolicy -Scope Process Bypass
   .\aws-cloud\deploy.ps1 -Region ap-southeast-2
   ```

   `ap-southeast-2`는 예시입니다. 프로젝트 리전이 다르면 해당 코드로 바꾸세요.

   스크립트는 지정된 리소스를 새로 만들거나 업데이트합니다. 리소스를 삭제하지는 않습니다. 성공하면 HTTPS 앱 주소와 개인 연결 암호가 표시됩니다.
3. 주소와 암호를 다른 사람에게 공유하지 마세요. Windows 앱의 **설정 → 기기 간 동기화**에서 두 값을 입력한 뒤 **AWS 연결**을 누릅니다.
4. Android에서 같은 주소를 Chrome으로 열고 같은 연결 암호를 입력합니다. 앱에서 AI 제공사 API 키를 등록한 뒤 Chrome 메뉴에서 **앱 설치** 또는 **홈 화면에 추가**를 선택하세요. 실행하면 마지막 대화를 자동으로 열지 않고 홈 화면에서 시작하며, 저장된 대화는 **대화 기록**에서 고릅니다.
5. 휴대폰 키보드의 Enter는 줄바꿈이고, 전송 버튼으로 메시지를 보냅니다. 홈 화면에 설치한 앱은 세로 방향으로 시작하도록 요청하지만, 브라우저 탭은 기기 회전을 제어하지 않습니다.
6. Windows 앱은 PC에 대화를 저장할 때 AWS로도 동기화합니다. 휴대폰은 AWS에 직접 저장합니다. 앱이 화면에 보이는 동안 양쪽은 약 8초마다 변경을 확인합니다. 새 대화는 기록 목록에 추가되고, 열어 둔 대화가 바뀌면 화면을 다른 대화로 넘기지 않고 갱신합니다. 한 기기를 오프라인으로 사용했다면 다시 연결한 뒤 **지금 동기화**를 눌러 최신 기록을 합치세요.

휴대폰은 PC가 꺼져 있어도 실행됩니다. Lambda Function URL은 Windows 앱과 독립적으로 유지됩니다.

## 저장 데이터와 제한

- 대화, 모델·화면·입력 설정을 DynamoDB에 저장해 연결된 기기끼리 공유합니다.
- API 키와 MYBOX 토큰은 DynamoDB에 저장하지 않습니다. Windows 앱은 API 키를 메모리에 보관하거나 현재 Windows 계정으로 암호화합니다. Android 앱은 기본적으로 브라우저 세션에 API 키를 보관합니다. **이 기기에 API 키 기억하기**를 켜면 해당 브라우저의 로컬 저장소에 보관합니다.
- 휴대폰에서 모델 호출이나 사용량 조회를 하면 API 키가 Lambda를 거쳐 선택한 제공사로 전달됩니다. 앱은 해당 키를 DynamoDB나 애플리케이션 로그에 기록하지 않습니다. 제공사는 요청 내용을 받아 처리하며, 계정에 사용료를 청구할 수 있습니다.
- 휴대폰의 MYBOX 백업은 대화를 JSON으로 내보낸 다음 MYBOX Android 앱에 저장하는 방식입니다. Windows 앱은 MYBOX에 직접 연결할 수 있습니다. MYBOX 토큰은 PC에 암호화 저장하며 AWS로 보내지 않습니다.
- 클라우드 앱에는 대화를 최대 500개까지 저장할 수 있습니다. 대화 하나의 압축 데이터는 약 350KB, 요청 하나는 약 5.4MB, 대화 전체 응답은 약 5.5MB까지입니다. 크기 제한 메시지가 나오면 오래된 대화를 내보낸 뒤 앱에서 정리하세요.
- AWS 앱의 월별 사용량은 UTC 기준 현재 월의 요청·토큰 수를 집계합니다. 제공사 청구서가 아니라 이 앱에서 보낸 요청의 집계값입니다.
- 개인 연결 암호를 가진 사람은 같은 동기화 대화에 접근할 수 있습니다. 암호는 다른 사람과 공유하지 말고 안전하게 보관하세요. 암호를 잃으면 기존 암호로 다시 연결하기 전까지 저장된 데이터에 접근할 수 없습니다.

## 무료 제공량과 요금

이 구성은 개인이 가볍게 사용할 때 AWS에 공개된 무료 제공량 안에 머무르도록 설계했습니다. 현재 Lambda 무료 제공량에는 월 100만 회 요청과 400,000 GB·초 실행 시간이 포함되며, DynamoDB 무료 제공량에는 프로비저닝 읽기·쓰기 용량과 저장 공간이 포함됩니다. 계정과 리전에 적용되는 한도는 배포 전에 [Lambda 요금](https://aws.amazon.com/lambda/pricing/), [DynamoDB 요금](https://aws.amazon.com/dynamodb/pricing/), [AWS 무료 계정 플랜](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/free-tier.html)에서 확인하세요.

AWS 무료 계정 플랜은 일정 기간이 지나면 리소스를 계속 쓰기 위해 유료 계정 플랜으로 전환해야 할 수 있습니다. 무료 제공량은 지출 상한이 아닙니다. 요청·실행·프로비저닝·저장 용량이 한도를 넘거나 계정의 다른 사용량이 있으면 요금이 청구될 수 있습니다. Lambda는 계정의 기본 동시 실행 한도를 사용하며, 이는 월 요금 상한이 아닙니다. 필요하다면 AWS Billing 콘솔에서 예산 알림을 설정하세요. 예산 알림은 사용을 중단시키는 기능이 아닙니다.

## Android 설치와 업데이트

이 앱은 Play 스토어 APK가 아니라 **프로그레시브 웹 앱(PWA)**입니다. Chrome에서 독립 앱처럼 설치할 수 있으며 PC를 켜 둘 필요가 없습니다. 서비스 워커는 앱 화면과 아이콘만 캐시하며 API 응답, 대화, 제공사 API 키, 개인 연결 암호는 캐시하지 않습니다.

새 버전을 배포하면 `deploy.ps1`이 `service-worker.js` 캐시 버전과 `version.json` 빌드 번호를 자동으로 갱신합니다. PC 개발 모드의 **📱 모바일(AWS) 업데이트 배포** 버튼 또는 PowerShell의 `deploy.ps1`로 업데이트한 뒤 휴대폰 앱을 열면 상단에 **✨ 새 모바일 앱 버전이 준비되었어요 · 지금 업데이트** 배너가 나타납니다. **설정 → 기기 간 동기화 → 🔄 앱 업데이트 확인**으로도 언제든 수동 확인하고 즉시 적용할 수 있습니다(기존 DynamoDB 대화·연결 암호·기기 API 키 유지).

## 백업과 복원

- 앱에서 **설정 → 대화 데이터 → 대화 내보내기**를 선택해 JSON 백업 파일을 저장하세요. 원하면 파일을 MYBOX에 보관할 수 있습니다.
- 저장한 JSON 백업 파일은 **설정 → 대화 데이터 → 가져오기**로 복원할 수 있습니다. 같은 대화 ID가 있으면 더 최신 수정 시각의 대화를 유지합니다(클라우드 동기화 상한 500개 이내).
- 모바일에서 공용 기기를 쓰거나 기기를 바꿀 때는 **설정 → 기기 간 동기화 → 이 기기 연결 해제**를 누르면 해당 기기의 연결 암호·API 키·조회 키가 모두 삭제됩니다(AWS에 저장된 대화는 삭제되지 않습니다).
- 네이버 MYBOX 도움말에는 기본 무료 용량이 30GB로 안내되어 있습니다. [MYBOX 무료 용량 안내](https://help.naver.com/service/5594/contents/329?osType=COMMONOS)와 만료될 수 있는 개인 액세스 토큰의 [MYBOX API 안내](https://developers.mybox.naver.com/getting-started)를 확인하세요.
- AWS 동기화만으로 별도 백업을 대신하지 마세요. 중요한 대화는 주기적으로 내보내 보관하세요.

## AWS 리소스 정리(사용 중단 시)

`deploy.ps1`은 실수로 데이터를 지우지 않도록 리소스를 삭제하지 않습니다. 사용을 완전히 중단하려면 중요한 대화를 먼저 JSON으로 내보낸 뒤, 아래 순서로 AWS CLI에서 직접 삭제하세요(`ap-southeast-2`는 배포한 리전으로 변경).

```powershell
aws lambda delete-function-url-config --function-name OrbitAiStudioCloud --region ap-southeast-2
aws lambda delete-function --function-name OrbitAiStudioCloud --region ap-southeast-2
aws dynamodb delete-table --table-name OrbitAiStudioSync --region ap-southeast-2
aws iam delete-role-policy --role-name OrbitAiStudioLambdaRole --policy-name OrbitTableAccess
aws iam delete-role --role-name OrbitAiStudioLambdaRole
```
