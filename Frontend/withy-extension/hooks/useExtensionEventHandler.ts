/**
 * useExtensionEventHandler.ts
 * 
 * 익스텐션 소켓 이벤트를 전역적으로 처리하는 Hook
 */

import { useEffect, useState } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { useExtension } from '@/hooks/websocket/useExtension';
import { getStoredUserId } from '@/utils/storage';

export const useExtensionEventHandler = (partyId: number) => {
    const { lastEvent } = useExtension();
    const queryClient = useQueryClient();

    const [currentUserId, setCurrentUserId] = useState<number | null>(null);

    useEffect(() => {
        const fetchUserId = async () => {
            const storedId = await getStoredUserId();
            setCurrentUserId(storedId);
        };
        fetchUserId();
    }, []);

    useEffect(() => {
        if (!lastEvent) return;

        console.log('⚡ [useExtensionEventHandler] 이벤트 감지:', lastEvent);

        switch (lastEvent.type) {
            case 'PARTICIPANT_STATUS_UPDATE':
                // console.log('🔄 참여자 상태 업데이트 -> 목록 쿼리 무효화');
                queryClient.invalidateQueries({ queryKey: ['participants', partyId] });
                break;

            case 'USER_BANNED':
                // console.log('🚫 [useExtensionEventHandler] 유저 차단 이벤트 처리:', lastEvent);
                // console.log('   - Target User ID:', lastEvent.targetUserId);
                // console.log('   - Current User ID:', currentUserId);

                queryClient.invalidateQueries({ queryKey: ['participants', partyId] });

                // 본인이 차단된 경우 탭 닫기
                // 서버 응답이 userId로 오는 경우와 targetUserId로 오는 경우 모두 처리
                const targetId = lastEvent.targetUserId || (lastEvent as any).userId;

                if (Number(targetId) === Number(currentUserId)) {
                    // console.log('⚠️ [useExtensionEventHandler] 본인이 강제 퇴장되었습니다. 정리 및 종료...');
                    alert('강제 퇴장되었습니다.');

                    // 백그라운드에게 정리 요청 (Waiting Room 리다이렉트 + Active Tab 닫기 + Storage 삭제)
                    chrome.runtime.sendMessage({ type: 'LEAVE_PARTY' }, (response) => {
                        if (chrome.runtime.lastError) {
                            // console.error('Failed to send LEAVE_PARTY:', chrome.runtime.lastError);
                        }
                    });
                } else {
                    // console.log('   - 본인이 아니므로 무시합니다.');
                }
                break;

            case 'USER_MUTED':
                // console.log('🔇 유저 뮤트 -> 목록 쿼리 무효화');
                queryClient.invalidateQueries({ queryKey: ['participants', partyId] });
                break;

            default:
                break;
        }
    }, [lastEvent, partyId, queryClient, currentUserId]);
};
