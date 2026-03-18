# 유튜브 비디오 컨트롤러 감지 및 연동 가이드

이 문서는 유튜브 영상의 재생 상태(시작, 멈춤, 탐색), 광고 재생 여부, URL 변경을 감지하고 익스텐션과 연동하기 위한 기술적인 방법을 정리합니다. 추후 구현 시 이 가이드를 참고하여 진행합니다.

## 1. 개요
유튜브 편의성 기능을 제공하기 위해 영상의 상태 변화를 실시간으로 감지해야 합니다. `Content Script`(`youtube.content.tsx`)에서 DOM 이벤트와 유튜브 플레이어 상태를 모니터링하여 백그라운드나 사이드바 UI로 메시지를 전송하는 방식을 사용합니다.

## 2. 감지 대상 및 구현 방법

### 2.1. 영상 컨트롤 (Play, Pause, Seek)
유튜브는 HTML5 `<video>` 태그를 사용하므로 표준 미디어 이벤트를 활용할 수 있습니다.

- **감지 방법**: `document.querySelector('video')`로 비디오 요소를 찾고 이벤트 리스너를 등록합니다.
- **주요 이벤트**:
    - `play`: 영상 재생 시작 시
    - `pause`: 영상 일시정지 시
    - `seeked`: 탐색(Seeking) 완료 시
- **코드 예시**:
    ```typescript
    const video = document.querySelector('video');
    if (video) {
        // 재생 이벤트
        video.addEventListener('play', () => {
            sendMessage({ type: 'VIDEO_EVENT', action: 'PLAY', currentTime: video.currentTime });
        });
        
        // 일시정지 이벤트
        video.addEventListener('pause', () => {
            // seeking 중에는 pause가 발생할 수 있으므로 구분이 필요할 수 있음
            sendMessage({ type: 'VIDEO_EVENT', action: 'PAUSE', currentTime: video.currentTime });
        });

        // 탐색 이벤트
        video.addEventListener('seeked', () => {
            sendMessage({ type: 'VIDEO_EVENT', action: 'SEEK', currentTime: video.currentTime });
        });
    }
    ```

### 2.2. 광고 재생 감지 (Ad Detection)
영상 재생 이벤트가 발생할 때, 해당 영상이 실제 콘텐츠인지 광고인지 구분해야 합니다.

- **감지 방법**: 유튜브 플레이어 컨테이너(`#movie_player`)의 클래스를 확인합니다.
- **주요 클래스**: `ad-showing` (광고 재생 중일 때 플레이어 컨테이너에 추가됨)
- **판단 로직**:
    ```typescript
    function isAdPlaying(): boolean {
        const player = document.querySelector('#movie_player');
        return player ? player.classList.contains('ad-showing') : false;
    }
    
    // 이벤트 핸들러 내에서 사용
    video.addEventListener('play', () => {
        if (isAdPlaying()) {
            console.log('광고 재생 중 - 이벤트 무시 또는 광고 상태 전송');
            return;
        }
        // ... 실제 영상 재생 로직 처리
    });
    ```

### 2.3. URL 변경 감지 (Navigation)
유튜브는 SPA(Single Page Application) 방식으로 동작하므로 페이지 새로고침 없이 URL이 변경됩니다.

- **감지 방법**: 
    1. `yt-navigate-finish` 커스텀 이벤트 리스너 (유튜브 내부 이벤트)
    2. 또는 주기적인 `location.href` 폴링
- **코드 예시 (폴링 방식)**:
    ```typescript
    let currentUrl = location.href;
    setInterval(() => {
        if (currentUrl !== location.href) {
            currentUrl = location.href;
            sendMessage({ type: 'VIDEO_EVENT', action: 'URL_CHANGE', url: currentUrl });
            
            // *중요*: URL 변경 시 비디오 요소가 교체될 수 있으므로 이벤트 리스너를 재등록해야 할 수 있습니다.
            reattachVideoListeners();
        }
    }, 500);
    ```

## 3. 메시지 구조 제안 (Protocol)

익스텐션 내부 통신을 위한 메시지 구조입니다.

```typescript
type VideoEventAction = 'PLAY' | 'PAUSE' | 'SEEK' | 'URL_CHANGE';

interface VideoEventMessage {
    type: 'VIDEO_EVENT';
    action: VideoEventAction;
    currentTime?: number; // 초 단위
    duration?: number;    // 전체 길이 (필요 시)
    isAd?: boolean;       // 광고 여부
    videoId?: string;     // 유튜브 Video ID (URL 파싱)
}
```

## 4. 구현 시 주의사항
1. **리스너 수명 관리**: 페이지 이동(Soft Navigation) 시 기존 `ui`나 리스너가 누적되지 않도록 `cleanup` 로직을 철저히 구현해야 합니다.
2. **동기화**: `play` 이벤트가 발생했다고 해서 즉시 동기화를 시도하면 버퍼링 등의 문제로 오차가 생길 수 있습니다. `timeupdate` 등을 활용해 주기적으로 시간을 맞추는 로직도 고려해야 합니다.
3. **DOM 로딩 시점**: 스크립트 실행 시점에 `<video>` 태그가 아직 생성되지 않았을 수 있습니다. `MutationObserver`를 사용하거나 `setInterval`로 요소를 찾을 때까지 대기하는 방어 로직이 필요합니다.

## 5. 구현 현황 (2026-02-03)

### 5.1. YouTube (`youtube.content.tsx`)
- **비디오 이벤트 리스너**: `play`, `pause`, `seeked` 이벤트 리스너가 구현되었습니다.
- **광고 감지**: `isAdPlaying` 함수를 통해 `#movie_player`의 `ad-showing` 클래스를 확인하여 광고 재생 시 이벤트를 필터링하거나 로깅합니다.
- **전송 로직**: `VIDEO_EVENT` 타입의 메시지를 `chrome.runtime.sendMessage`를 통해 전송합니다.
- **URL 변경 감지**: `/watch` 페이지 진입 감지 시 UI 안정성을 위해 페이지를 새로고침하는 임시 로직이 포함되어 있습니다. 추후 Soft Navigation 지원으로 개선 예정입니다.

### 5.2. Netflix (`netflix.content.tsx`)
- **구조 준비**: 추후 구현을 위해 `youtube.content.tsx`와 유사한 구조의 주석 및 플레이스홀더 코드가 추가되었습니다.
- **참고**: 넷플릭스는 Main World API 접근 또는 비디오 태그 감지가 필요하며, 현재는 주석으로 가이드되어 있습니다.
