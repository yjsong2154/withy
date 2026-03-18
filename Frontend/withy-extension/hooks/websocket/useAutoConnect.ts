/**
 * useAutoConnect Hook
 * 
 * 컴포넌트 마운트 시 자동으로 WebSocket 연결을 수행하는 커스텀 훅
 */

import { useEffect } from 'react';
import { useWebSocket } from './useWebSocket';

export interface UseAutoConnectOptions {
    /** 자동 연결 활성화 여부 (기본값: true) */
    enabled?: boolean;
    /** 핸드셰이크 데이터 */
    handshakeData?: {
        deviceType?: string;
        browser?: string;
    };
}

/**
 * 자동 WebSocket 연결 Hook
 * 
 * @param options - 자동 연결 옵션
 * @returns useWebSocket의 반환값 + reconnect 함수
 * 
 * @example
 * ```tsx
 * const { isConnected, reconnect } = useAutoConnect({
 *   enabled: true,
 *   handshakeData: { deviceType: 'chrome-extension', browser: 'Chrome' }
 * });
 * ```
 */
export const useAutoConnect = (options: UseAutoConnectOptions = {}) => {
    const { enabled = true, handshakeData } = options;
    const webSocketHook = useWebSocket();
    const { connect, sendHandshake, isConnected, disconnect } = webSocketHook;

    const initConnection = async () => {
        try {
            // console.log('🔌 [useAutoConnect] 자동 WebSocket 연결 시작...');
            await connect();

            // console.log('✅ [useAutoConnect] WebSocket 연결 성공, 핸드셰이크 전송...');
            sendHandshake(handshakeData);
            // console.log('✅ [useAutoConnect] 핸드셰이크 전송 완료');
        } catch (error) {
            // console.error('❌ [useAutoConnect] 자동 WebSocket 연결 실패:', error);
            throw error;
        }
    };

    useEffect(() => {
        if (!enabled) {
            // console.log('⚠️ [useAutoConnect] 비활성화됨 (enabled=false)');
            return;
        }

        // console.log('🚀 [useAutoConnect] 초기화 시작...');
        const init = async () => {
            // 이미 연결되어 있지 않은 경우에만 연결
            if (!isConnected) {
                // console.log('🔌 [useAutoConnect] 연결되지 않음, 연결 시도...');
                try {
                    await initConnection();
                } catch (error) {
                    // 에러는 이미 로깅됨
                }
            } else {
                // console.log('✅ [useAutoConnect] 이미 연결됨');
            }
        };

        init();

        // 백그라운드 연결이므로 컴포넌트 언마운트 시에도 연결 유지
        // cleanup 함수 제거
    }, [enabled]); // enabled만 의존성에 포함 (연결은 한 번만)

    /**
     * 재연결 함수
     * 기존 연결을 끊고 새로운 연결을 시도합니다.
     */
    const reconnect = async () => {
        // console.log('🔄 WebSocket 재연결 시도...');

        // 기존 연결이 있다면 끊기
        if (isConnected) {
            disconnect();
            // 연결 해제 후 잠시 대기
            await new Promise(resolve => setTimeout(resolve, 500));
        }

        // 새로운 연결 시도
        await initConnection();
    };

    return {
        ...webSocketHook,
        reconnect,
    };
};
