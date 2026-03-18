




/**
 * WebSocket Client (Refactored)
 * 
 * 서버와의 실시간 통신을 위한 WebSocket 연결을 관리합니다.
 * ChatService와 HandshakeService를 통해 기능별로 분리된 서비스를 제공합니다.
 */

import { Client } from '@stomp/stompjs';
import { ChatService } from './ChatService';
import { HandshakeService } from './HandshakeService';
import { VideoService } from './VideoService';
import { ExtensionService } from './ExtensionService';
import type { HandshakeRequest } from '@/types/websocket';

const DEFAULT_WS_URL = import.meta.env.VITE_WS_URL || 'http://localhost:8080';


// 환경 변수 디버깅 제거 (connect 내부로 이동)


export class WebSocketClient {
    private client: Client | null = null;
    private isConnected = false;
    private chatService: ChatService | null = null;
    private handshakeService: HandshakeService | null = null;
    private videoService: VideoService | null = null;
    private extensionService: ExtensionService | null = null;
    private listeners: ((isConnected: boolean) => void)[] = [];
    private debugInfo: { url: string; partyId: number; userId: number; hasToken: boolean } | null = null;

    /**
     * WebSocket 연결 생성
     */
    async connect(): Promise<void> {
        // 기존 연결이 있다면 먼저 정리
        if (this.isConnected || this.client?.active) {
            // console.log('⚠️ [WebSocketClient] 기존 연결 감지, 정리 후 재연결...');
            this.disconnect();
            // 약간의 지연이 필요할 수 있음
            await new Promise(resolve => setTimeout(resolve, 500));
        }

        return new Promise(async (resolve, reject) => {
            // console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
            // console.log('🔌 WebSocket 연결 시작...');

            try {
                // 1. 저장소에서 인증 정보 가져오기
                interface StorageData {
                    authToken?: string;
                    partyId?: number;
                    userId?: number;
                }
                const storage = await chrome.storage.local.get(['authToken', 'partyId', 'userId']) as StorageData;
                const AUTH_TOKEN = storage.authToken;
                const PARTY_ID = storage.partyId;
                const USER_ID = storage.userId;
                const WS_URL = DEFAULT_WS_URL;

                if (!AUTH_TOKEN || !PARTY_ID || !USER_ID) {
                    const msg = '❌ 인증 정보가 없습니다. Widdy 웹사이트 대기방에서 "확장 프로그램 동기화"를 진행해주세요.';
                    // console.error(msg);
                    // console.log('Current Storage:', storage);
                    reject(new Error(msg));
                    return;
                }

                // console.log('서버 URL:', WS_URL);
                // console.log('Party ID:', PARTY_ID);
                // console.log('User ID:', USER_ID);

                this.debugInfo = {
                    url: WS_URL,
                    partyId: PARTY_ID,
                    userId: USER_ID,
                    hasToken: !!AUTH_TOKEN
                };

                // console.log('📦 SockJS 모듈 로딩 중...');
                // SockJS 동적 import
                const SockJS = (await import('sockjs-client')).default;
                // console.log('✅ SockJS 모듈 로드 완료');

                // console.log('🔧 STOMP 클라이언트 생성 중...');
                // console.log('연결 URL:', WS_URL);
                // console.log('인증 토큰 길이:', AUTH_TOKEN.length);

                // 연결 타임아웃 설정 (30초)
                const timeoutId = setTimeout(() => {
                    // console.error('⏰ 연결 타임아웃 (30초)');
                    reject(new Error('연결 시간 초과'));
                }, 30000);

                // STOMP 클라이언트 생성
                this.client = new Client({
                    // SockJS를 사용한 WebSocket 연결
                    webSocketFactory: () => {
                        // console.log('🌐 SockJS 연결 생성 중...');
                        // SockJS는 http/https 프로토콜을 사용해야 함
                        const sockJsUrl = WS_URL.replace('wss://', 'https://').replace('ws://', 'http://');
                        // console.log('SockJS URL:', sockJsUrl);
                        return new SockJS(sockJsUrl);
                    },

                    // STOMP CONNECT 프레임 헤더에 Bearer 토큰 추가
                    connectHeaders: {
                        Authorization: `Bearer ${AUTH_TOKEN}`,
                    },

                    // 디버그 로깅
                    debug: (str) => {
                        // console.log('STOMP Debug:', str);
                    },

                    // 재연결 설정
                    reconnectDelay: 5000,
                    heartbeatIncoming: 4000,
                    heartbeatOutgoing: 4000,

                    // 연결 성공 콜백
                    onConnect: (frame) => {
                        clearTimeout(timeoutId);
                        // console.log('✅ WebSocket 연결 성공!', frame);
                        this.isConnected = true;

                        // 서비스 인스턴스 생성
                        this.chatService = new ChatService(this.client!, PARTY_ID, USER_ID);
                        this.handshakeService = new HandshakeService(this.client!, PARTY_ID);
                        this.videoService = new VideoService(this.client!, PARTY_ID);
                        this.extensionService = new ExtensionService(this.client!, PARTY_ID);

                        // console.log('✅ ChatService, HandshakeService, VideoService, ExtensionService 초기화 완료');

                        // 연결 상태 변경 알림
                        this.notifyListeners(true);

                        resolve();
                    },

                    // 연결 에러 콜백
                    onStompError: (frame) => {
                        clearTimeout(timeoutId);
                        // console.error('❌ STOMP 에러:', frame.headers['message']);
                        // console.error('에러 상세:', frame.body);
                        this.isConnected = false;
                        reject(new Error(frame.headers['message']));
                    },

                    // WebSocket 에러 콜백
                    onWebSocketError: (event) => {
                        clearTimeout(timeoutId);
                        // console.error('❌ WebSocket 에러:', event);
                        this.isConnected = false;
                        reject(event);
                    },

                    // 연결 종료 콜백
                    onDisconnect: () => {
                        // console.log('🔌 WebSocket 연결 종료');
                        this.isConnected = false;
                        this.chatService = null;
                        this.handshakeService = null;
                        this.videoService = null;
                        this.extensionService = null;
                    },

                    // WebSocket 연결 상태 변경 콜백
                    onWebSocketClose: (event) => {
                        // console.log('🔌 WebSocket Close 이벤트:', event);
                    },
                });

                // console.log('🚀 STOMP 클라이언트 활성화 중...');
                // 연결 활성화
                this.client.activate();
                // console.log('✅ activate() 호출 완료');

            } catch (error) {
                // console.error('❌ SockJS 로드 실패:', error);
                reject(error);
            }
        });
    }

