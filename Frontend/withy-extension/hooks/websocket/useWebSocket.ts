/**
 * useWebSocket Hook
 * 
 * WebSocket 연결 상태 관리 및 기본 제어를 제공하는 커스텀 훅
 * 백그라운드 스크립트의 WebSocket 연결을 사용합니다.
 */

import { useState, useEffect, useCallback } from 'react';
import { wsBridge } from '@/lib/messaging/WebSocketBridge';
import type { HandshakeRequest } from '@/types/websocket';

export interface UseWebSocketReturn {
    /** WebSocket 연결 상태 */
    isConnected: boolean;
    /** 연결 에러 */
    connectionError: string | null;
    /** WebSocket 연결 */
    connect: () => Promise<void>;
    /** WebSocket 연결 해제 */
    disconnect: () => Promise<void>;
    /** 핸드셰이크 전송 */
    sendHandshake: (data?: HandshakeRequest) => Promise<void>;
}

/**
 * WebSocket 연결 관리 Hook
 * 
 * @returns WebSocket 연결 상태 및 제어 함수
 * 
 * @example
 * ```tsx
 * const { isConnected, connect, disconnect } = useWebSocket();
 * 
 * useEffect(() => {
 *   connect();
 * }, []);
 * ```
 */
export const useWebSocket = (): UseWebSocketReturn => {
    const [isConnected, setIsConnected] = useState(false);
    const [connectionError, setConnectionError] = useState<string | null>(null);

    // 연결 상태 업데이트 구독
    useEffect(() => {
        // console.log('🎧 [useWebSocket] 연결 상태 리스너 등록 중...');
        const unsubscribe = wsBridge.onStatusUpdate((connected, error) => {
            // console.log('🔔 [useWebSocket] 연결 상태 변경:', { connected, error });
            setIsConnected(connected);
            setConnectionError(error || null);
        });

        // console.log('✅ [useWebSocket] 리스너 등록 완료');
        return () => {
            // console.log('🔌 [useWebSocket] 리스너 해제');
            unsubscribe();
        };
    }, []);

    /**
     * WebSocket 연결
     */
    const connect = useCallback(async () => {
        try {
            // console.log('🔌 [useWebSocket] WebSocket 연결 요청...');
            const success = await wsBridge.requestConnect();

            if (!success) {
                throw new Error('WebSocket 연결 실패');
            }
            // console.log('✅ [useWebSocket] WebSocket 연결 성공');
            setConnectionError(null);
        } catch (error) {
            // console.error('❌ [useWebSocket] WebSocket 연결 실패:', error);
            const errorMessage = error instanceof Error ? error.message : 'Unknown error';
            setConnectionError(errorMessage);
            throw error;
        }
    }, []);

    /**
     * WebSocket 연결 해제
     */
    const disconnect = useCallback(async () => {
        try {
            // console.log('🔌 WebSocket 연결 해제 요청...');
            await wsBridge.requestDisconnect();
            // console.log('✅ WebSocket 연결 해제 완료');
        } catch (error) {
            // console.error('❌ WebSocket 연결 해제 실패:', error);
        }
    }, []);

    /**
     * 핸드셰이크 전송
     */
    const sendHandshake = useCallback(async (data?: HandshakeRequest) => {
        try {
            await wsBridge.sendHandshake(data);
        } catch (error) {
            // console.error('❌ 핸드셰이크 전송 실패:', error);
        }
    }, []);

    return {
        isConnected,
        connectionError,
        connect,
        disconnect,
        sendHandshake,
    };
};
