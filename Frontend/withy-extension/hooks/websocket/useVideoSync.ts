/**
 * useVideoSync Hook
 * 
 * 비디오 재생 상태 동기화를 위한 React Hook
 * 백그라운드 WebSocket을 통해 비디오 명령을 송수신합니다.
 */

import { useState, useEffect, useCallback } from 'react';
import { wsBridge } from '@/lib/messaging/WebSocketBridge';
import type { VideoStatePayload } from '@/types/websocket/video';

export interface UseVideoSyncReturn {
    /** 마지막으로 수신된 비디오 상태 */
    videoState: VideoStatePayload | null;
    /** 재생 명령 전송 (Host) */
    sendPlay: (currentPosition: number, partyUrl: string) => Promise<void>;
    /** 일시정지 명령 전송 (Host) */
    sendPause: (currentPosition: number, partyUrl: string) => Promise<void>;
    /** 탐색 명령 전송 (Host) */
    sendSeek: (targetPosition: number, isPlaying: boolean, partyUrl: string) => Promise<void>;
    /** 콘텐츠 변경 명령 전송 (Host) */
    sendChangeContent: (partyUrl: string) => Promise<void>;
}

export const useVideoSync = (): UseVideoSyncReturn => {
    const [videoState, setVideoState] = useState<VideoStatePayload | null>(null);

    useEffect(() => {
        // 비디오 상태 수신 리스너 등록
        const unsubscribe = wsBridge.onVideoReceived((message) => {
            // console.log('🎬 useVideoSync: 상태 업데이트 수신', message.payload);
            setVideoState(message.payload);
        });

        return () => {
            unsubscribe();
        };
    }, []);

    const sendPlay = useCallback(async (currentPosition: number, partyUrl: string) => {
        try {
            await wsBridge.sendVideoMessage('PLAY', currentPosition, true, partyUrl);
        } catch (e) {
            // console.error('❌ 명령 전송 실패 (PLAY)', e);
        }
    }, []);

    const sendPause = useCallback(async (currentPosition: number, partyUrl: string) => {
        try {
            await wsBridge.sendVideoMessage('PAUSE', currentPosition, false, partyUrl);
        } catch (e) {
            // console.error('❌ 명령 전송 실패 (PAUSE)', e);
        }
    }, []);

    const sendSeek = useCallback(async (targetPosition: number, isPlaying: boolean, partyUrl: string) => {
        try {
            await wsBridge.sendVideoMessage('SEEK', targetPosition, isPlaying, partyUrl);
        } catch (e) {
            // console.error('❌ 명령 전송 실패 (SEEK)', e);
        }
    }, []);

    const sendChangeContent = useCallback(async (partyUrl: string) => {
        try {
            await wsBridge.sendVideoMessage('CHANGE_CONTENT', 0, false, partyUrl);
        } catch (e) {
            // console.error('❌ 명령 전송 실패 (CHANGE_CONTENT)', e);
        }
    }, []);

    return {
        videoState,
        sendPlay,
        sendPause,
        sendSeek,
        sendChangeContent,
    };
};
