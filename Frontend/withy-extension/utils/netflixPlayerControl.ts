/**
 * Netflix Player Control Utilities
 * 
 * 넷플릭스 플레이어를 제어하기 위한 함수들입니다.
 * 
 * [Architecture]
 * - Reading State (Host): DOM(HTMLVideoElement)에 직접 접근하여 동기적으로 읽습니다.
 * - Writing State (Guest): window.postMessage를 통해 Main World의 `netflix-player.content.ts`로 명령을 보냅니다.
 *   (이유: 넷플릭스 Custom UI와 상태 동기화를 위해 내부 API를 사용해야 함)
 */

/**
 * 넷플릭스 비디오 요소를 찾습니다.
 * (DOM 읽기 전용)
 */
function getNetflixVideoElement(): HTMLVideoElement | null {
    const videos = document.querySelectorAll('video');
    if (videos.length === 0) return null;
    return videos[0];
}

/**
 * 비디오 요소가 존재하는지 확인합니다.
 */
function checkVideo(): boolean {
    const video = getNetflixVideoElement();
    if (video) {
        // console.log('[Netflix] 비디오 요소를 찾았습니다:', video);
        return true;
    } else {
        // console.log('[Netflix] 비디오 요소를 찾을 수 없습니다.');
        return false;
    }
}

/**
 * 비디오를 재생합니다. (Messaging -> Main World)
 */
function playVideo(): void {
    // console.log('[Netflix] 비디오 재생 명령 전송');
    window.postMessage({
        type: 'WIDDY_NETFLIX_CONTROL',
        payload: { action: 'PLAY' }
    }, '*');
}

/**
 * 비디오를 일시정지합니다. (Messaging -> Main World)
 */
function pauseVideo(): void {
    // console.log('[Netflix] 비디오 일시정지 명령 전송');
    window.postMessage({
        type: 'WIDDY_NETFLIX_CONTROL',
        payload: { action: 'PAUSE' }
    }, '*');
}

/**
 * 특정 시간으로 이동합니다. (Messaging -> Main World)
 * @param seconds 이동할 시간 (초 단위)
 */
function seekTo(seconds: number): void {
    // console.log(`[Netflix] ${seconds}초로 이동 명령 전송`);
    // Netflix API는 밀리초 단위를 사용하므로 변환 필요
    window.postMessage({
        type: 'WIDDY_NETFLIX_CONTROL',
        payload: {
            action: 'SEEK',
            value: seconds * 1000
        }
    }, '*');
}

/**
 * 현재 재생 시간을 반환합니다. (DOM Access)
 * Host 로직에서 Loop로 상태를 체크할 때 동기적 반환이 필요하므로 DOM을 사용합니다.
 * @returns 현재 시간 (초 단위)
 */
function getCurrentTime(): number {
    const video = getNetflixVideoElement();
    if (video) {
        return video.currentTime;
    } else {
        // 비디오가 없을 때 에러 로그는 너무 자주 찍히지 않도록 주의
        return 0;
    }
}

export const NetflixControl = {
    checkVideo,
    playVideo,
    pauseVideo,
    seekTo,
    getCurrentTime,
    isAdPlaying
};

/**
 * 광고 재생 중인지 확인합니다. (넷플릭스는 현재 미지원)
 */
function isAdPlaying(): boolean {
    return false;
}
