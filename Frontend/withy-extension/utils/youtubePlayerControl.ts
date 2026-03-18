/**
 * YouTube Player Control Utilities
 * 
 * 유튜브 플레이어를 제어하기 위한 함수들입니다.
 * HTML5 비디오 요소를 직접 조작하는 방식을 사용합니다.
 */

/**
 * 유튜브 비디오 요소를 찾습니다.
 */
function getYouTubeVideoElement(): HTMLVideoElement | null {
    return document.querySelector('video.html5-main-video');
}

/**
 * 비디오 요소가 존재하는지 확인합니다.
 */
function checkVideo(): boolean {
    const video = getYouTubeVideoElement();
    if (video) {
        // console.log('[YouTube] 비디오 요소를 찾았습니다:', video);
        return true;
    } else {
        // console.log('[YouTube] 비디오 요소를 찾을 수 없습니다.');
        return false;
    }
}

/**
 * 비디오를 재생합니다.
 */
function playVideo(): void {
    const video = getYouTubeVideoElement();
    if (video) {
        video.play();
        // console.log('[YouTube] 비디오 재생');
    } else {
        // console.error('[YouTube] 비디오 요소를 찾을 수 없습니다.');
    }
}

/**
 * 비디오를 일시정지합니다.
 */
function pauseVideo(): void {
    const video = getYouTubeVideoElement();
    if (video) {
        video.pause();
        // console.log('[YouTube] 비디오 일시정지');
    } else {
        // console.error('[YouTube] 비디오 요소를 찾을 수 없습니다.');
    }
}

/**
 * 특정 시간으로 이동합니다.
 * @param seconds 이동할 시간 (초 단위)
 */
function seekTo(seconds: number): void {
    const video = getYouTubeVideoElement();
    if (video) {
        video.currentTime = seconds;
        // console.log(`[YouTube] ${seconds}초로 이동`);
    } else {
        // console.error('[YouTube] 비디오 요소를 찾을 수 없습니다.');
    }
}

/**
 * 현재 재생 시간을 반환합니다.
 * @returns 현재 시간 (초 단위)
 */
function getCurrentTime(): number {
    const video = getYouTubeVideoElement();
    if (video) {
        const currentTime = video.currentTime;
        // console.log(`[YouTube] 현재 시간: ${currentTime}초`);
        return currentTime;
    } else {
        // console.error('[YouTube] 비디오 요소를 찾을 수 없습니다.');
        return 0;
    }
}

export const YouTubeControl = {
    checkVideo,
    playVideo,
    pauseVideo,
    seekTo,
    getCurrentTime,
    isAdPlaying
};

/**
 * 광고 재생 중인지 확인합니다.
 */
function isAdPlaying(): boolean {
    const player = document.querySelector('.html5-video-player');
    if (!player) return false;

    // 유튜브 광고 클래스 확인
    return player.classList.contains('ad-showing') || player.classList.contains('ad-interrupting');
}
