[CmdletBinding()]
param(
    [string]$Region = "ap-northeast-2",
    [string]$FunctionName = "OrbitAiStudioCloud",
    [string]$TableName = "OrbitAiStudioSync",
    [string]$RoleName = "OrbitAiStudioLambdaRole",
    [ValidateRange(1, 25)]
    [int]$ReadCapacityUnits = 25,
    [ValidateRange(1, 25)]
    [int]$WriteCapacityUnits = 25
)

$ErrorActionPreference = "Stop"
$AwsCli = Get-Command aws -ErrorAction SilentlyContinue
if (-not $AwsCli) {
    throw "AWS CLI v2가 필요합니다. AWS 공식 설치 프로그램을 설치한 뒤 터미널을 다시 열어 주세요."
}

function Invoke-Aws([string[]]$Arguments) {
    $previousErrorActionPreference = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        $output = & aws @Arguments 2>&1 | ForEach-Object { $_.ToString() }
        $exitCode = $LASTEXITCODE
    } catch {
        $output = @($_.Exception.Message)
        $exitCode = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $previousErrorActionPreference
    }
    if ($exitCode -ne 0) {
        throw ("aws " + ($Arguments -join " ") + " 실패 (exit code $exitCode):`n" + ($output -join "`n"))
    }
    return ($output -join "`n")
}

function Test-AwsResource([string[]]$Arguments) {
    # A missing resource is an expected result for fresh deployments. Keep
    # PowerShell from turning AWS CLI stderr into a terminating error when the
    # CLI returns a non-zero status for that check.
    $output = @()
    $previousErrorActionPreference = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        $output = @(& aws @Arguments 2>&1 | ForEach-Object { $_.ToString() })
        $exitCode = $LASTEXITCODE
    } catch {
        $output = @($_.Exception.Message)
        $exitCode = if ($LASTEXITCODE -and $LASTEXITCODE -ne 0) { $LASTEXITCODE } else { 1 }
    } finally {
        $ErrorActionPreference = $previousErrorActionPreference
    }
    if ($exitCode -eq 0) {
        return $true
    }
    $errorText = $output -join "`n"
    if ($errorText -match '\((?:ResourceNotFoundException|NoSuchEntity(?:Exception)?|PolicyNotFoundException)\)|ResourceNotFoundException|NoSuchEntity|PolicyNotFoundException') {
        return $false
    }
    throw ("aws " + ($Arguments -join " ") + " 실패 (exit code $exitCode):`n" + $errorText)
}

function Save-JsonTemp($Value, [string]$Name) {
    $path = Join-Path $env:TEMP ("orbit-" + $Name + "-" + [guid]::NewGuid().ToString("N") + ".json")
    $json = $Value | ConvertTo-Json -Depth 12 -Compress
    [System.IO.File]::WriteAllText($path, $json, [System.Text.UTF8Encoding]::new($false))
    return $path
}

$identity = Invoke-Aws @("sts", "get-caller-identity", "--output", "json") | ConvertFrom-Json
$account = $identity.Account
$appData = Join-Path $env:LOCALAPPDATA "Orbit AI Studio"
New-Item -ItemType Directory -Path $appData -Force | Out-Null
$secretPath = Join-Path $appData "aws-sync-token.dpapi"
$functionExists = Test-AwsResource @("lambda", "get-function", "--function-name", $FunctionName, "--region", $Region)
if ($functionExists -and -not (Test-Path -LiteralPath $secretPath)) {
    throw "Lambda 함수가 이미 있지만 이 Windows 계정의 암호화 연결 암호 파일이 없습니다. 배포를 중단했습니다. 기존 AWS 데이터에 접근할 수 있는 연결 암호를 복원한 뒤 다시 실행하세요."
}
$secret = $null
if (Test-Path -LiteralPath $secretPath) {
    try {
        $serializedSecret = [System.IO.File]::ReadAllText($secretPath).Trim()
        $secure = ConvertTo-SecureString -String $serializedSecret
        $pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
        try { $secret = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($pointer) }
        finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer) }
    } catch {
        if ($functionExists) {
            throw "Lambda 함수는 있지만 이 Windows 계정의 암호화 연결 암호 파일을 읽을 수 없습니다. 기존 데이터를 보호하기 위해 배포를 중단했습니다."
        }
        Write-Host "기존 로컬 연결 암호 파일을 읽을 수 없어 새 암호를 생성합니다." -ForegroundColor Yellow
    }
}
if (-not $secret) {
    $random = [byte[]]::new(32)
    $generator = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try { $generator.GetBytes($random) } finally { $generator.Dispose() }
    $secret = [Convert]::ToBase64String($random).TrimEnd("=").Replace("+", "-").Replace("/", "_")
    $secure = ConvertTo-SecureString $secret -AsPlainText -Force
    $serializedSecret = ConvertFrom-SecureString $secure
    [System.IO.File]::WriteAllText($secretPath, $serializedSecret, [System.Text.Encoding]::ASCII)
}

