/**
 * Chat Service
 * 
 * 채팅 메시지 송수신을 전담하는 서비스 클래스
 */

import { Client, IMessage, StompSubscription } from '@stomp/stompjs';
import type {
    ChatMessageRequest,
    ChatMessageResponse,
    MessageType
} from '@/types/websocket/chat';
import type {
    WebSocketError
} from '@/types/websocket/error';

export class ChatService {
    private subscriptions: StompSubscription[] = [];

    constructor(
        private client: Client,
        private partyId: number,
        private userId: number
    ) { }

    /**
     * 채팅 메시지 구독
     * 
     * @param onMessage - 메시지 수신 콜백
     * @param onError - 에러 수신 콜백 (선택)
     */
    subscribe(
        onMessage: (message: ChatMessageResponse) => void,
        onError?: (error: WebSocketError) => void
    ): void {
        // 메시지 수신 구독
        const messageSubscription = this.client.subscribe(
            `/sub/chat/room/${this.partyId}`,
            (msg: IMessage) => {
                try {
                    const message: ChatMessageResponse = JSON.parse(msg.body);
                    // console.log('📨 채팅 메시지 수신:', message);
                    onMessage(message);
                } catch (error) {
                    // console.error('❌ 메시지 파싱 실패:', error);
                }
            }
        );

        this.subscriptions.push(messageSubscription);
        // console.log(`✅ 채팅 구독 완료: /sub/chat/room/${this.partyId}`);

        // 에러 수신 구독
        if (onError) {
            const errorSubscription = this.client.subscribe(
                '/user/queue/errors',
                (msg: IMessage) => {
                    try {
                        const error: WebSocketError = JSON.parse(msg.body);
                        // console.error('⚠️ 서버 에러 수신:', error);
                        onError(error);
                    } catch (parseError) {
                        // console.error('❌ 에러 메시지 파싱 실패:', parseError);
                    }
                }
            );

            this.subscriptions.push(errorSubscription);
            // console.log('✅ 에러 구독 완료: /user/queue/errors');
        }
    }

    /**
     * 채팅 메시지 전송
     * 
     * @param content - 메시지 내용
     * @param type - 메시지 타입 (기본값: TEXT)
     */
    sendMessage(content: string, type: MessageType = 'TEXT'): void {
        if (!this.client.connected) {
            // console.error('❌ WebSocket이 연결되지 않았습니다.');
            return;
        }

        const message: ChatMessageRequest = {
            partyId: this.partyId,
            userId: this.userId,
            content,
            type,
        };

        // console.log('📤 채팅 메시지 전송:', message);

        this.client.publish({
            destination: '/pub/chat/message',
            body: JSON.stringify(message),
        });

        // console.log('✅ 메시지 전송 완료');
    }

    /**
     * 구독 해제
     */
    unsubscribe(): void {
        this.subscriptions.forEach(sub => sub.unsubscribe());
        this.subscriptions = [];
        // console.log('🔌 채팅 구독 해제 완료');
    }

    /**
     * 연결 상태 확인
     */
    isConnected(): boolean {
        return this.client.connected;
    }
}
