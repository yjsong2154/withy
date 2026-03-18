네, 접속 시 이미 파티가 활성화(Active) 상태라면 자동으로 이동하는 로직이 존재합니다.

구체적인 흐름은 다음과 같습니다:

서버로부터 상태 수신 (ExtensionService.ts):
웹소켓 연결 후, 유저가 파티 채널을 구독합니다.
서버가 현재 파티 상태를 메시지로 보낼 때, 메시지의 status가 'ACTIVE' 이고 type 필드가 없다면 이를 "파티 활성화" 이벤트로 감지합니다. (Line 39)
이벤트 변환 (BackgroundWebSocketManager.ts):
위에서 감지된 onPartyActive 이벤트를 백그라운드 스크립트가 수신합니다.
이때 유저가 HOST가 아니고(게스트), initialState.partyUrl이 존재한다면,
이 정보를 CHANGE_CONTENT 비디오 명령으로 변환하여 모든 탭에 브로드캐스트합니다. (Line 423~440)
자동 이동 실행 (NetflixOverlay.tsx -> useVideoBridge.ts):
앞서 설명드린 대로, 대기실(waitingroom.content.tsx)은 이 CHANGE_CONTENT 명령을 받으면 즉시 새 탭을 엽니다.
요약: 게스트가 대기실에 들어왔을 때 이미 파티가 진행 중이라면, 서버가 보내주는 초기 상태 값(ACTIVE)을 로직이 감지하여 자동으로 새 탭을 띄워주도록 구현되어 있습니다.

만약 이 기능이 동작하지 않는다면, 서버에서 보내주는 초기 메시지의 포맷(status: 'ACTIVE' 및 initialState 포함 여부)을 확인해볼 필요가 있습니다.