Write-Host "AWS 계정 $account / 리전 $Region 에 ORBIT 리소스를 준비합니다." -ForegroundColor Cyan
Write-Host "현재 설정은 DynamoDB 프로비저닝 $ReadCapacityUnits RCU / $WriteCapacityUnits WCU, S3·API Gateway 미사용입니다. 이미 다른 테이블이 무료 용량을 쓰고 있거나 무료 제공량을 넘으면 과금될 수 있습니다." -ForegroundColor Yellow

$throughputArg = "ReadCapacityUnits=$ReadCapacityUnits,WriteCapacityUnits=$WriteCapacityUnits"
$tableExists = Test-AwsResource @("dynamodb", "describe-table", "--region", $Region, "--table-name", $TableName)
if (-not $tableExists) {
    Invoke-Aws @("dynamodb", "create-table", "--region", $Region, "--table-name", $TableName, "--attribute-definitions", "AttributeName=PK,AttributeType=S", "AttributeName=SK,AttributeType=S", "--key-schema", "AttributeName=PK,KeyType=HASH", "AttributeName=SK,KeyType=RANGE", "--provisioned-throughput", $throughputArg, "--output", "json") | Out-Null
    Invoke-Aws @("dynamodb", "wait", "table-exists", "--region", $Region, "--table-name", $TableName) | Out-Null
} else {
    $tableDetails = Invoke-Aws @("dynamodb", "describe-table", "--region", $Region, "--table-name", $TableName, "--output", "json") | ConvertFrom-Json
    $billingMode = $tableDetails.Table.BillingModeSummary.BillingMode
    $capacity = $tableDetails.Table.ProvisionedThroughput
    if ($billingMode -eq "PAY_PER_REQUEST") {
        Write-Host "DynamoDB 테이블이 이미 온디맨드 모드라 처리량 변경을 건너뜁니다." -ForegroundColor Cyan
    } elseif ($capacity.ReadCapacityUnits -ne $ReadCapacityUnits -or $capacity.WriteCapacityUnits -ne $WriteCapacityUnits) {
        Invoke-Aws @("dynamodb", "update-table", "--region", $Region, "--table-name", $TableName, "--provisioned-throughput", $throughputArg) | Out-Null
        Invoke-Aws @("dynamodb", "wait", "table-exists", "--region", $Region, "--table-name", $TableName) | Out-Null
    } else {
        Write-Host "DynamoDB 테이블 처리량이 이미 $ReadCapacityUnits RCU / $WriteCapacityUnits WCU라 변경을 건너뜁니다." -ForegroundColor Cyan
    }
}
$tableArn = (Invoke-Aws @("dynamodb", "describe-table", "--region", $Region, "--table-name", $TableName, "--output", "json") | ConvertFrom-Json).Table.TableArn

