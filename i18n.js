// Nelta Internationalization (KO / EN / JA)
    const I18N={
      ko:{
        langCode:"KO",langName:"한국어",
        menu:"메뉴",autoSave:"자동 저장",localOnly:"이 기기에서만 실행",devMode:"개발 모드",settingsBtn:"설정",
        cmdOpenBtn:"명령",cmdOpenTitle:"명령 팔레트 열기 (Ctrl+K)",
        presetQuick:"빠른 일상",presetBalanced:"글쓰기·정리",presetDeep:"깊은 분석",
        styleAuto:"기본(균형)",styleConcise:"간결",styleDeep:"정밀 분석",styleCode:"코딩",styleWrite:"글쓰기",
        autoRouteModel:"난이도별 자동 모델 배분",autoFailover:"한도 초과 시 자동 이어쓰기",
        autoRouteHelp:"쉬운 질문은 경량 모델로, 코딩·분석은 상급 모델로 자동 배분하고 한도 도달 시 두 번째 AI(또는 경량 모델)로 이어서 답합니다.",
        cmdPlaceholder:"명령, 테마, 모델, 최근 대화 검색…",cmdEmpty:"일치하는 명령이 없습니다.",
        cmdHintMove:"이동",cmdHintRun:"실행",cmdHintClose:"닫기",
        cmdCatQuick:"빠른 실행",cmdCatTheme:"테마 전환",cmdCatPreset:"추천 프리셋",cmdCatStyle:"응답 스타일",cmdCatModel:"모델 빠른 전환",cmdCatRecent:"최근 대화",
        cmdNewChat:"새 대화 시작",cmdOpenSettings:"앱 설정 열기",cmdOpenDev:"개발 모드 열기",cmdOpenKeys:"API 키 관리",cmdToggleSearch:"웹 검색 전환",cmdGeminiHandoff:"Gemini로 질문",
        cmdThemeDark:"다크 테마",cmdThemeLight:"라이트 테마",cmdThemeWinter:"겨울 (Nelta Crystal Fold)",
        cmdToastDark:"다크 테마를 적용했어요.",cmdToastLight:"라이트 테마를 적용했어요.",cmdToastWinter:"겨울 테마 (Nelta Crystal Fold)를 적용했어요.",cmdToastModel:"모델 전환: ",
        cmdVoiceInput:"음성으로 질문하기",voiceInputTitle:"음성으로 질문하기 (마이크)",voiceListening:"듣고 있어요… (눌러서 중지)",voiceUnsupported:"이 브라우저는 음성 입력을 지원하지 않습니다.",voiceNoPerm:"마이크 권한이 차단되어 있습니다. 브라우저 설정에서 허용해 주세요.",voiceNoSpeech:"음성이 감지되지 않았습니다. 다시 눌러 말씀해 주세요.",voiceSpeak:"읽어주기",voiceStopSpeak:"읽기 중지",voiceTtsUnsupported:"이 브라우저는 음성 읽기를 지원하지 않습니다.",
        cmdCameraPhoto:"사진 찍기 · 이미지 첨부",cameraPhotoTitle:"사진 찍기 · 이미지 첨부 (최대 3장)",cameraDefaultPrompt:"이 사진을 보고 핵심 내용을 설명해 줘.",cameraMaxPhotos:"사진은 한 번에 최대 3장까지 첨부할 수 있어요.",cameraReadFail:"이미지를 불러오지 못했습니다. 다른 사진을 선택해 주세요.",cameraAttachedAria:"첨부 사진",cameraRemovePhoto:"사진 제거",
        shareMsg:"공유",shareDone:"답변을 공유했어요.",shareIncomingToast:"공유받은 내용을 입력창에 불러왔어요.",
        followupAria:"빠른 후속 요청",followupSummarize:"3줄 요약",followupSimplify:"쉽게 설명",followupTranslate:"영어 번역",followupPromptSummarize:"방금 답변의 핵심만 3줄로 깔끔하게 요약해 줘.",followupPromptSimplify:"방금 답변을 전문 용어 없이 누구나 이해할 수 있게 쉽게 다시 설명해 줘.",followupPromptTranslate:"방금 답변을 자연스러운 영어로 번역해 줘.",
        historyTitle:"대화 기록",newChat:"＋ 새 대화",historySearch:"대화 제목 검색",
        modelWorkspace:"MODEL WORKSPACE",sideTitle:"모델 구성",sideModelDetailsLabel:"모델 상세 설정",closeMenuAria:"메뉴 닫기",provider:"제공사",modelId:"모델 ID",
        modelPlaceholder:"모델 목록 불러오기",modelHelp:"모델 ID를 직접 입력하거나 ↻를 눌러 사용 가능한 모델을 불러오세요.",
        reasoning:"추론 강도",reasoningOpts:["자동 · 가성비","low · 낮음","medium · 보통","high · 높음","xhigh · 매우 높음","max · 최대"],
        reasoningHelp:"자동은 추가 API 호출 없이 요청 난도를 보고 강도를 조절합니다. OpenRouter는 모델별 지원 여부가 다를 수 있어요.",
        secondAi:"두 번째 AI 설정",secondAiOpen:"두 번째 AI 설정 닫기",secondAiHelp:"기본 대화는 주 AI 한 개로 진행합니다. 필요할 때 답변 아래 버튼으로 두 번째 AI 검토를 요청하세요.",
        compareProvider:"두 번째 AI 제공사",compareModel:"두 번째 AI 모델 ID",compareReasoning:"두 번째 AI 추론 강도",
        openCompareKeys:"두 번째 AI API 키 설정",
        keyManage:"키 관리",sideNote:"요청은 선택한 제공사로 직접 전송되며, 이용 요금은 해당 계정에 청구될 수 있어요.",
        keyReady:"API 키가 등록되어 있어요",keyNeeded:"API 키를 설정해 주세요",keyCountSuffix:"개 등록",
        chatNew:"새 대화",chatStartSub:"모델과 대화를 시작해 보세요",saveWait:"저장 대기",
        welcomeTitle:"생각이 닿는 가장 선명한 AI, Nelta.",
        welcomeSub:"먼저 주 AI가 답합니다. 더 깊게 검토하고 싶을 때 두 번째 AI가 초안을 점검하고 주 AI가 최종 답변을 완성합니다.",
        sugg:[
          ["쉽게 이해하기","복잡한 주제를 쉬운 말로 풀어 달라고 해보세요","복잡한 주제를 쉽게 설명해 줘."],
          ["코드 도움받기","코드나 오류 메시지를 붙여 넣어 보세요","이 코드의 오류 원인을 찾아서 수정 방법을 알려줘."],
          ["아이디어 얻기","일상에 필요한 제안을 받아보세요","이번 주말에 할 만한 일을 예산별로 추천해 줘."],
          ["글 다듬기","번역이나 문장 편집을 부탁해 보세요","이 문장을 자연스러운 영어로 번역하고 표현을 설명해 줘."]
        ],
        promptPlaceholder:"메시지를 입력하세요",hintSend:"Enter 전송 · Shift+Enter 줄바꿈",hintNewline:"Enter 줄바꿈 · 전송 버튼으로 보내기",
        geminiBtn:"Gemini로 질문",webSearchOff:"웹 검색",webSearchOn:"검색 ON",webSearchTitle:"웹 검색 (전체 AI 공용 · 자동 이어쓰기)",footnote:"AI 답변은 틀릴 수 있습니다. 민감한 개인정보는 입력하지 마세요.",
        settingsTitle:"앱 설정",settingsSub:"언어, 테마, 동기화, 검색, 크레딧, 데이터를 관리합니다.",
        setTabGeneralPc:"일반",setTabGeneralMob:"일반",setTabSyncPc:"동기화 · 백업",setTabSyncMob:"동기화",setTabSearchPc:"웹 검색",setTabSearchMob:"웹 검색",setTabCreditsPc:"API · 크레딧",setTabCreditsMob:"키·크레딧",setTabDataPc:"데이터",setTabDataMob:"데이터",
        setStatusCloud:"AWS",setStatusLocal:"로컬",setStatusWinter:"겨울",
        secDisplay:"화면 및 입력",lblLang:"표시 언어",lblTheme:"화면 테마",themeOpts:["다크","라이트"],
        lblBg:"배경 스타일",bgOpts:["옵시디언 티타늄","버밀리온 선셋 (주황·난로빛)","눈 내리는 겨울밤","노르딕 오로라","아틱 크리스털 (62.5°)","미드나잇 레인","모노 스튜디오"],
        lblWinterEvent:"겨울 이벤트",winterEventOpts:["자동 · Crystal Fold (12~1월)","항상 켜기 · Crystal Fold","심플 · Nordic Line","끄기"],
        lblEnter:"Enter 키 동작",enterOpts:["Enter로 전송","Enter로 줄바꿈"],
        lblSound:"효과음",soundOpts:["끔","티타늄 펠트 (포근한 저음)","크리스탈 벨 (맑은 유리종)","넬타 콕핏 (기계식 클릭)","우드 마림바 (따뜻한 타악기)","딥 펄스 (묵직한 진동)","윈터 오르골 (겨울 뮤직박스)","레트로 칩 (8비트)"],previewSound:"미리듣기",
        secNotify:"알림 및 사운드",lblSoundVolume:"볼륨",volumeOpts:["낮음","보통","높음"],
        lblNotifyOs:"백그라운드 OS 알림",lblNotifyPrivacy:"잠금화면 내용 숨김",lblNotifyQuietNight:"야간 무음 (23~07시)",lblNotifyVibrate:"진동",
        notifyPermGranted:"허용",notifyPermDenied:"차단",notifyPermOff:"꺼짐",notifyPermUnsupported:"미지원",
        notifyHintDenied:"브라우저에서 알림이 차단되어 있습니다. 주소창 사이트 설정에서 허용하면 사용할 수 있어요.",
        notifyHintUnsupported:"이 브라우저는 OS 알림을 지원하지 않습니다. (창 제목·배지는 계속 작동합니다)",
        notifyToastEnabled:"백그라운드 OS 알림을 켰어요.",notifyToastDenied:"브라우저 알림 권한이 허용되지 않았습니다.",
        notifyPreviewMutedToast:"효과음이 ‘끔’ 상태여서 기본 톤으로 1회 시연했어요.",
        notifyTitleReply:"Nelta",notifyBodyReply:"AI 답변이 완료되었습니다.",
        notifyTitleDev:"Nelta · 개발 작업 완료",notifyBodyDev:"개발 모드 작업이 끝났습니다. Diff를 확인하세요.",
        notifyTitleDeploy:"Nelta · 배포 완료",notifyBodyDeploy:"앱 반영/배포 작업이 완료되었습니다.",
        notifyTitleError:"Nelta · 확인 필요",notifyBodyError:"작업 중 오류가 발생했습니다. 앱에서 확인해 주세요.",
        notifyBadgeDone:"완료",notifyBadgeError:"오류",
        notifyActionChat:"채팅 응답",notifyActionAuto:"자동 수정 루프",notifyActionReview:"합동 리뷰",notifyActionQuick:"빠른 패치",notifyActionPcInstall:"PC 앱 반영",notifyActionAwsDeploy:"모바일(AWS) 배포",
        lblPortrait:"휴대폰 화면",lockPortrait:"세로 화면 설정",
        setGeneralHint:"화면 테마·입력 방식과 홈 화면 설치(PWA) 세로 고정을 제어합니다.",
        secCloud:"기기 간 동기화",lblCloudUrl:"AWS 앱 주소",lblCloudToken:"개인 연결 암호",
        connectCloud:"AWS 연결",syncNow:"지금 동기화",disconnect:"연결 해제",
        changeToken:"연결 암호 변경",disconnectDevice:"이 기기 연결 해제",
        secMybox:"MYBOX 백업",lblMyboxToken:"개인 액세스 토큰",connectMybox:"MYBOX 연결",syncMybox:"지금 백업",
        setSearchUsageTitle:"이번 달 웹 검색 사용량",setRefreshSearchUsage:"사용량 갱신",setRefreshing:"갱신 중…",setBraveCapLabel:"과금 방지 월 상한",setSearchGuideSummary:"검색 엔진 자동 전환 안내",
        setKeyRegistered:"등록됨",setKeyUnregistered:"미등록",setKeyPartial:"일부 등록",
        secKeys:"API 키",rememberPc:"이 PC에 API 키 기억하기",rememberDevice:"이 기기에 API 키 기억하기",manageKeys:"API 키 관리",
        secBilling:"크레딧 및 사용량",setBillingSub:"제공사 잔액과 앱 사용량을 확인합니다.",refreshAll:"새로고침",
        setBillingMoreKey:"조회 키 · 링크",setBillingMoreInfo:"안내 · 링크",
        secData:"대화 데이터",exportChats:"대화 내보내기",importChats:"가져오기",deleteAll:"전체 기록 삭제",
        setExportNote:"내보내기 파일에는 대화·모델 설정만 포함되며 API 키는 제외됩니다.",
        setDangerTitle:"위험 구역",setDangerDesc:"저장된 대화를 모두 삭제합니다. 내보낸 백업 파일이 없으면 복구할 수 없습니다.",
        setConfirmDefault:"작업을 진행할까요?",setConfirmRun:"실행",setConfirmCancel:"취소",
        setConfirmDeleteAll:"저장된 대화를 모두 삭제할까요? 내보낸 백업이 없으면 복구할 수 없습니다.",setConfirmDeleteAllBtn:"전체 삭제 실행",
        setConfirmDisconnectDesktop:"이 PC의 AWS 클라우드 동기화 연결을 해제할까요? 저장된 대화는 유지됩니다.",
        setConfirmDisconnectDevice:"이 기기의 연결 암호와 저장된 API 키를 모두 지우고 연결을 해제할까요? 클라우드 대화는 유지됩니다.",
        setConfirmDisconnectMybox:"MYBOX 백업 연결을 해제할까요? 기존 백업 파일은 유지됩니다.",setConfirmDisconnectBtn:"연결 해제",
        keysTitle:"API 키 관리",keysSub:"필요한 제공사의 키를 이 기기에 등록하세요.",saveKey:"이 제공사에 저장",keyHelp:"키 발급 페이지 ↗",
        cloudTitle:"내 클라우드에 연결",cloudSub:"개인 동기화 암호를 입력하면 이 기기의 대화와 설정을 불러옵니다.",
        rememberCloud:"이 기기에 연결 암호 저장",unlockCloud:"연결하고 시작",
        devLockTitle:"개발 모드 잠금",devLockSub:"암호를 확인한 뒤 프로젝트 파일 접근과 변경 기능을 엽니다.",devUnlock:"잠금 해제",devLockDisabledDesc:"보안상 일반 실행에서는 개발 모드(로컬 파일 수정·배포)가 꺼져 있습니다. Windows에서는 run-dev.bat을 실행하거나 아래 명령으로 다시 시작해 주세요.",devLockCopyCmd:"명령어 복사",devLockCopied:"실행 명령어를 복사했어요.",
        devTitle:"개발 모드",devSub:"0토큰 자동 판단 · Diff 확인 후 안전 적용·배포",
        devTaskMainLabel:"무엇을 고치거나 점검할까요?",devQuickChoose:"작업 프로젝트 폴더 변경",devQuickChooseEmpty:"폴더 선택",devQuickInstallPc:"PC 반영",devQuickDeployMobile:"AWS 배포",
        devCopyExternalPrompt:"외부 AI 프롬프트 복사",devCopyPreparing:"프롬프트 준비 중…",devRecFilesLabel:"추천 파일",devPickFilesMore:"파일 직접 고르기",devResetAutopilot:"자동 초기화",
        devAutopilotAutoBadge:"0토큰 자동 판단",devAutopilotManualBadge:"수동 지정",
        devPlanModeOpts:["자동 수정 루프","빠른 수정","심층 검토"],
        devSmartRunAuto:"자동 수정 실행",devSmartRunQuick:"빠른 패치 생성",devSmartRunReview:"심층 검토 시작",devSmartRunNoKey:"API 키 설정",devSmartStop:"중지",
        devToggleAdvancedOpen:"고급 · 수동 설정",devToggleAdvancedClose:"고급 설정 접기",
        devAdvancedSummary:"고급 · 수동 설정 (파일 전체 목록 · 4역할 지정 · 프리셋 · 프로젝트 검사)",
        devQuickExamples:["버그 수리","화면·문구","설계·감사"],
        devExcerptTag:"발췌",devExcerptTip:"대형 파일 (스마트 발췌 권장)",
        devRecEmptyNoWs:"폴더를 선택하면 요청에 맞는 파일 최대 3개를 자동 추천합니다.",devRecEmptyNoTask:"요청을 입력하면 관련 파일을 최대 3개 자동 추천합니다.",
        devRecManualPrefix:"수동 선택 ",devRecFilesUnit:"개 파일",devRecExtraSuffix:"개 추가 선택됨",
        devReasonIdle:"요청을 입력하면 0토큰으로 모드·파일·AI 역할을 자동 배정합니다 · 원본 보호",
        devReasonReview:"설계·감사 키워드 감지 · 구조화 3발언 합동 리뷰 · 파일 수정 없음",
        devReasonAutoBug:"버그·로직 범위 감지 · 0토큰 구문검사 · 최대 3회 · 원본 보호",
        devReasonQuickUi:"UI·문구 수정 감지 · 단일 패치 생성 · Diff 확인 후 적용",
        devReasonQuickSingle:"단일 파일·간결 요청 · 빠른 패치 생성 · 원본 보호",
        devReasonAutoMulti:"다중 파일·복합 요청 · 0토큰 구문검사 · 최대 2회 · 원본 보호",
        devPinMode:"모드 고정",devPinFiles:"파일 고정",devPinRoles:"역할 고정",devSmartExcerptHint:"스마트 발췌 권장",
        devNoProviderSummary:"연결된 AI 없음 · 외부 AI 프롬프트 복사 추천",
        devConfirmDefaultMsg:"작업을 진행할까요?",devConfirmOk:"확인",devConfirmCancel:"취소",devDeployDrawerClose:"접기",
        devAppliedDoneShort:"적용 완료",devDeployMobDone:"모바일 배포 완료",devDeployPcDone:"PC 반영 완료",
        step1:"준비",step2:"실행·검토",step3:"Diff·적용",step4:"배포",
        modeReview:"심층 검토",modeQuick:"빠른 수정",modeAuto:"자동 루프",modeHelpTitle:"언제 어떤 모드를 쓰면 되나요?",modeHelpTip:"언제 어떤 모드를 쓰는지 보기",reasoningHelpTitle:"추론 강도는 어떻게 고르나요?",reasoningHelpTip:"추론 강도 차이 보기",compareHelpTitle:"두 번째 AI는 언제 쓰나요?",compareHelpTip:"두 번째 AI 역할 보기",autoHelpTitle:"4개 역할과 자동 루프 옵션 안내",autoHelpTip:"자동 루프 옵션 설명 보기",chatPresetsTitle:"용도별 추천 세팅",chatPresetHelpTitle:"채팅 용도별 추천 세팅",chatPresetHelpTip:"용도별 추천 세팅 설명 보기",devAutoPresetsTitle:"작업별 추천 AI 세팅 (1클릭 적용)",devAutoPresetsSub:"미등록 AI는 연결된 모델로 자동 맞춤",
        chooseFolder:"프로젝트 폴더 선택",refreshFiles:"새로고침",directPath:"폴더 경로를 직접 입력",usePath:"경로 열기",
        fileSearch:"파일 이름 검색…",selMeeting:"핵심 48KB",selSuggested:"추천 파일",selAll:"한도 내 전체",selClear:"선택 해제",
        presets:["종합 개선 검토","버그 원인·수정","모바일·UI 다듬기","보안·비용 점검","직접 쓰기"],
        quickPlan:"바로 변경안 만들기",quickAdvice:"먼저 Gemini 조언 받기",
        reviewWay:"리뷰 방식",reviewOpts:["구조화 합동 리뷰 · 3발언 (추천)","자유 토론 · 2회 왕복 (4발언)","자유 토론 · 4회 왕복 (8발언)","자유 토론 · 6회 왕복 (12발언)"],
        reviewTime:"시간 제한 · 분",reviewStart:"합동 리뷰 시작",reviewStop:"중지",reviewCopy:"최종안 복사",
        geminiAdvice:"리뷰 최종안 + 파일로 Gemini 조언 받기",geminiAdvicePlain:"선택 파일로 Gemini 조언 받기",
        createPlan:"직접 변경안 만들기",finalReview:"Gemini 2차 검토 (선택)",applyPlan:"변경 적용",undoPlan:"적용 되돌리기",
        deployHeading:"상시 배포 · PC / 모바일(AWS)",deploySub:"외부 에이전트 수정 후에도 3단계 없이 바로 PC 앱과 모바일(AWS)에 반영할 수 있습니다.",deployRegion:"AWS 리전",deployMobile:"모바일(AWS) 업데이트 배포",installPc:"PC 앱 설치 반영",checkUpdate:"앱 업데이트 확인",checkingUpdate:"확인 중…",pwaUpdateReady:"새 모바일 앱 버전이 준비되었어요.",applyUpdate:"지금 업데이트",dismissUpdate:"나중에",currentVer:"현재 버전: ",latestVersion:"이미 최신 버전입니다.",updateFoundToast:"새 버전이 감지되었어요! 상단 ‘지금 업데이트’를 눌러 주세요.",updateCheckFail:"업데이트를 확인하지 못했습니다. 네트워크를 확인해 주세요.",langChanged:"표시 언어를 한국어로 변경했어요."
      },
      en:{
        langCode:"EN",langName:"English",
        menu:"Menu",autoSave:"Auto-saved",localOnly:"Running locally",devMode:"Dev Mode",settingsBtn:"Settings",
        cmdOpenBtn:"Command",cmdOpenTitle:"Open Command Palette (Ctrl+K)",
        presetQuick:"Quick",presetBalanced:"Write",presetDeep:"Deep",
        styleAuto:"Balanced",styleConcise:"Concise",styleDeep:"Deep",styleCode:"Code",styleWrite:"Write",
        autoRouteModel:"Auto-route by complexity",autoFailover:"Auto-failover on quota limit",
        autoRouteHelp:"Routes quick prompts to light models, coding/analysis to stronger models, and fails over automatically when limits hit.",
        cmdPlaceholder:"Search commands, themes, models, chats…",cmdEmpty:"No matching commands.",
        cmdHintMove:"Navigate",cmdHintRun:"Run",cmdHintClose:"Close",
        cmdCatQuick:"Quick Actions",cmdCatTheme:"Theme",cmdCatPreset:"Presets",cmdCatStyle:"Response Style",cmdCatModel:"Switch Model",cmdCatRecent:"Recent Chats",
        cmdNewChat:"Start New Chat",cmdOpenSettings:"Open Settings",cmdOpenDev:"Open Developer Mode",cmdOpenKeys:"API Key Manager",cmdToggleSearch:"Toggle Web Search",cmdGeminiHandoff:"Ask Gemini",
        cmdThemeDark:"Dark Theme",cmdThemeLight:"Light Theme",cmdThemeWinter:"Winter (Nelta Crystal Fold)",
        cmdToastDark:"Switched to Dark theme.",cmdToastLight:"Switched to Light theme.",cmdToastWinter:"Switched to Winter (Nelta Crystal Fold).",cmdToastModel:"Model switched: ",
        cmdVoiceInput:"Voice Input (Microphone)",voiceInputTitle:"Ask by voice (Microphone)",voiceListening:"Listening… (Tap to stop)",voiceUnsupported:"Voice input is not supported in this browser.",voiceNoPerm:"Microphone permission is blocked. Allow it in browser settings.",voiceNoSpeech:"No speech detected. Tap again to speak.",voiceSpeak:"Read aloud",voiceStopSpeak:"Stop reading",voiceTtsUnsupported:"Text-to-speech is not supported in this browser.",
        cmdCameraPhoto:"Camera / Attach Photo",cameraPhotoTitle:"Take photo or attach image (up to 3)",cameraDefaultPrompt:"Please look at this photo and explain the key details.",cameraMaxPhotos:"You can attach up to 3 photos at a time.",cameraReadFail:"Could not read the image. Please try another photo.",cameraAttachedAria:"Attached photos",cameraRemovePhoto:"Remove photo",
        shareMsg:"Share",shareDone:"Shared reply.",shareIncomingToast:"Loaded shared content into prompt.",
        followupAria:"Quick follow-up actions",followupSummarize:"3-Line Summary",followupSimplify:"Explain Simply",followupTranslate:"Translate to Korean",followupPromptSummarize:"Summarize your previous answer in 3 concise bullet points.",followupPromptSimplify:"Explain your previous answer in simple, plain language without jargon.",followupPromptTranslate:"Translate your previous answer into natural Korean.",
        historyTitle:"Conversations",newChat:"＋ New Chat",historySearch:"Search conversations",
        modelWorkspace:"MODEL WORKSPACE",sideTitle:"Model Setup",sideModelDetailsLabel:"Model Details",closeMenuAria:"Close menu",provider:"Provider",modelId:"Model ID",
        modelPlaceholder:"Load model list",modelHelp:"Type a model ID directly or click ↻ to load available models.",
        reasoning:"Reasoning Effort",reasoningOpts:["Auto · Balanced","low · Low","medium · Medium","high · High","xhigh · Very High","max · Max"],
        reasoningHelp:"Auto adjusts effort locally by prompt complexity without extra API calls. Support varies by OpenRouter model.",
        secondAi:"Second AI Review",secondAiOpen:"Close Second AI",secondAiHelp:"Standard chat uses the primary AI. Activate the second AI below any reply when you want deeper review.",
        compareProvider:"Second AI Provider",compareModel:"Second AI Model ID",compareReasoning:"Second AI Reasoning",
        openCompareKeys:"Configure Second AI Key",
        keyManage:"API Keys",sideNote:"Requests are sent directly to your selected provider and billed to your account.",
        keyReady:"API key configured",keyNeeded:"Please set an API key",keyCountSuffix:" saved",
        chatNew:"New Chat",chatStartSub:"Start a conversation with your model",saveWait:"Ready",
        welcomeTitle:"Clearer Answers, Built for Precision.",
        welcomeSub:"Start fast with your primary AI. Whenever you need depth, let a second AI critique the draft and refine the final answer.",
        sugg:[
          ["Explain Simply","Break down a complex topic in plain language","Explain a complex topic in simple, clear terms."],
          ["Debug Code","Paste code or an error trace for a quick fix","Find the bug in this code and show how to fix it."],
          ["Brainstorm Ideas","Get practical options tailored to your budget","Suggest weekend plans organized by budget."],
          ["Polish Writing","Translate or refine tone with clear notes","Translate this into natural English and explain key phrasing."]
        ],
        promptPlaceholder:"Message Nelta…",hintSend:"Enter to send · Shift+Enter for new line",hintNewline:"Enter for new line · Tap send button",
        geminiBtn:"Ask Gemini",webSearchOff:"Web Search",webSearchOn:"Search ON",webSearchTitle:"Web Search (All AIs · Auto-Failover)",footnote:"AI responses may be inaccurate. Avoid entering sensitive personal data.",
        settingsTitle:"Settings",settingsSub:"Manage language, theme, sync, search, credits, and data.",
        setTabGeneralPc:"General",setTabGeneralMob:"General",setTabSyncPc:"Sync & Backup",setTabSyncMob:"Sync",setTabSearchPc:"Web Search",setTabSearchMob:"Search",setTabCreditsPc:"API & Credits",setTabCreditsMob:"Keys",setTabDataPc:"Data",setTabDataMob:"Data",
        setStatusCloud:"AWS",setStatusLocal:"Local",setStatusWinter:"Winter",
        secDisplay:"Display & Input",lblLang:"Language",lblTheme:"Theme",themeOpts:["Dark","Light"],
        lblBg:"Background Style",bgOpts:["Obsidian Titanium","Vermilion Sunset (Warm Orange)","Winter Snowfall","Nordic Aurora","Arctic Crystal (62.5°)","Midnight Rain","Mono Studio"],
        lblWinterEvent:"Winter Event",winterEventOpts:["Auto · Crystal Fold (Dec–Jan)","Always On · Crystal Fold","Simple · Nordic Line","Off"],
        lblEnter:"Enter Key Action",enterOpts:["Enter to send","Enter for new line"],
        lblSound:"Sound",soundOpts:["Off","Titanium Felt (Warm)","Crystal Bell (Bright)","Nelta Cockpit (Crisp Click)","Wood Marimba (Acoustic)","Deep Pulse (Low Haptic)","Winter Music Box","Retro Chip (8-Bit)"],previewSound:"Preview",
        secNotify:"Notifications & Sound",lblSoundVolume:"Volume",volumeOpts:["Low","Normal","High"],
        lblNotifyOs:"Background OS Alerts",lblNotifyPrivacy:"Hide Lock Screen Preview",lblNotifyQuietNight:"Quiet Hours (23–07)",lblNotifyVibrate:"Vibration",
        notifyPermGranted:"Allowed",notifyPermDenied:"Blocked",notifyPermOff:"Off",notifyPermUnsupported:"Unsupported",
        notifyHintDenied:"Notifications are blocked in browser settings. Allow this site in the address bar to enable.",
        notifyHintUnsupported:"This browser does not support OS notifications (tab title & badge remain active).",
        notifyToastEnabled:"Background OS alerts enabled.",notifyToastDenied:"Notification permission was not granted.",
        notifyPreviewMutedToast:"Sound is off — played a one-time sample tone.",
        notifyTitleReply:"Nelta",notifyBodyReply:"AI reply is ready.",
        notifyTitleDev:"Nelta · Dev Task Done",notifyBodyDev:"Developer task finished. Review the Diff in Nelta.",
        notifyTitleDeploy:"Nelta · Deploy Complete",notifyBodyDeploy:"App update/deployment finished.",
        notifyTitleError:"Nelta · Attention Needed",notifyBodyError:"An error occurred. Please check the app.",
        notifyBadgeDone:"Done",notifyBadgeError:"Error",
        notifyActionChat:"Chat Reply",notifyActionAuto:"Auto Fix Loop",notifyActionReview:"Joint Review",notifyActionQuick:"Quick Patch",notifyActionPcInstall:"PC App Update",notifyActionAwsDeploy:"AWS Mobile Deploy",
        lblPortrait:"Mobile Screen",lockPortrait:"Lock Portrait",
        setGeneralHint:"Controls appearance, input behavior, and portrait lock for installed PWA mode.",
        secCloud:"Cross-Device Sync",lblCloudUrl:"AWS App URL",lblCloudToken:"Personal Sync Secret",
        connectCloud:"Connect AWS",syncNow:"Sync Now",disconnect:"Disconnect",
        changeToken:"Change Sync Secret",disconnectDevice:"Disconnect This Device",
        secMybox:"MYBOX Backup",lblMyboxToken:"Personal Access Token",connectMybox:"Connect MYBOX",syncMybox:"Backup Now",
        setSearchUsageTitle:"Monthly Web Search Usage",setRefreshSearchUsage:"Refresh Usage",setRefreshing:"Refreshing…",setBraveCapLabel:"Monthly Cost-Guard Cap",setSearchGuideSummary:"Search engine failover guide",
        setKeyRegistered:"Saved",setKeyUnregistered:"Not set",setKeyPartial:"Partial",
        secKeys:"API Keys",rememberPc:"Remember API keys on this PC",rememberDevice:"Remember API keys on this device",manageKeys:"Manage API Keys",
        secBilling:"Credits & Usage",setBillingSub:"Inspect provider balances and local app usage.",refreshAll:"Refresh",
        setBillingMoreKey:"Billing Key · Links",setBillingMoreInfo:"Info · Links",
        secData:"Conversation Data",exportChats:"Export JSON",importChats:"Import JSON",deleteAll:"Delete All Chats",
        setExportNote:"Exports include chats and model settings, never API keys.",
        setDangerTitle:"Danger Zone",setDangerDesc:"Permanently delete all saved chats. Cannot be undone without an exported backup.",
        setConfirmDefault:"Proceed with this action?",setConfirmRun:"Confirm",setConfirmCancel:"Cancel",
        setConfirmDeleteAll:"Delete all saved conversations? This cannot be undone without a backup.",setConfirmDeleteAllBtn:"Delete All",
        setConfirmDisconnectDesktop:"Disconnect AWS cloud sync on this PC? Saved chats remain intact.",
        setConfirmDisconnectDevice:"Clear saved sync secret and API keys on this device? Cloud chats remain intact.",
        setConfirmDisconnectMybox:"Disconnect MYBOX backup? Existing backup files remain in MYBOX.",setConfirmDisconnectBtn:"Disconnect",
        keysTitle:"API Key Manager",keysSub:"Register API keys for the providers you want to use.",saveKey:"Save Key",keyHelp:"Get API key ↗",
        cloudTitle:"Connect to Cloud",cloudSub:"Enter your personal sync secret to load synced chats and settings.",
        rememberCloud:"Remember sync secret on this device",unlockCloud:"Connect & Start",
        devLockTitle:"Developer Mode Lock",devLockSub:"Enter your passphrase to access project files and code edits.",devUnlock:"Unlock",devLockDisabledDesc:"For security, Developer Mode (local file edits & deploy) is disabled by default. On Windows run run-dev.bat, or restart with the command below.",devLockCopyCmd:"Copy Command",devLockCopied:"Launch command copied.",
        devTitle:"Developer Mode",devSub:"0-token Autopilot · Preview Diff before applying or deploying",
        devTaskMainLabel:"What would you like to fix or audit?",devQuickChoose:"Change project folder",devQuickChooseEmpty:"Select Folder",devQuickInstallPc:"Update PC",devQuickDeployMobile:"Deploy AWS",
        devCopyExternalPrompt:"Copy External AI Prompt",devCopyPreparing:"Preparing prompt…",devRecFilesLabel:"Suggested Files",devPickFilesMore:"Pick Files Manually",devResetAutopilot:"Reset Auto",
        devAutopilotAutoBadge:"0-Token Autopilot",devAutopilotManualBadge:"Manual Override",
        devPlanModeOpts:["Auto Fix Loop","Quick Patch","Deep Review"],
        devSmartRunAuto:"Run Auto Loop",devSmartRunQuick:"Generate Quick Patch",devSmartRunReview:"Start Deep Review",devSmartRunNoKey:"Set API Key",devSmartStop:"Stop",
        devToggleAdvancedOpen:"Advanced · Manual",devToggleAdvancedClose:"Hide Advanced",
        devAdvancedSummary:"Advanced · Manual Controls (All Files · 4-Role Setup · Presets · Project Checks)",
        devQuickExamples:["Fix Bug","UI & Copy","Design Audit"],
        devExcerptTag:"Excerpt",devExcerptTip:"Large file (Smart Excerpt recommended)",
        devRecEmptyNoWs:"Select a project folder to auto-suggest up to 3 relevant files.",devRecEmptyNoTask:"Describe your task to auto-suggest up to 3 relevant files.",
        devRecManualPrefix:"Selected ",devRecFilesUnit:" files",devRecExtraSuffix:" more selected",
        devReasonIdle:"Describe your task for 0-token mode, file, and AI role routing · Originals protected",
        devReasonReview:"Audit/design intent detected · Structured 3-turn joint review · Read-only",
        devReasonAutoBug:"Bug/logic scope detected · 0-token syntax check · Max 3 iters · Originals protected",
        devReasonQuickUi:"UI/copy edit detected · Single patch generation · Preview Diff before apply",
        devReasonQuickSingle:"Single-file concise task · Fast patch generation · Originals protected",
        devReasonAutoMulti:"Multi-file task detected · 0-token syntax check · Max 2 iters · Originals protected",
        devPinMode:"Mode pinned",devPinFiles:"Files pinned",devPinRoles:"Roles pinned",devSmartExcerptHint:"Smart Excerpt recommended",
        devNoProviderSummary:"No AI connected · Copy External AI Prompt recommended",
        devConfirmDefaultMsg:"Proceed with this action?",devConfirmOk:"Confirm",devConfirmCancel:"Cancel",devDeployDrawerClose:"Close",
        devAppliedDoneShort:"Applied",devDeployMobDone:"AWS Deployed",devDeployPcDone:"PC Updated",
        step1:"Prepare",step2:"Review",step3:"Apply",step4:"Deploy",
        modeReview:"Deep Review",modeQuick:"Quick Edit",modeAuto:"Auto Loop",modeHelpTitle:"Which mode should I use?",modeHelpTip:"Show mode guide",reasoningHelpTitle:"How to pick Reasoning Effort?",reasoningHelpTip:"Show reasoning effort guide",compareHelpTitle:"When is the Second AI used?",compareHelpTip:"Show second AI roles",autoHelpTitle:"4 Roles & Auto Loop Options",autoHelpTip:"Show Auto Loop options guide",chatPresetsTitle:"Quick Task Presets",chatPresetHelpTitle:"Chat Task Presets",chatPresetHelpTip:"Show chat preset guide",devAutoPresetsTitle:"Recommended Presets (1-Click)",devAutoPresetsSub:"Auto-adapts to your connected providers",
        chooseFolder:"Choose Folder",refreshFiles:"Refresh",directPath:"Enter folder path manually",usePath:"Open Path",
        fileSearch:"Filter files…",selMeeting:"Core 48KB",selSuggested:"Recommended",selAll:"Max Within Limit",selClear:"Clear",
        presets:["Full Audit","Find & Fix Bugs","Mobile & UI Polish","Security & Cost","Custom Prompt"],
        quickPlan:"Create Patch Now",quickAdvice:"Ask Gemini First",
        reviewWay:"Review Mode",reviewOpts:["Structured Review · 3 Turns (Recommended)","Free Debate · 2 Rounds (4 Turns)","Free Debate · 4 Rounds (8 Turns)","Free Debate · 6 Rounds (12 Turns)"],
        reviewTime:"Time Limit · min",reviewStart:"Start Review",reviewStop:"Stop",reviewCopy:"Copy Final Plan",
        geminiAdvice:"Ask Gemini with Review + Files",geminiAdvicePlain:"Ask Gemini with Selected Files",
        createPlan:"Create Patch Directly",finalReview:"Gemini 2nd Review (Optional)",applyPlan:"Apply Changes",undoPlan:"Undo Last Apply",
        deployHeading:"Always-On Deploy · PC / Mobile (AWS)",deploySub:"Deploy directly to your installed PC app or Mobile AWS PWA anytime—even after editing with external agents.",deployRegion:"AWS Region",deployMobile:"Deploy Mobile (AWS) Update",installPc:"Update Installed PC App",checkUpdate:"Check for App Update",checkingUpdate:"Checking…",pwaUpdateReady:"A new mobile app version is ready.",applyUpdate:"Update Now",dismissUpdate:"Later",currentVer:"Current version: ",latestVersion:"You are already on the latest version.",updateFoundToast:"Update ready! Tap Update Now at the top.",updateCheckFail:"Could not check for updates. Check your connection.",langChanged:"Display language switched to English."
      },
      ja:{
        langCode:"JA",langName:"日本語",
        menu:"メニュー",autoSave:"自動保存",localOnly:"この端末で実行中",devMode:"開発モード",settingsBtn:"設定",
        cmdOpenBtn:"コマンド",cmdOpenTitle:"コマンドパレットを開く (Ctrl+K)",
        presetQuick:"日常・高速",presetBalanced:"文章・整理",presetDeep:"深い分析",
        styleAuto:"標準(バランス)",styleConcise:"簡潔",styleDeep:"精密分析",styleCode:"コード",styleWrite:"執筆",
        autoRouteModel:"難易度別の自動モデル配分",autoFailover:"上限到達時の自動フォールバック",
        autoRouteHelp:"簡単な質問は軽量モデル、コード・分析は上位モデルへ自動配分し、制限時は第2 AIへ切り替えます。",
        cmdPlaceholder:"コマンド、テーマ、モデル、最近の会話を検索…",cmdEmpty:"一致するコマンドがありません。",
        cmdHintMove:"移動",cmdHintRun:"実行",cmdHintClose:"閉じる",
        cmdCatQuick:"クイック操作",cmdCatTheme:"テーマ切替",cmdCatPreset:"プリセット",cmdCatStyle:"応答スタイル",cmdCatModel:"モデル切替",cmdCatRecent:"最近の会話",
        cmdNewChat:"新しい会話を開始",cmdOpenSettings:"アプリ設定を開く",cmdOpenDev:"開発モードを開く",cmdOpenKeys:"APIキー管理",cmdToggleSearch:"Web検索を切替",cmdGeminiHandoff:"Geminiに質問",
        cmdThemeDark:"ダークテーマ",cmdThemeLight:"ライトテーマ",cmdThemeWinter:"冬テーマ (Nelta Crystal Fold)",
        cmdToastDark:"ダークテーマに切り替えました。",cmdToastLight:"ライトテーマに切り替えました。",cmdToastWinter:"冬テーマ (Nelta Crystal Fold) を適用しました。",cmdToastModel:"モデル切替: ",
        cmdVoiceInput:"音声で質問する",voiceInputTitle:"音声で質問する (マイク)",voiceListening:"聞き取り中… (タップで停止)",voiceUnsupported:"このブラウザは音声入力に対応していません。",voiceNoPerm:"マイク権限がブロックされています。ブラウザ設定で許可してください。",voiceNoSpeech:"音声が検出されませんでした。もう一度お試しください。",voiceSpeak:"読み上げ",voiceStopSpeak:"停止",voiceTtsUnsupported:"このブラウザは音声読み上げに対応していません。",
        cmdCameraPhoto:"カメラ・画像を添付",cameraPhotoTitle:"写真を撮影・画像を添付 (最大3枚)",cameraDefaultPrompt:"この写真を見て要点を説明してください。",cameraMaxPhotos:"写真は一度に最大3枚まで添付できます。",cameraReadFail:"画像を読み込めませんでした。別の写真をお試しください。",cameraAttachedAria:"添付画像",cameraRemovePhoto:"画像を削除",
        shareMsg:"共有",shareDone:"回答を共有しました。",shareIncomingToast:"共有された内容を入力欄に読み込みました。",
        followupAria:"クイック追加リクエスト",followupSummarize:"3行要約",followupSimplify:"やさしく解説",followupTranslate:"英語に翻訳",followupPromptSummarize:"直前の回答の要点を3行で簡潔にまとめてください。",followupPromptSimplify:"直前の回答を専門用語なしでわかりやすく言い換えてください。",followupPromptTranslate:"直前の回答を自然な英語に翻訳してください。",
        historyTitle:"会話履歴",newChat:"＋ 新しい会話",historySearch:"会話タイトルを検索",
        modelWorkspace:"MODEL WORKSPACE",sideTitle:"モデル設定",sideModelDetailsLabel:"モデル詳細設定",closeMenuAria:"メニューを閉じる",provider:"プロバイダー",modelId:"モデルID",
        modelPlaceholder:"モデル一覧を読み込む",modelHelp:"モデルIDを直接入力するか、↻で利用可能なモデルを取得してください。",
        reasoning:"推論強度",reasoningOpts:["自動 · コスパ重視","low · 低","medium · 中","high · 高","xhigh · 超高","max · 最大"],
        reasoningHelp:"自動は追加API呼び出しなしで難易度に応じて強度を調整します。",
        secondAi:"第2 AI レビュー設定",secondAiOpen:"第2 AI 設定を閉じる",secondAiHelp:"通常は主AIのみで応答し、必要なときだけ第2 AIに下書きレビューを依頼できます。",
        compareProvider:"第2 AI プロバイダー",compareModel:"第2 AI モデルID",compareReasoning:"第2 AI 推論強度",
        openCompareKeys:"第2 AI のAPIキー設定",
        keyManage:"APIキー管理",sideNote:"リクエストは選択したプロバイダーへ直接送信され、利用料金が発生する場合があります。",
        keyReady:"APIキーが登録されています",keyNeeded:"APIキーを設定してください",keyCountSuffix:"件登録",
        chatNew:"新しい会話",chatStartSub:"モデルと会話を始めましょう",saveWait:"保存待機",
        welcomeTitle:"より鮮明な答えへ、Nelta。",
        welcomeSub:"まず主AIが素早く回答します。さらに深掘りしたいときは第2 AIが検証し、主AIが最終回答を仕上げます。",
        sugg:[
          ["わかりやすく理解","複雑なテーマをやさしい言葉で解説してもらう","複雑なテーマをわかりやすく説明して。"],
          ["コードの相談","コードやエラーメッセージを貼り付けて修正案を得る","このコードのバグ原因と修正方法を教えて。"],
          ["アイデア出し","予算や条件に合わせた提案をもらう","今週末にできることを予算別におすすめして。"],
          ["文章を整える","自然な翻訳や表現の改善を依頼する","この文章を自然な英語に翻訳して表現も解説して。"]
        ],
        promptPlaceholder:"メッセージを入力…",hintSend:"Enterで送信 · Shift+Enterで改行",hintNewline:"Enterで改行 · 送信ボタンで送信",
        geminiBtn:"Geminiに質問",webSearchOff:"Web検索",webSearchOn:"検索 ON",webSearchTitle:"Web検索 (全AI共通 · 自動切替)",footnote:"AIの回答には誤りが含まれる場合があります。機密情報は入力しないでください。",
        settingsTitle:"アプリ設定",settingsSub:"言語、テーマ、同期、検索、クレジット、データを管理します。",
        setTabGeneralPc:"一般",setTabGeneralMob:"一般",setTabSyncPc:"同期 · バックアップ",setTabSyncMob:"同期",setTabSearchPc:"Web検索",setTabSearchMob:"検索",setTabCreditsPc:"API · クレジット",setTabCreditsMob:"キー",setTabDataPc:"データ",setTabDataMob:"データ",
        setStatusCloud:"AWS",setStatusLocal:"ローカル",setStatusWinter:"冬",
        secDisplay:"画面と入力",lblLang:"表示言語",lblTheme:"テーマ",themeOpts:["ダーク","ライト"],
        lblBg:"背景スタイル",bgOpts:["オブシディアン・チタン","バーミリオン・サンセット","雪の降る冬夜","ノルディック・オーロラ","アークティック・クリスタル","ミッドナイト・レイン","モノスタジオ"],
        lblWinterEvent:"冬イベント",winterEventOpts:["自動 · Crystal Fold (12~1月)","常時オン · Crystal Fold","シンプル · Nordic Line","オフ"],
        lblEnter:"Enterキーの動作",enterOpts:["Enterで送信","Enterで改行"],
        lblSound:"効果音",soundOpts:["オフ","チタンフェルト (柔らか)","クリスタルベル (透明な鐘)","ネルタ精密 (クリック)","ウッドマリンバ (木琴)","ディープパルス (低音)","ウィンターオルゴール","レトロチップ (8ビット)"],previewSound:"試聴",
        secNotify:"通知とサウンド",lblSoundVolume:"音量",volumeOpts:["小","標準","大"],
        lblNotifyOs:"バックグラウンドOS通知",lblNotifyPrivacy:"ロック画面の内容を隠す",lblNotifyQuietNight:"夜間ミュート (23~07時)",lblNotifyVibrate:"バイブレーション",
        notifyPermGranted:"許可",notifyPermDenied:"拒否",notifyPermOff:"オフ",notifyPermUnsupported:"非対応",
        notifyHintDenied:"ブラウザで通知がブロックされています。アドレスバーのサイト設定から許可してください。",
        notifyHintUnsupported:"このブラウザはOS通知に非対応です（タブタイトル・バッジは継続動作します）。",
        notifyToastEnabled:"バックグラウンドOS通知をオンにしました。",notifyToastDenied:"ブラウザの通知権限が許可されませんでした。",
        notifyPreviewMutedToast:"効果音がオフのため基本トーンを1回再生しました。",
        notifyTitleReply:"Nelta",notifyBodyReply:"AIの回答が完了しました。",
        notifyTitleDev:"Nelta · 開発タスク完了",notifyBodyDev:"開発モードの作業が完了しました。Diffを確認してください。",
        notifyTitleDeploy:"Nelta · デプロイ完了",notifyBodyDeploy:"アプリ反映・デプロイが完了しました。",
        notifyTitleError:"Nelta · 確認が必要",notifyBodyError:"処理中にエラーが発生しました。アプリで確認してください。",
        notifyBadgeDone:"完了",notifyBadgeError:"エラー",
        notifyActionChat:"チャット回答",notifyActionAuto:"自動修正ループ",notifyActionReview:"合同レビュー",notifyActionQuick:"クイック修正",notifyActionPcInstall:"PCアプリ反映",notifyActionAwsDeploy:"AWSモバイル反映",
        lblPortrait:"モバイル画面",lockPortrait:"縦画面に固定",
        setGeneralHint:"外観・入力動作およびホーム画面PWA起動時の縦画面固定を制御します。",
        secCloud:"デバイス間同期",lblCloudUrl:"AWS アプリURL",lblCloudToken:"個人接続パスフレーズ",
        connectCloud:"AWS接続",syncNow:"今すぐ同期",disconnect:"接続解除",
        changeToken:"パスフレーズ変更",disconnectDevice:"この端末の接続を解除",
        secMybox:"MYBOX バックアップ",lblMyboxToken:"個人アクセストークン",connectMybox:"MYBOX接続",syncMybox:"今すぐバックアップ",
        setSearchUsageTitle:"今月のWeb検索使用量",setRefreshSearchUsage:"使用量を更新",setRefreshing:"更新中…",setBraveCapLabel:"課金防止の月間上限",setSearchGuideSummary:"検索エンジン自動切替ガイド",
        setKeyRegistered:"登録済",setKeyUnregistered:"未登録",setKeyPartial:"一部登録",
        secKeys:"APIキー",rememberPc:"このPCにAPIキーを保存",rememberDevice:"この端末にAPIキーを保存",manageKeys:"APIキー管理",
        secBilling:"クレジットと使用量",setBillingSub:"プロバイダー残高とアプリ使用量を確認します。",refreshAll:"更新",
        setBillingMoreKey:"照会キー · リンク",setBillingMoreInfo:"案内 · リンク",
        secData:"会話データ",exportChats:"JSON出力",importChats:"インポート",deleteAll:"全履歴を削除",
        setExportNote:"出力ファイルには会話・モデル設定のみ含まれ、APIキーは除外されます。",
        setDangerTitle:"危険エリア",setDangerDesc:"保存された会話をすべて削除します。バックアップがないと復元できません。",
        setConfirmDefault:"この操作を実行しますか？",setConfirmRun:"実行",setConfirmCancel:"キャンセル",
        setConfirmDeleteAll:"保存された会話をすべて削除しますか？バックアップがないと復元できません。",setConfirmDeleteAllBtn:"全削除を実行",
        setConfirmDisconnectDesktop:"このPCのAWSクラウド同期を解除しますか？保存済み会話は残ります。",
        setConfirmDisconnectDevice:"この端末のパスフレーズと保存済みAPIキーを消去して解除しますか？クラウド会話は残ります。",
        setConfirmDisconnectMybox:"MYBOXバックアップ接続を解除しますか？既存ファイルは残ります。",setConfirmDisconnectBtn:"接続解除",
        keysTitle:"APIキー管理",keysSub:"利用するプロバイダーのキーを登録してください。",saveKey:"このプロバイダーに保存",keyHelp:"キー発行ページ ↗",
        cloudTitle:"クラウドに接続",cloudSub:"個人同期パスフレーズを入力すると会話と設定を読み込みます。",
        rememberCloud:"この端末にパスフレーズを保存",unlockCloud:"接続して開始",
        devLockTitle:"開発モードロック",devLockSub:"パスフレーズを確認後、プロジェクトファイル編集を開きます。",devUnlock:"ロック解除",devLockDisabledDesc:"セキュリティ保護のため、通常起動では開発モード（ローカル編集・デプロイ）は無効です。Windowsでは run-dev.bat を実行するか、以下のコマンドで再起動してください。",devLockCopyCmd:"コマンドをコピー",devLockCopied:"起動コマンドをコピーしました。",
        devTitle:"開発モード",devSub:"0トークン自動判定 · Diff確認後に安全適用・デプロイ",
        devTaskMainLabel:"何を修正または診断しますか？",devQuickChoose:"プロジェクトフォルダ変更",devQuickChooseEmpty:"フォルダ選択",devQuickInstallPc:"PC反映",devQuickDeployMobile:"AWSデプロイ",
        devCopyExternalPrompt:"外部AI用プロンプトをコピー",devCopyPreparing:"プロンプト準備中…",devRecFilesLabel:"おすすめファイル",devPickFilesMore:"手動でファイル選択",devResetAutopilot:"自動判定に戻す",
        devAutopilotAutoBadge:"0トークン自動判定",devAutopilotManualBadge:"手動指定",
        devPlanModeOpts:["自動修正ループ","クイック修正","詳細レビュー"],
        devSmartRunAuto:"自動修正を実行",devSmartRunQuick:"クイック修正を生成",devSmartRunReview:"詳細レビュー開始",devSmartRunNoKey:"APIキー設定",devSmartStop:"停止",
        devToggleAdvancedOpen:"詳細・手動設定",devToggleAdvancedClose:"詳細設定を閉じる",
        devAdvancedSummary:"詳細・手動設定 (全ファイル一覧 · 4役割指定 · プリセット · プロジェクト検査)",
        devQuickExamples:["バグ修理","画面・文言","設計・監査"],
        devExcerptTag:"抜粋",devExcerptTip:"大型ファイル (スマート抜粋推奨)",
        devRecEmptyNoWs:"フォルダを選択すると依頼に合う最大3ファイルを自動提案します。",devRecEmptyNoTask:"依頼を入力すると関連ファイルを最大3件自動提案します。",
        devRecManualPrefix:"手動選択 ",devRecFilesUnit:"件",devRecExtraSuffix:"件追加選択",
        devReasonIdle:"依頼を入力すると0トークンでモード・ファイル・AI役割を自動配分します · 原本保護",
        devReasonReview:"設計・監査を検知 · 構造化3発言合同レビュー · ファイル変更なし",
        devReasonAutoBug:"バグ・ロジック範囲を検知 · 0トークン構文検証 · 最大3回 · 原本保護",
        devReasonQuickUi:"UI・文言修正を検知 · 単一パッチ生成 · Diff確認後に適用",
        devReasonQuickSingle:"単一ファイル・簡潔な依頼 · クイックパッチ生成 · 原本保護",
        devReasonAutoMulti:"複数ファイル・複合依頼 · 0トークン構文検証 · 最大2回 · 原本保護",
        devPinMode:"モード固定",devPinFiles:"ファイル固定",devPinRoles:"役割固定",devSmartExcerptHint:"スマート抜粋推奨",
        devNoProviderSummary:"接続AIなし · 外部AI用プロンプトコピー推奨",
        devConfirmDefaultMsg:"この操作を実行しますか？",devConfirmOk:"実行",devConfirmCancel:"キャンセル",devDeployDrawerClose:"閉じる",
        devAppliedDoneShort:"適用完了",devDeployMobDone:"AWSデプロイ完了",devDeployPcDone:"PC反映完了",
        step1:"準備",step2:"レビュー",step3:"適用",step4:"デプロイ",
        modeReview:"詳細レビュー",modeQuick:"クイック修正",modeAuto:"自動ループ",modeHelpTitle:"どのモードを使えばいいですか？",modeHelpTip:"モード使い分けガイド",reasoningHelpTitle:"推論強度の選び方",reasoningHelpTip:"推論強度の違いを見る",compareHelpTitle:"2つ目のAIの役割",compareHelpTip:"2つ目のAIの役割を見る",autoHelpTitle:"4つの役割と自動ループ設定",autoHelpTip:"自動ループオプションの説明を見る",chatPresetsTitle:"用途別おすすめ設定",chatPresetHelpTitle:"チャット用途別プリセット",chatPresetHelpTip:"用途別プリセットの説明を見る",devAutoPresetsTitle:"作業別おすすめAI設定 (1クリック)",devAutoPresetsSub:"未登録AIは接続済みモデルに自動調整",
        chooseFolder:"フォルダを選択",refreshFiles:"更新",directPath:"フォルダパスを直接入力",usePath:"パスを開く",
        fileSearch:"ファイル名を検索…",selMeeting:"主要48KB",selSuggested:"推奨ファイル",selAll:"上限内すべて",selClear:"選択解除",
        presets:["総合改善レビュー","バグ原因・修正","モバイル・UI調整","セキュリティ・費用","自由記述"],
        quickPlan:"すぐ変更案を作成",quickAdvice:"先にGemini助言を得る",
        reviewWay:"レビュー方式",reviewOpts:["構造化合同レビュー · 3発言 (推奨)","自由討論 · 2往復 (4発言)","自由討論 · 4往復 (8発言)","自由討論 · 6往復 (12発言)"],
        reviewTime:"制限時間 · 分",reviewStart:"レビュー開始",reviewStop:"停止",reviewCopy:"最終案をコピー",
        geminiAdvice:"最終案 + ファイルでGemini助言を得る",geminiAdvicePlain:"選択ファイルでGemini助言を得る",
        createPlan:"直接変更案を作成",finalReview:"Gemini 2次レビュー (任意)",applyPlan:"変更を適用",undoPlan:"適用を元に戻す",
        deployHeading:"常時デプロイ · PC / モバイル(AWS)",deploySub:"外部エージェントでの修正後でも、ステップ制限なしでPCアプリとモバイル(AWS)へすぐ反映できます。",deployRegion:"AWS リージョン",deployMobile:"モバイル(AWS)へ更新デプロイ",installPc:"PCアプリへインストール反映",checkUpdate:"アプリアップデート確認",checkingUpdate:"確認中…",pwaUpdateReady:"新しいモバイル版が利用可能です。",applyUpdate:"今すぐ更新",dismissUpdate:"あとで",currentVer:"現在のバージョン: ",latestVersion:"すでに最新バージョンです。",updateFoundToast:"新しいバージョンが見つかりました！上部の「今すぐ更新」を押してください。",updateCheckFail:"アップデートを確認できませんでした。通信状態を確認してください。",langChanged:"表示言語を日本語に変更しました。"
      }
    };
    function setSelectOptionLabels(selectId,labels){
      const sel=$(selectId);if(!sel||!Array.isArray(labels))return;
      Array.from(sel.options).forEach((opt,idx)=>{if(labels[idx]!=null)opt.textContent=labels[idx];});
      const ui=customSelectUis.find((item)=>item.select===sel);
      if(ui&&ui.syncLabels)ui.syncLabels();
    }
    function applyLanguage(lang){
      const code=["ko","en","ja"].includes(lang)?lang:"ko";
      uiLang=code;
      const d=I18N[code]||I18N.ko;
      document.documentElement.lang=code;
      document.title="Nelta";
      try{localStorage.setItem(UI_LANG_KEY,code);}catch(_){}
      const setText=(sel,txt)=>{const el=typeof sel==="string"&&!sel.startsWith("#")&&!sel.startsWith(".")&&!sel.includes(" ")?$(sel):document.querySelector(sel);if(el&&txt!=null)el.textContent=txt;};
      const setBtnText=(id,txt)=>{const el=$(id);if(!el||txt==null)return;const lbl=el.querySelector(".ui-btn-label,.chip-label,.dev-btn-label,.set-btn-label");if(lbl)lbl.textContent=txt;else el.textContent=txt;};
      const setPh=(id,txt)=>{const el=$(id);if(el&&txt!=null)el.placeholder=txt;};
      setBtnText("menuToggle",d.menu);setText("localPill",d.localOnly);setBtnText("openCommandPalette",d.cmdOpenBtn);if($("openCommandPalette")&&d.cmdOpenTitle)$("openCommandPalette").title=d.cmdOpenTitle;setBtnText("openDeveloper",d.devMode);setBtnText("openSettings",d.settingsBtn);
      setBtnText("quickLang",d.langCode);
      if($("languageSelect")&&$("languageSelect").value!==code){$("languageSelect").value=code;const ui=customSelectUis.find((x)=>x.select===$("languageSelect"));if(ui?.syncLabels)ui.syncLabels();}
      setText(".history-head strong",d.historyTitle);setText("newChat",d.newChat);setPh("historySearch",d.historySearch);
      setText(".eyebrow",d.modelWorkspace);setText(".side-title",d.sideTitle);setText("sideModelSummaryLabel",d.sideModelDetailsLabel);if($("closeSideDrawer")&&d.closeMenuAria)$("closeSideDrawer").setAttribute("aria-label",d.closeMenuAria);
      const presetMap={quick:d.presetQuick,balanced:d.presetBalanced,deep:d.presetDeep};
      document.querySelectorAll("#chatPresets .preset-chip").forEach((chip)=>{
        const t=presetMap[chip.dataset.chatPreset];if(!t)return;
        const lbl=chip.querySelector(".chip-label");if(lbl)lbl.textContent=t;else chip.textContent=t;
      });
      const styleMap={auto:d.styleAuto,concise:d.styleConcise,deep:d.styleDeep,code:d.styleCode,write:d.styleWrite};
      document.querySelectorAll("#chatStyleChips .chat-style-chip").forEach((chip)=>{
        const t=styleMap[chip.dataset.chatStyle];if(!t)return;
        const lbl=chip.querySelector(".chip-label");if(lbl)lbl.textContent=t;else chip.textContent=t;
      });
      setText("autoRouteModelLabel",d.autoRouteModel);setText("autoFailoverLabel",d.autoFailover);setText("autoRouteHelp",d.autoRouteHelp);
      setPh("cmdPaletteInput",d.cmdPlaceholder);setText("cmdPaletteEmpty",d.cmdEmpty);
      setText("cmdHintMove",d.cmdHintMove);setText("cmdHintRun",d.cmdHintRun);setText("cmdHintClose",d.cmdHintClose);
      if(window.NeltaPalette?.isOpen?.())window.NeltaPalette.render();
      if(window.NeltaVoice?.syncMicBtn)window.NeltaVoice.syncMicBtn();
      if(window.NeltaVision?.syncBtn)window.NeltaVision.syncBtn();
      document.querySelectorAll(".speak-msg-btn").forEach((b)=>{
        const lbl=b.querySelector(".ui-btn-label");
        if(lbl)lbl.textContent=b.classList.contains("is-speaking")?(d.voiceStopSpeak||"읽기 중지"):(d.voiceSpeak||"읽어주기");
      });
      document.querySelectorAll(".share-msg-btn .ui-btn-label").forEach((lbl)=>{lbl.textContent=d.shareMsg||"공유";});
      const followupMap={summarize:d.followupSummarize,simplify:d.followupSimplify,translate:d.followupTranslate};
      document.querySelectorAll(".followup-chip").forEach((c)=>{
        const t=followupMap[c.dataset.followup];if(!t)return;
        const lbl=c.querySelector(".ui-btn-label");if(lbl)lbl.textContent=t;
      });
      setText('label[for="provider"]',d.provider);setPh("model",d.modelPlaceholder);
      setText('label[for="reasoningEffort"]',d.reasoning);setSelectOptionLabels("reasoningEffort",d.reasoningOpts);
      setText('label[for="compareProvider"]',d.compareProvider);setText('label[for="compareReasoningEffort"]',d.compareReasoning);
      setSelectOptionLabels("compareReasoningEffort",d.reasoningOpts);
      const toggleBtn=$("toggleComparison");if(toggleBtn&&toggleBtn.firstElementChild)toggleBtn.firstElementChild.textContent=$("comparePanel")?.hidden?d.secondAi:d.secondAiOpen;
      setText("openCompareKeys",d.openCompareKeys);
      const keyBtn=$("openKeysSide");if(keyBtn&&keyBtn.firstElementChild)keyBtn.firstElementChild.textContent=d.keyManage;
      setText(".side-note",d.sideNote);
      if(!currentConversationId){setText("chatTitle",d.chatNew);setText("threadSaveState",d.saveWait);}
      setText("#welcome h1",d.welcomeTitle);setText("#welcome p",d.welcomeSub);
      document.querySelectorAll("#welcome .suggestion").forEach((btn,idx)=>{
        const item=d.sugg[idx];if(!item)return;
        btn.dataset.prompt=item[2];btn.replaceChildren();
        const strong=document.createElement("strong");strong.textContent=item[0];
        btn.append(strong,document.createTextNode(item[1]));
      });
      setPh("prompt",d.promptPlaceholder);setText("geminiHandoff",d.geminiBtn);setText("webSearchSettingsTitle",d.webSearchTitle);if(typeof syncWebSearchToggleUi==="function")syncWebSearchToggleUi();setText(".footnote",d.footnote);
      setText("#settingsDialog .dialog-head h2",d.settingsTitle);setText("#settingsDialog .dialog-head p",d.settingsSub);
      const tabPairs=[["general",d.setTabGeneralPc,d.setTabGeneralMob],["sync",d.setTabSyncPc,d.setTabSyncMob],["search",d.setTabSearchPc,d.setTabSearchMob],["credits",d.setTabCreditsPc,d.setTabCreditsMob],["data",d.setTabDataPc,d.setTabDataMob]];
      tabPairs.forEach(([key,pcTxt,mobTxt])=>{
        const tab=$("settingsTab-"+key);if(!tab)return;
        const pcEl=tab.querySelector(".set-tab-pc"),mobEl=tab.querySelector(".set-tab-mob");
        if(pcEl&&pcTxt)pcEl.textContent=pcTxt;
        if(mobEl&&mobTxt)mobEl.textContent=mobTxt;
      });
      setText("#settingsDisplaySection h3",d.secDisplay);
      setText('label[for="languageSelect"]',d.lblLang);setText('label[for="themeSelect"]',d.lblTheme);setSelectOptionLabels("themeSelect",d.themeOpts);
      setText('label[for="backgroundSelect"]',d.lblBg);setSelectOptionLabels("backgroundSelect",d.bgOpts);
      setText('label[for="winterEventSelect"]',d.lblWinterEvent);setSelectOptionLabels("winterEventSelect",d.winterEventOpts);
      setText('label[for="enterMode"]',d.lblEnter);setSelectOptionLabels("enterMode",d.enterOpts);
      setText('label[for="soundPreset"]',d.lblSound);setSelectOptionLabels("soundPreset",d.soundOpts);
      setText("settingsNotifyTitleText",d.secNotify);setText("lblSoundVolume",d.lblSoundVolume);setSelectOptionLabels("soundVolume",d.volumeOpts);
      setBtnText("previewSound",d.previewSound);
      setText("lblNotifyOs",d.lblNotifyOs);setText("lblNotifyPrivacy",d.lblNotifyPrivacy);setText("lblNotifyQuietNight",d.lblNotifyQuietNight);setText("lblNotifyVibrate",d.lblNotifyVibrate);
      if(window.NeltaNotify?.syncUi)window.NeltaNotify.syncUi();
      setText('label[for="lockPortrait"]',d.lblPortrait);setText("lockPortrait",d.lockPortrait);
      setText("settingsGeneralHint",d.setGeneralHint);
      setText("#cloudSettingsSection h3",d.secCloud);setText('label[for="cloudEndpoint"]',d.lblCloudUrl);setText('label[for="cloudToken"]',d.lblCloudToken);
      setText("connectCloud",d.connectCloud);setText("syncCloudNow",d.syncNow);setText("disconnectDesktopCloud",d.disconnect);
      setText("pwaSyncNow",d.syncNow);setText("changeCloudToken",d.changeToken);setText("disconnectCloudDevice",d.disconnectDevice);
      setText("#myboxSettingsSection h3",d.secMybox);setText('label[for="myboxToken"]',d.lblMyboxToken);
      setText("connectMybox",d.connectMybox);setText("syncMyboxNow",d.syncMybox);setText("disconnectMybox",d.disconnect);
      setBtnText("refreshSearchUsage",d.setRefreshSearchUsage);setText("searchBraveCapLabel",d.setBraveCapLabel);setText("webSearchGuideSummary",d.setSearchGuideSummary);
      setText("rememberKeysLabel",CLOUD_MODE?d.rememberDevice:d.rememberPc);setBtnText("manageKeys",d.manageKeys);
      setText(".billing-title-row h3",d.secBilling);setText("settingsBillingSub",d.setBillingSub);setBtnText("refreshAllBilling",d.refreshAll);
      document.querySelectorAll("#settingsBillingSection .billing-card").forEach((card)=>{
        const tog=card.querySelector(".settings-more-toggle");
        if(tog)tog.textContent=card.classList.contains("local-only")?(d.setBillingMoreInfo||"안내 · 링크"):(d.setBillingMoreKey||"조회 키 · 링크");
      });
      setText("#settingsDataSection h3",d.secData);setBtnText("exportChats",d.exportChats);setBtnText("importChats",d.importChats);setText("deleteAllChats",d.deleteAll);
      setText("settingsExportNote",d.setExportNote);setText("settingsDangerTitle",d.setDangerTitle);setText("settingsDangerDesc",d.setDangerDesc);
      setText("settingsConfirmCancel",d.setConfirmCancel);
      if(typeof renderSearchKeyStatus==="function")renderSearchKeyStatus();
      if(typeof updateSettingsHeaderMeta==="function")updateSettingsHeaderMeta();
      setText("#keysDialog .dialog-head h2",d.keysTitle);setText("#keysDialog .dialog-head p",d.keysSub);
      setText("saveKey",d.saveKey);setText("keyHelp",d.keyHelp);
      setText("#cloudAccessDialog .dialog-head h2",d.cloudTitle);setText("#cloudAccessDialog .dialog-head p",d.cloudSub);
      setText('label[for="rememberCloudToken"]',d.rememberCloud);setText("unlockCloud",d.unlockCloud);
      setText("#devLockDialog .dialog-head h2",d.devLockTitle);setText("#devLockDialog .dialog-head p",d.devLockSub);setText("devUnlockButton",d.devUnlock);setText("devLockDisabledDesc",d.devLockDisabledDesc);setText("devLockCopyCmd",d.devLockCopyCmd);
      setText("#developerDialog .dialog-head h2",d.devTitle);setText("#developerDialog .dialog-head p",d.devSub);
      setText("devTaskMainLabel",d.devTaskMainLabel);
      if($("devQuickChooseWorkspace")&&d.devQuickChoose)$("devQuickChooseWorkspace").title=d.devQuickChoose;
      if(!devSnapshot?.workspace&&$("devQuickWorkspaceName")&&d.devQuickChooseEmpty)$("devQuickWorkspaceName").textContent=d.devQuickChooseEmpty;
      setBtnText("devCopyExternalPrompt",d.devCopyExternalPrompt);
      setText("devRecFilesLabel",d.devRecFilesLabel);setBtnText("devPickFilesMore",d.devPickFilesMore);setBtnText("devResetAutopilot",d.devResetAutopilot);
      setBtnText("devSmartStop",d.devSmartStop);setText("devAdvancedSummary",d.devAdvancedSummary);
      setText("devDeployDrawerClose",d.devDeployDrawerClose);setText("devConfirmCancel",d.devConfirmCancel);
      setSelectOptionLabels("devPlanModeSelect",d.devPlanModeOpts);
      document.querySelectorAll("#devQuickChips .dev-quick-chip").forEach((chip,idx)=>{
        if(!d.devQuickExamples?.[idx])return;
        const lbl=chip.querySelector(".dev-chip-label");
        if(lbl)lbl.textContent=d.devQuickExamples[idx];else chip.textContent=d.devQuickExamples[idx];
      });
      const advPanel=$("devAdvancedPanel");
      setBtnText("devToggleAdvanced",advPanel?.open?d.devToggleAdvancedClose:d.devToggleAdvancedOpen);
      if(typeof renderDevAutopilotBar==="function")renderDevAutopilotBar();
      const navSteps=[["devNavStep1",d.step1],["devNavStep2",d.step2],["devNavStep3",d.step3],["devNavStep4",d.step4]];
      navSteps.forEach(([id,lbl])=>{const el=$(id)?.querySelector(".step-left");if(el&&el.lastChild?.nodeType===3)el.lastChild.nodeValue=lbl;});
      setText("devModeReview",d.modeReview);setText("devModeQuick",d.modeQuick);setText("devModeAuto",d.modeAuto);setText("devModeHelpTitle",d.modeHelpTitle);if($("devModeHelpBtn")&&d.modeHelpTip)$("devModeHelpBtn").title=d.modeHelpTip;setBtnText("reasoningHelpTitle",d.reasoningHelpTitle);if($("reasoningHelpBtn")&&d.reasoningHelpTip)$("reasoningHelpBtn").title=d.reasoningHelpTip;setBtnText("compareHelpTitle",d.compareHelpTitle);if($("compareHelpBtn")&&d.compareHelpTip)$("compareHelpBtn").title=d.compareHelpTip;setText("devAutoHelpTitle",d.autoHelpTitle);if($("devAutoHelpBtn")&&d.autoHelpTip)$("devAutoHelpBtn").title=d.autoHelpTip;setBtnText("chatPresetsTitle",d.chatPresetsTitle);setBtnText("chatPresetHelpTitle",d.chatPresetHelpTitle);if($("chatPresetHelpBtn")&&d.chatPresetHelpTip)$("chatPresetHelpBtn").title=d.chatPresetHelpTip;setText("devAutoPresetsTitle",d.devAutoPresetsTitle);setText("devAutoPresetsSub",d.devAutoPresetsSub);
      setText("devChooseWorkspace",d.chooseFolder);setText("devRefreshFiles",d.refreshFiles);
      setText("#devPathDetails summary",d.directPath);setText("devUseWorkspace",d.usePath);
      setPh("devFileSearch",d.fileSearch);setText("devSelectMeeting",d.selMeeting);setText("devSelectSuggested",d.selSuggested);setText("devSelectAll",d.selAll);setText("devClearFiles",d.selClear);
      document.querySelectorAll("#devTaskPresets .dev-preset").forEach((chip,idx)=>{if(d.presets[idx])chip.textContent=d.presets[idx];});
      setText("devQuickCreatePlan",d.quickPlan);setText("devQuickGeminiAdvice",d.quickAdvice);
      setSelectOptionLabels("devMeetingRounds",d.reviewOpts);
      setText("devMeetingStart",d.reviewStart);setText("devMeetingStop",d.reviewStop);setText("devMeetingSummarize",d.reviewCopy);
      setText("devGeminiAdvice",devMeeting?.finalText?d.geminiAdvice:d.geminiAdvicePlain);
      setBtnText("devCreatePlan",d.createPlan);setBtnText("devGeminiFinalReview",d.finalReview);setBtnText("devApplyPlan",d.applyPlan);setBtnText("devUndo",d.undoPlan);
      setText("devDeployHeading",d.deployHeading);setText("devDeploySub",d.deploySub);setText("devDeployRegionLabel",d.deployRegion);
      syncDevActionButtonLabels();
      setBtnText("checkPwaUpdate",d.checkUpdate);setBtnText("pwaUpdateText",d.pwaUpdateReady);setText("applyPwaUpdate",d.applyUpdate);setText("dismissPwaUpdate",d.dismissUpdate);
      updateComposerHint();refreshStatus();updateChatConfigSubtitle();
    }
