# Video Control & Synchronization Guide

이 문서는 Widdy 확장 프로그램의 비디오 동기화 기능에 대한 기술 명세 및 사용법을 다룹니다.

## 1. 아키텍처 개요

비디오 동기화는 WebSocket(SockJS + STOMP)을 통해 이루어지며, **Host**가 명령을 발행(Publish)하고 **User**들이 이를 구독(Subscribe)하여 상태를 맞추는 방식입니다.

- **프로토콜**: SockJS + STOMP
- **서비스**: `VideoService.ts` (`WebSocketClient` 내 통합)
- **훅**: `useVideoSync.ts`

## 2. 통신 명세

### 채널 (Channel)
| 구분 | 경로 | 설명 |
|---|---|---|
| **발행 (Pub)** | `/pub/party/{partyId}/extension/state` | Host가 자신의 재생 상태를 보냄 |
| **구독 (Sub)** | `/sub/party/{partyId}/extension` | 모든 참여자가 호스트의 상태 변화를 수신함 |

### 메시지 구조 (Payload)
모든 명령은 공통된 JSON 구조를 가집니다.

```typescript
interface VideoStatePayload {
    /* 수행할 명령 */
    commandType: 'PLAY' | 'PAUSE' | 'SEEK' | 'CHANGE_CONTENT';
    
    /* 영상의 현재 재생 위치 (초 단위, 예: 120.5) */
    currentPosition: number;
    
    /* 현재 재생 여부 (PLAY일 때 true, 그 외 false) */
    isPlaying: boolean;
    
    /* 현재 시청 중인 콘텐츠 URL */
    partyUrl: string;
    
    /* 메시지 생성 시각 (Unix Timestamp) */
    timestamp: number;
}
```

## 3. 사용법 (React Hook)

`useVideoSync` 훅을 사용하여 간편하게 연동할 수 있습니다.

```tsx
import { useVideoSync } from '@/hooks/websocket/useVideoSync';

function MyComponent() {
    const { 
        videoState,        // 수신된 최신 비디오 상태
        sendPlay,          // (Host만 사용) 재생 명령 전송
        sendPause,         // (Host만 사용) 일시정지 명령 전송
        sendSeek,          // (Host만 사용) 탐색 명령 전송
        sendChangeContent, // (Host만 사용) 콘텐츠 변경 알림
        isConnected        // 연결 상태
    } = useVideoSync();

    // 1. 상태 수신 처리 (User)
    useEffect(() => {
        if (!videoState) return;

        console.log('명령 수신:', videoState.commandType);

        switch (videoState.commandType) {
            case 'PLAY':
                // 플레이어 재생 로직 호출
                // player.seek(videoState.currentPosition);
                // player.play();
                break;
            case 'PAUSE':
                // 플레이어 일시정지 로직 호출
                // player.pause();
                break;
            // ... SEEK, CHANGE_CONTENT 처리
        }
    }, [videoState]);

    // 2. 명령 전송 (Host)
    const handlePlayClick = () => {
        const currentTime = player.getCurrentTime(); // 현재 초
        sendPlay(currentTime, 'https://netflix.com/watch/...');
    };

    return (
        <div>
           {/* UI 컴포넌트 */}
        </div>
    );
}
```

## 4. 파일 구조

- **`types/websocket/video.ts`**: 타입 정의 (`VideoStatePayload`, `VideoCommandType`)
- **`lib/websocket/VideoService.ts`**: STOMP 통신 로직. 실제 `publish`와 `subscribe`가 구현되어 있음.
- **`hooks/websocket/useVideoSync.ts`**: React 컴포넌트에서 사용하기 위한 Hook.

## 5. 주의사항

1. **상태 동기화**: `sendPlay` 호출 시 로컬 플레이어를 즉시 재생하기보다, 서버에서 돌려주는 메시지를 받아서(혹은 Optimistic UI 적용 후) 처리하는 흐름을 권장할 수도 있으나, 현재 구조는 **Host가 명령을 보냄과 동시에 로컬 제어도 수행**하는 것이 일반적입니다. (다른 User들은 메시지를 받고 제어)
2. **시간 단위**: `currentPosition`은 **초(Seconds)** 단위입니다. 넷플릭스 등 일부 플레이어는 밀리초(ms)를 사용할 수 있으므로 변환에 유의하세요.
3. **권한**: `send*` 함수들은 서버에서 Host 권한 검증을 거칩니다. User가 호출해도 서버에서 무시되거나 에러가 반환될 수 있습니다.