$roleCreated = $false
$trustPath = Save-JsonTemp @{Version="2012-10-17";Statement=@(@{Effect="Allow";Principal=@{Service="lambda.amazonaws.com"};Action="sts:AssumeRole"})} "trust"
try {
    if (-not (Test-AwsResource @("iam", "get-role", "--role-name", $RoleName))) {
        Invoke-Aws @("iam", "create-role", "--role-name", $RoleName, "--assume-role-policy-document", "file://$trustPath", "--description", "ORBIT AI Studio Lambda execution role") | Out-Null
        $roleCreated = $true
    }
} finally { Remove-Item -LiteralPath $trustPath -Force -ErrorAction SilentlyContinue }

$policy = @{Version="2012-10-17";Statement=@(@{Effect="Allow";Action=@("dynamodb:GetItem","dynamodb:PutItem","dynamodb:DeleteItem","dynamodb:Query","dynamodb:BatchWriteItem","dynamodb:UpdateItem");Resource=@($tableArn,($tableArn+"/index/*"))})}
$policyPath = Save-JsonTemp $policy "policy"
try { Invoke-Aws @("iam", "put-role-policy", "--role-name", $RoleName, "--policy-name", "OrbitTableAccess", "--policy-document", "file://$policyPath") | Out-Null }
finally { Remove-Item -LiteralPath $policyPath -Force -ErrorAction SilentlyContinue }

# IAM roles are eventually consistent. Give Lambda time to observe a new role
# before CreateFunction attempts to pass and assume it.
if ($roleCreated -or -not $functionExists) {
    Start-Sleep -Seconds 15
}