    /**
     * ChatService 인스턴스 가져오기
     */
    getChatService(): ChatService {
        if (!this.chatService) {
            throw new Error('ChatService가 초기화되지 않았습니다. 먼저 connect()를 호출하세요.');
        }
        return this.chatService;
    }

    /**
     * HandshakeService 인스턴스 가져오기
     */
    getHandshakeService(): HandshakeService {
        if (!this.handshakeService) {
            throw new Error('HandshakeService가 초기화되지 않았습니다. 먼저 connect()를 호출하세요.');
        }
        return this.handshakeService;
    }

    /**
     * VideoService 인스턴스 가져오기
     */
    getVideoService(): VideoService {
        if (!this.videoService) {
            throw new Error('VideoService가 초기화되지 않았습니다. 먼저 connect()를 호출하세요.');
        }
        return this.videoService;
    }

    /**
     * ExtensionService 인스턴스 가져오기
     */
    getExtensionService(): ExtensionService {
        if (!this.extensionService) {
            throw new Error('ExtensionService가 초기화되지 않았습니다. 먼저 connect()를 호출하세요.');
        }
        return this.extensionService;
    }

    /**
     * 핸드셰이크 메시지 전송 (편의 메서드)
     */
    sendHandshake(data?: HandshakeRequest): void {
        this.getHandshakeService().sendHandshake(data);
    }

    /**
     * WebSocket 연결 종료
     */
    disconnect(): void {
        if (this.client) {
            // console.log('🔌 WebSocket 연결 종료 중...');

            // 서비스 구독 해제
            if (this.chatService) {
                this.chatService.unsubscribe();
            }
            if (this.handshakeService) {
                this.handshakeService.unsubscribe();
            }
            if (this.videoService) {
                this.videoService.unsubscribe();
            }
            if (this.extensionService) {
                this.extensionService.unsubscribe();
            }

            this.client.deactivate();
            this.isConnected = false;
            this.chatService = null;
            this.handshakeService = null;
            this.videoService = null;
            this.extensionService = null;

            this.notifyListeners(false);
        }
    }

    /**
     * 연결 상태 확인
     */
    getConnectionStatus(): boolean {
        return this.isConnected;
    }

    /**
     * 연결 상태 리스너 등록
     */
    addConnectionListener(listener: (isConnected: boolean) => void): void {
        this.listeners.push(listener);
        // 등록 즉시 현재 상태 알림
        // listener(this.isConnected); // 필요하다면 즉시 호출
    }

    /**
     * 연결 상태 리스너 제거
     */
    removeConnectionListener(listener: (isConnected: boolean) => void): void {
        this.listeners = this.listeners.filter(l => l !== listener);
    }

    /**
     * 디버그 정보 반환
     */
    getDebugInfo() {
        return this.debugInfo || {};
    }

    /**
     * 리스너들에게 상태 변경 알림
     */
    private notifyListeners(isConnected: boolean): void {
        this.listeners.forEach(listener => listener(isConnected));
    }
}

// 싱글톤 인스턴스
export const wsClient = new WebSocketClient();
