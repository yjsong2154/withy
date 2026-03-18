import { useEffect, useRef } from 'react';
import { useVideoSync } from './websocket/useVideoSync';
import { useMyRole } from './useMyRole';
import { YouTubeControl } from '@/utils/youtubePlayerControl';
import { NetflixControl } from '@/utils/netflixPlayerControl';

type Platform = 'youtube' | 'netflix';
type RedirectMode = 'NAVIGATE' | 'NEW_TAB';

export const useVideoBridge = (partyId: number, platform: Platform = 'youtube', redirectMode: RedirectMode = 'NAVIGATE') => {
    const { isHost } = useMyRole(partyId);
    const { videoState, sendPlay, sendPause, sendSeek } = useVideoSync();

    // 플랫폼에 맞는 컨트롤러 선택
    const controls = platform === 'youtube' ? YouTubeControl : NetflixControl;

    // 비디오 요소 참조 및 중복 이벤트 방지
    const videoRef = useRef<HTMLVideoElement | null>(null);
    const isProgrammaticChange = useRef(false);
    const myTabId = useRef<number | null>(null);

    // 내 탭 ID 가져오기
    useEffect(() => {
        chrome.runtime.sendMessage({ type: 'GET_CURRENT_TAB_ID' }, (response) => {
            if (response && response.payload && response.payload.tabId) {
                myTabId.current = response.payload.tabId;
                // console.log('[VideoBridge] My Tab ID:', myTabId.current);
            }
        });
    }, []);

    // [HOST] Video Event Listeners -> WebSocket Send
    useEffect(() => {
        if (!isHost) return;

        // console.log(`[VideoBridge] Host Logic Active (${platform})`);

        const handlePlay = () => {
            if (isProgrammaticChange.current) return;
            // 광고 재생 중이면 무시
            if (controls.isAdPlaying && controls.isAdPlaying()) return;

            const currentTime = controls.getCurrentTime();
            const partyUrl = window.location.href;
            // console.log(`[VideoBridge] HOST Detect PLAY -> Send`, currentTime);
            sendPlay(currentTime, partyUrl);
        };

        const handlePause = () => {
            if (isProgrammaticChange.current) return;
            // 광고 재생 중이면 무시
            if (controls.isAdPlaying && controls.isAdPlaying()) return;

            const currentTime = controls.getCurrentTime();
            const partyUrl = window.location.href;
            // console.log(`[VideoBridge] HOST Detect PAUSE -> Send`, currentTime);
            sendPause(currentTime, partyUrl);
        };

        const handleSeeked = () => {
            if (isProgrammaticChange.current) return;
            // 광고 재생 중이면 무시
            if (controls.isAdPlaying && controls.isAdPlaying()) return;

            const currentTime = controls.getCurrentTime();
            const partyUrl = window.location.href;

            // 비디오가 재생 중인지 확인
            const video = document.querySelector('video');
            const isPlaying = video ? !video.paused : false;

            // console.log(`[VideoBridge] HOST Detect SEEK -> Send`, currentTime, isPlaying);
            sendSeek(currentTime, isPlaying, partyUrl);
        };

        const attachListeners = () => {
            const video = document.querySelector('video');
            if (video && video !== videoRef.current) {
                // 이전 리스너 제거
                if (videoRef.current) {
                    videoRef.current.removeEventListener('play', handlePlay);
                    videoRef.current.removeEventListener('pause', handlePause);
                    videoRef.current.removeEventListener('seeked', handleSeeked);
                }

                videoRef.current = video;
                video.addEventListener('play', handlePlay);
                video.addEventListener('pause', handlePause);
                video.addEventListener('seeked', handleSeeked);
                // console.log(`[VideoBridge] Video Listeners Attached (${platform})`);
            }
        };

        const intervalId = setInterval(attachListeners, 1000);
        attachListeners();

        // [Heartbeat] 5초마다 현재 위치 동기화 (네트워크 지연 등으로 인한 오차 보정)
        const heartbeatId = setInterval(() => {
            if (videoRef.current) {
                // 광고 재생 중이면 무시
                if (controls.isAdPlaying && controls.isAdPlaying()) return;

                const currentTime = controls.getCurrentTime();
                const partyUrl = window.location.href;
                const isPlaying = !videoRef.current.paused;
                // console.log(`[VideoBridge] HOST Heartbeat (5s) -> Send SEEK`, currentTime, isPlaying);
                sendSeek(currentTime, isPlaying, partyUrl);
            }
        }, 5000);

        return () => {
            clearInterval(intervalId);
            clearInterval(heartbeatId);
            if (videoRef.current) {
                videoRef.current.removeEventListener('play', handlePlay);
                videoRef.current.removeEventListener('pause', handlePause);
                videoRef.current.removeEventListener('seeked', handleSeeked);
            }
        };
    }, [isHost, sendPlay, sendPause, sendSeek, platform]); // controls is derived from platform

    // [GUEST] WebSocket Recv -> Local Player Control
    useEffect(() => {
        if (isHost) return;
        if (!videoState) return;

        // 광고 재생 중이면 동기화 명령 무시 (CHANGE_CONTENT 제외, URL 변경 제외)
        const isUrlMismatch = videoState.partyUrl && window.location.href !== videoState.partyUrl;

        if (controls.isAdPlaying && controls.isAdPlaying()) {
            // 광고 중이어도 URL이 다르거나 CHANGE_CONTENT면 허용
            if (videoState.commandType !== 'CHANGE_CONTENT' && !isUrlMismatch) {
                // console.log(`[VideoBridge] GUEST Ad Playing -> Ignore ${videoState.commandType}`);
                return;
            }
        }

        // NOTE: 이전에는 여기서 checkVideo()를 호출하여 비디오가 없으면 리턴했습니다.
        // 하지만 'CHANGE_CONTENT'는 비디오 요소 없이도(예: 대기실) 동작해야 하므로,
        // 각 case 내부에서 checkVideo()를 호출하도록 변경했습니다.
        // if (!controls.checkVideo()) return;

        // console.log(`[VideoBridge] GUEST Sync: ${videoState.commandType}`, videoState);

        switch (videoState.commandType) {
            case 'PLAY':
                if (controls.checkVideo()) {
                    controls.playVideo();
                    if (Math.abs(controls.getCurrentTime() - videoState.currentPosition) > 1) {
                        controls.seekTo(videoState.currentPosition);
                    }
                }
                break;
            case 'PAUSE':
                if (controls.checkVideo()) {
                    controls.pauseVideo();
                    controls.seekTo(videoState.currentPosition);
                }
                break;
            case 'SEEK':
                // 1. URL이 다르면 강제 이동 (단, 현재 탭이 활성 파티 탭인 경우에만)
                if (isUrlMismatch) {
                    // console.log(`[VideoBridge] URL Mismatch Detected.`);
                    // console.log(`   - Current: ${window.location.href}`);
                    // console.log(`   - Target : ${videoState.partyUrl}`);

                    chrome.storage.local.get(['activePartyTabId'], (result) => {
                        const activeTabId = result.activePartyTabId;
                        // console.log(`[VideoBridge] Checking Tab ID for Redirect...`);
                        // console.log(`   - Active Party Tab ID: ${activeTabId}`);
                        // console.log(`   - Current Tab ID     : ${myTabId.current}`);

                        if (activeTabId && myTabId.current && activeTabId === myTabId.current) {
                            // console.log(`[VideoBridge] ✅ Tab ID Match! Redirecting to ${videoState.partyUrl}`);
                            window.location.href = videoState.partyUrl;
                        } else {
                            // console.log('[VideoBridge] ❌ Tab ID Mismatch or Missing. Redirect Ignored.');
                        }
                    });
                    return;
                }

                if (controls.checkVideo()) {
                    // 2. 재생 상태 동기화 (Play/Pause)
                    if (videoState.isPlaying) {
                        controls.playVideo();
                    } else {
                        controls.pauseVideo();
                    }

                    // 3. 탐색 (Smart Seek)
                    // 현재 위치와 목표 위치의 차이가 1초 이상일 때만 이동
                    const currentDiff = Math.abs(controls.getCurrentTime() - videoState.currentPosition);
                    if (currentDiff > 1) {
                        // console.log(`[VideoBridge] GUEST Seeking (Diff: ${currentDiff.toFixed(2)}s) -> ${videoState.currentPosition}`);
                        controls.seekTo(videoState.currentPosition);
                    } else {
                        // console.log(`[VideoBridge] GUEST Ignoring Seek (Diff: ${currentDiff.toFixed(2)}s <= 1s)`);
                    }
                }
                break;
            case 'CHANGE_CONTENT':
                // console.log(`[VideoBridge] GUEST Detect CHANGE_CONTENT -> Redirect (${redirectMode})`, videoState.partyUrl);

                if (!videoState.partyUrl) return;

                if (redirectMode === 'NEW_TAB') {
                    // 새 탭으로 열기 (waitingroom 등)
                    console.log('[VideoBridge] 🚀 Sending OPEN_TAB via CHANGE_CONTENT', videoState.partyUrl);
                    chrome.runtime.sendMessage({
                        type: 'OPEN_TAB',
                        payload: { url: videoState.partyUrl }
                    });
                } else {
                    // 현재 탭 이동 (기본)
                    if (window.location.href !== videoState.partyUrl) {
                        window.location.href = videoState.partyUrl;
                    }
                }
                break;
        }

    }, [videoState, isHost, platform, redirectMode]);

    return { isHost };
};