$sourceDir = Split-Path -Parent $PSScriptRoot
$adapterLayerArn = "arn:aws:lambda:$Region`:753240598075:layer:LambdaAdapterLayerX86:30"
$staging = Join-Path $env:TEMP ("orbit-lambda-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $staging | Out-Null
$zipPath = Join-Path $env:TEMP ("orbit-lambda-" + [guid]::NewGuid().ToString("N") + ".zip")
try {
    foreach ($file in @("index.html", "styles.css", "i18n.js", "app-chat.js", "app-dev.js", "websearch.py", "imagegen.py", "orbit.ico", "orbit-256.png", "orbit-512.png", "orbit-splash-512.png", "orbit.svg", "NeltaSans-Regular.woff2", "NeltaSans-Bold.woff2", "OFL-LICENSE.txt")) {
        Copy-Item -LiteralPath (Join-Path $sourceDir $file) -Destination $staging
    }
    $buildVersion = (Get-Date).ToUniversalTime().ToString("yyyyMMdd-HHmmssZ")
    $deployedAt = (Get-Date).ToUniversalTime().ToString("o")
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot "lambda_function.py") -Destination $staging
    $swText = [System.IO.File]::ReadAllText((Join-Path $PSScriptRoot "service-worker.js"))
    $swUpdated = [regex]::Replace($swText, 'const CACHE_NAME\s*=\s*"[^"]+"', ('const CACHE_NAME = "orbit-shell-' + $buildVersion + '"'), 1)
    if ($swUpdated -eq $swText) { throw "service-worker.js의 CACHE_NAME을 갱신하지 못했습니다." }
    $swText = $swUpdated
    [System.IO.File]::WriteAllText((Join-Path $staging "service-worker.js"), $swText, [System.Text.UTF8Encoding]::new($false))
    $versionJson = (@{ version = $buildVersion; deployed_at = $deployedAt } | ConvertTo-Json -Compress)
    [System.IO.File]::WriteAllText((Join-Path $staging "version.json"), $versionJson, [System.Text.UTF8Encoding]::new($false))
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot "http_server.py") -Destination $staging
    $runShText = ([System.IO.File]::ReadAllText((Join-Path $PSScriptRoot "run.sh")) -replace "`r`n", "`n" -replace "`r", "`n")
    [System.IO.File]::WriteAllText((Join-Path $staging "run.sh"), $runShText, [System.Text.UTF8Encoding]::new($false))
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    [System.IO.Compression.ZipFile]::CreateFromDirectory($staging, $zipPath)
    Add-Type -AssemblyName System.IO.Compression
    $archive = [System.IO.Compression.ZipFile]::Open($zipPath, [System.IO.Compression.ZipArchiveMode]::Update)
    try {
        $runEntry = $archive.GetEntry("run.sh")
        if (-not $runEntry) { throw "Lambda 시작 스크립트를 패키지에 넣지 못했습니다." }
        $unixExecutable = [uint32]::Parse("81ED0000", [System.Globalization.NumberStyles]::HexNumber)
        $runEntry.ExternalAttributes = [BitConverter]::ToInt32([BitConverter]::GetBytes($unixExecutable), 0)
    } finally { $archive.Dispose() }
    $zipBytes = [System.IO.File]::ReadAllBytes($zipPath)
    $runEntryPlatformFixed = $false
    for ($offset = 0; $offset -le $zipBytes.Length - 4; $offset++) {
        if ($zipBytes[$offset] -ne 0x50 -or $zipBytes[$offset + 1] -ne 0x4b -or $zipBytes[$offset + 2] -ne 0x01 -or $zipBytes[$offset + 3] -ne 0x02) { continue }
        $nameLength = [BitConverter]::ToUInt16($zipBytes, $offset + 28)
        if ($nameLength -ne 6 -or $offset + 46 + $nameLength -gt $zipBytes.Length) { continue }
        $entryName = [System.Text.Encoding]::UTF8.GetString($zipBytes, $offset + 46, $nameLength)
        if ($entryName -ne "run.sh") { continue }
        $zipBytes[$offset + 5] = 3
        $runEntryPlatformFixed = $true
        break
    }
    if (-not $runEntryPlatformFixed) { throw "Lambda 시작 스크립트의 Linux 실행 권한을 ZIP에 기록하지 못했습니다." }
    [System.IO.File]::WriteAllBytes($zipPath, $zipBytes)

    $roleArn = (Invoke-Aws @("iam", "get-role", "--role-name", $RoleName, "--output", "json") | ConvertFrom-Json).Role.Arn
    if (-not $functionExists) {
        $envPath = Save-JsonTemp @{Variables=@{TABLE_NAME=$TableName;SYNC_SECRET=$secret;AWS_LAMBDA_EXEC_WRAPPER="/opt/bootstrap";AWS_LWA_INVOKE_MODE="response_stream";PORT="8080"}} "env"
        try {
            Invoke-Aws @("lambda", "create-function", "--function-name", $FunctionName, "--region", $Region, "--runtime", "python3.13", "--handler", "run.sh", "--role", $roleArn, "--zip-file", "fileb://$zipPath", "--timeout", "120", "--memory-size", "512", "--layers", $adapterLayerArn, "--environment", "file://$envPath", "--description", "ORBIT AI Studio private sync and Android web app with streamed responses") | Out-Null
        } finally { Remove-Item -LiteralPath $envPath -Force -ErrorAction SilentlyContinue }
    } else {
        Invoke-Aws @("lambda", "update-function-code", "--function-name", $FunctionName, "--region", $Region, "--zip-file", "fileb://$zipPath") | Out-Null
        Invoke-Aws @("lambda", "wait", "function-updated", "--function-name", $FunctionName, "--region", $Region) | Out-Null
        $mergedVars = @{}
        try {
            $existingConfig = Invoke-Aws @("lambda", "get-function-configuration", "--function-name", $FunctionName, "--region", $Region, "--output", "json") | ConvertFrom-Json
            $existingVars = $null
            if ($existingConfig -and $existingConfig.Environment) { $existingVars = $existingConfig.Environment.Variables }
            if ($existingVars -is [System.Collections.IDictionary]) {
                foreach ($key in $existingVars.Keys) { $mergedVars[[string]$key] = [string]$existingVars[$key] }
            } elseif ($existingVars) {
                foreach ($prop in $existingVars.PSObject.Properties) { $mergedVars[$prop.Name] = [string]$prop.Value }
            }
        } catch {
            $mergedVars = @{}
        }
        $mergedVars["TABLE_NAME"] = $TableName
        $mergedVars["SYNC_SECRET"] = $secret
        $mergedVars["AWS_LAMBDA_EXEC_WRAPPER"] = "/opt/bootstrap"
        $mergedVars["AWS_LWA_INVOKE_MODE"] = "response_stream"
        $mergedVars["PORT"] = "8080"
        $envPath = Save-JsonTemp @{Variables=$mergedVars} "env"
        try {
            Invoke-Aws @("lambda", "update-function-configuration", "--function-name", $FunctionName, "--region", $Region, "--role", $roleArn, "--runtime", "python3.13", "--handler", "run.sh", "--timeout", "120", "--memory-size", "512", "--layers", $adapterLayerArn, "--environment", "file://$envPath") | Out-Null
        } finally { Remove-Item -LiteralPath $envPath -Force -ErrorAction SilentlyContinue }
        Invoke-Aws @("lambda", "wait", "function-updated", "--function-name", $FunctionName, "--region", $Region) | Out-Null
    }
} finally {
    $tempRoot = [System.IO.Path]::GetFullPath($env:TEMP).TrimEnd([System.IO.Path]::DirectorySeparatorChar) + [System.IO.Path]::DirectorySeparatorChar
    $resolvedStaging = [System.IO.Path]::GetFullPath($staging)
    if ($resolvedStaging.StartsWith($tempRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
        Remove-Item -LiteralPath $resolvedStaging -Recurse -Force -ErrorAction SilentlyContinue
    }
    Remove-Item -LiteralPath $zipPath -Force -ErrorAction SilentlyContinue
}

if (-not $functionExists) { Start-Sleep -Seconds 12 }
if (-not (Test-AwsResource @("lambda", "get-function-url-config", "--function-name", $FunctionName, "--region", $Region))) {
    Invoke-Aws @("lambda", "create-function-url-config", "--function-name", $FunctionName, "--region", $Region, "--auth-type", "NONE", "--invoke-mode", "RESPONSE_STREAM") | Out-Null
} else {
    Invoke-Aws @("lambda", "update-function-url-config", "--function-name", $FunctionName, "--region", $Region, "--auth-type", "NONE", "--invoke-mode", "RESPONSE_STREAM") | Out-Null
}
$policyText = ""
if (Test-AwsResource @("lambda", "get-policy", "--function-name", $FunctionName, "--region", $Region)) {
    $policyText = (Invoke-Aws @("lambda", "get-policy", "--function-name", $FunctionName, "--region", $Region, "--output", "json") | ConvertFrom-Json).Policy
}
if ($policyText -notmatch 'FunctionUrlInvokeURL') {
    Invoke-Aws @("lambda", "add-permission", "--function-name", $FunctionName, "--region", $Region, "--statement-id", "FunctionUrlInvokeURL", "--action", "lambda:InvokeFunctionUrl", "--principal", "*", "--function-url-auth-type", "NONE") | Out-Null
}
if ($policyText -notmatch 'FunctionUrlInvokeFunction') {
    Invoke-Aws @("lambda", "add-permission", "--function-name", $FunctionName, "--region", $Region, "--statement-id", "FunctionUrlInvokeFunction", "--action", "lambda:InvokeFunction", "--principal", "*", "--invoked-via-function-url") | Out-Null
}

$url = (Invoke-Aws @("lambda", "get-function-url-config", "--function-name", $FunctionName, "--region", $Region, "--output", "json") | ConvertFrom-Json).FunctionUrl
Write-Host "`n배포 준비가 끝났습니다. (빌드 버전: $buildVersion)" -ForegroundColor Green
Write-Host "앱 주소: $url" -ForegroundColor Cyan
Write-Host "클라우드 연결 암호: $secret" -ForegroundColor Yellow
Write-Host "이 암호는 PC 앱 설정과 휴대폰 첫 실행 화면에 입력하세요. 암호를 잃으면 새 암호로 바꿀 때까지 기존 데이터에 접근할 수 없습니다." -ForegroundColor Yellow
Write-Host "이 스크립트는 사용자 Windows 계정의 DPAPI로 암호를 보관하고, AWS 로그인 자격 증명은 앱에 넣지 않습니다."
