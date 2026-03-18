/**
 * useExtension Hook
 * 
 * 파티 관리(강퇴, 뮤트, 상태 변경) 알림을 수신하는 React Hook
 * 백그라운드 WebSocket을 통해 확장 이벤트를 수신합니다.
 */

import { useState, useEffect } from 'react';
import { wsBridge } from '@/lib/messaging/WebSocketBridge';
import type { ExtensionMessage } from '@/types/websocket/extension';

export interface UseExtensionReturn {
    /** 마지막으로 수신된 익스텐션 이벤트 */
    lastEvent: ExtensionMessage | null;
    /** 에러 메시지 */
    error: string | null;
}

export const useExtension = (): UseExtensionReturn => {
    const [lastEvent, setLastEvent] = useState<ExtensionMessage | null>(null);
    const [error, setError] = useState<string | null>(null);

    useEffect(() => {
        // console.log('🎬 [useExtension] 초기화 중...');


        // 확장 메시지 수신 리스너 등록
        const unsubscribe = wsBridge.onExtensionReceived((message) => {
            // console.log('📨 [useExtension] 확장 메시지 수신:', message);
            setLastEvent(message.payload);
            setError(null);
        });

        // console.log('✅ [useExtension] 리스너 등록 완료');

        return () => {
            // console.log('🔌 [useExtension] 리스너 해제');
            unsubscribe();
        };
    }, []);

    return {
        lastEvent,
        error
    };
};
