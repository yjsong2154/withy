/**
 * usePartyManagement Hook
 * 
 * 파티 관리 기능(참여자 역할 변경 등)을 위한 Hook
 */

import { useMutation, useQueryClient } from '@tanstack/react-query';
import { updateParticipantRole, banParticipant } from '@/api/endpoints/party';
import type { ParticipantRole } from '@/types/party';

// 변경: onSuccess 콜백을 인자로 받을 수 있도록 수정
export const usePartyManagement = (partyId: number) => {
    const queryClient = useQueryClient();

    // 역할 변경 Mutation (승급/강등 등)
    const { mutate: changeRole } = useMutation({
        mutationFn: async ({ targetUserId, newRole }: { targetUserId: number; newRole: ParticipantRole }) => {
            const response = await updateParticipantRole(partyId, targetUserId, newRole);
            return response.data;
        },
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['participants', partyId] });
        },
        onError: (error) => {
            // console.error('❌ 역할 변경 실패:', error);
        }
    });

    // 강제 퇴장 Mutation
    const { mutate: banUser } = useMutation({
        mutationFn: async (targetUserId: number) => {
            const response = await banParticipant(partyId, targetUserId);
            return response.data;
        },
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['participants', partyId] });
        },
        onError: (error) => {
            // console.error('❌ 강제 퇴장 실패:', error);
        }
    });

    return {
        changeRole,
        banUser
    };
};
