/**
 * Extension Service
 * 
 * 파티 관리(강퇴, 뮤트, 상태 변경 등) 알림을 수신하는 서비스 클래스
 */

import { Client, IMessage, StompSubscription } from '@stomp/stompjs';
import type { ExtensionMessage, ExtensionServiceCallback } from '@/types/websocket/extension';

export class ExtensionService {
    private subscription: StompSubscription | null = null;
    private callbacks: ExtensionServiceCallback | null = null;

    constructor(
        private client: Client,
        private partyId: number
    ) { }

    /**
     * 익스텐션 이벤트 구독
     * 
     * @param callbacks - 이벤트별 처리 콜백
     */
    subscribe(callbacks: ExtensionServiceCallback): void {
        this.callbacks = callbacks;
        const subscriptionPath = `/sub/party/${this.partyId}/extension`;

        // console.log('📡 익스텐션 이벤트 구독 중:', subscriptionPath);

        this.subscription = this.client.subscribe(subscriptionPath, (message: IMessage) => {
            // console.log('📨 익스텐션 이벤트 수신!');

            try {
                // 메시지 파싱
                const data: ExtensionMessage = JSON.parse(message.body);
                // console.log('📦 [ExtensionService] Raw data:', data);

                // 특별 케이스: 타입이 없지만 status가 ACTIVE인 경우 (파티 활성화 브로드캐스트)
                if (!data.type && data.status === 'ACTIVE' && data.role) {
                    // console.log('🎉 [ExtensionService] 파티 활성화 알림 수신');
                    this.callbacks?.onPartyActive?.(data);
                    return;
                }

                // 비디오 메시지(commandType)인 경우 무시 (VideoService에서 처리)
                if ((data as any).commandType) {
                    // console.log('🎥 [ExtensionService] 비디오 메시지 수신 (무시됨)');
                    return;
                }

                // 타입에 따른 콜백 실행
                switch (data.type) {
                    case 'USER_BANNED':
                        // console.log('🚫 [ExtensionService] 유저 차단 알림 수신:', data);
                        this.callbacks?.onUserBanned(data);
                        break;
                    case 'USER_MUTED':
                        // console.log('🔇 [ExtensionService] 유저 뮤트 알림 수신:', data);
                        this.callbacks?.onUserMuted(data);
                        break;
                    case 'PARTICIPANT_STATUS_UPDATE':
                        // console.log('🔄 [ExtensionService] 참여자 상태 업데이트 수신:', data);
                        this.callbacks?.onParticipantStatusUpdate(data);
                        break;
                    case 'PARTY_DELETED':
                        this.handlePartyEndEvent(data, 'PARTY_DELETED', this.callbacks?.onPartyDeleted);
                        break;
                    case 'PARTY_ENDED':
                        this.handlePartyEndEvent(data, 'PARTY_ENDED', this.callbacks?.onPartyEnded);
                        break;
                    default:
                    // console.warn('⚠️ [ExtensionService] 알 수 없는 이벤트 타입:', data.type, 'Data:', data);
                }

            } catch (error) {
                // console.error('❌ 익스텐션 이벤트 파싱 실패:', error);
                // console.log('원본 메시지:', message.body);
            }
        });
    }

    /**
     * 파티 종료 관련 이벤트 처리 (Host 체크 포함)
     */
    private async handlePartyEndEvent(
        data: ExtensionMessage,
        type: string,
        callback?: (data: ExtensionMessage) => void
    ) {
        try {
            const storage = await chrome.storage.local.get('userRole');

            // 호스트인 경우 종료 이벤트 무시
            if (storage.userRole === 'Host') {
                // console.log(`🛡️ [ExtensionService] 호스트이므로 ${type} 이벤트 무시됨`);
                return;
            }

            // console.log(`🚨 [ExtensionService] ${type} 알림 수신:`, data);
            callback?.(data);

        } catch (error) {
            // console.error(`❌ [ExtensionService] ${type} 처리 중 오류:`, error);
            // 에러 발생 시 안전하게 콜백 실행 (또는 무시)
            // 여기서는 안전하게 원래 로직대로 실행
            // console.log(`🚨 [ExtensionService] (Fallback) ${type} 알림 수신:`, data);
            callback?.(data);
        }
    }

    /**
     * 구독 해제
     */
    unsubscribe(): void {
        if (this.subscription) {
            this.subscription.unsubscribe();
            this.subscription = null;
            this.callbacks = null;
            // console.log('🔌 익스텐션 구독 해제 완료');
        }
    }
}
