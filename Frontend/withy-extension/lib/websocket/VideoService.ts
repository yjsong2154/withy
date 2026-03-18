/**
 * Video Service
 * 
 * 비디오 재생 상태 동기화를 담당하는 서비스 클래스
 */

import { Client, IMessage, StompSubscription } from '@stomp/stompjs';
import type { VideoStatePayload, VideoCommandType } from '@/types/websocket/video';

export class VideoService {
    private subscriptions: StompSubscription[] = [];

    constructor(
        private client: Client,
        private partyId: number
    ) { }

    /**
     * 비디오 상태 변경 구독 (모든 파티원)
     * 구독 경로: /sub/party/{partyId}/extension
     */
    subscribe(onStateChange: (payload: VideoStatePayload) => void): void {
        const destination = `/sub/party/${this.partyId}/extension`;

        // console.log(`📡 VideoService: 구독 시작 -> ${destination}`);

        const subscription = this.client.subscribe(
            destination,
            (msg: IMessage) => {
                try {
                    const payload: VideoStatePayload = JSON.parse(msg.body);
                    // console.log('📥 [VideoService] 메시지 수신:', payload);
                    onStateChange(payload);
                } catch (error) {
                    // console.error('❌ [VideoService] 파싱 에러:', error);
                }
            }
        );

        this.subscriptions.push(subscription);
    }

    /**
     * 비디오 상태 변경 발행 (호스트 전용)
     * 발행 경로: /pub/party/{partyId}/extension/state
     */
    public publishState(
        commandType: VideoCommandType,
        currentPosition: number,
        isPlaying: boolean,
        partyUrl: string
    ): void {
        if (!this.client.connected) {
            // console.warn('⚠️ [VideoService] WebSocket 연결 안됨. 메시지 전송 불가.');
            return;
        }

        const payload: VideoStatePayload = {
            commandType,
            currentPosition,
            isPlaying,
            partyUrl,
            timestamp: Date.now()
        };

        const destination = `/pub/party/${this.partyId}/extension/state`;

        // console.log(`📤 [VideoService] 상태 전송 -> ${destination}`, payload);

        this.client.publish({
            destination,
            body: JSON.stringify(payload),
        });
    }

    /**
     * 편의 메서드들
     */
    sendPlay(currentPosition: number, partyUrl: string): void {
        this.publishState('PLAY', currentPosition, true, partyUrl);
    }

    sendPause(currentPosition: number, partyUrl: string): void {
        this.publishState('PAUSE', currentPosition, false, partyUrl);
    }

    sendSeek(targetPosition: number, isPlaying: boolean, partyUrl: string): void {
        this.publishState('SEEK', targetPosition, isPlaying, partyUrl);
    }

    sendChangeContent(partyUrl: string): void {
        this.publishState('CHANGE_CONTENT', 0, false, partyUrl);
    }

    /**
     * 구독 해제
     */
    unsubscribe(): void {
        this.subscriptions.forEach(sub => sub.unsubscribe());
        this.subscriptions = [];
        // console.log('🔌 [VideoService] 구독 해제 완료');
    }
}
