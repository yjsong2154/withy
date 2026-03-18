/**
 * Handshake Service
 * 
 * 핸드셰이크 처리를 전담하는 서비스 클래스
 */

import { Client, IMessage, StompSubscription } from '@stomp/stompjs';
import type { HandshakeRequest, HandshakeResponse } from '@/types/websocket';

export class HandshakeService {
    private subscription: StompSubscription | null = null;

    constructor(
        private client: Client,
        private partyId: number
    ) { }

    /**
     * 핸드셰이크 응답 구독
     * 
     * @param onResponse - 핸드셰이크 응답 수신 콜백
     */
    subscribe(onResponse: (response: HandshakeResponse) => void): void {
        const subscriptionPath = `/user/queue/party/${this.partyId}/extension/handshake`;

        // console.log('📡 핸드셰이크 응답 구독 중:', subscriptionPath);

        this.subscription = this.client.subscribe(subscriptionPath, (message: IMessage) => {
            // console.log('📨 핸드셰이크 응답 수신!');
            // console.log('Raw Message:', message);

            try {
                const response: HandshakeResponse = JSON.parse(message.body);
                // console.log('✅ 파싱된 응답 데이터:', response);
                // console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
                // console.log('파티 ID:', response.partyId);
                // console.log('현재 재생 위치:', response.currentPosition, '초');
                // console.log('재생 상태:', response.playbackState);
                // console.log('마지막 업데이트:', response.lastUpdated);
                // console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');

                onResponse(response);
            } catch (error) {
                // console.error('응답 파싱 실패:', error);
                // console.log('원본 메시지:', message.body);
            }
        });
    }

    /**
     * 핸드셰이크 메시지 전송
     * 
     * @param data - 핸드셰이크 요청 데이터 (선택)
     */
    sendHandshake(data?: HandshakeRequest): void {
        if (!this.client.connected) {
            // console.error('❌ WebSocket이 연결되지 않았습니다.');
            return;
        }

        const destination = `/pub/party/${this.partyId}/extension/handshake`;
        const body = data ? JSON.stringify(data) : '';

        // console.log('📤 핸드셰이크 메시지 전송...');
        // console.log('Destination:', destination);
        // console.log('Body:', body || '(Empty)');

        this.client.publish({
            destination,
            body,
        });

        // console.log('✅ 핸드셰이크 메시지 전송 완료!');
    }

    /**
     * 구독 해제
     */
    unsubscribe(): void {
        if (this.subscription) {
            this.subscription.unsubscribe();
            this.subscription = null;
            // console.log('🔌 핸드셰이크 구독 해제 완료');
        }
    }
}
