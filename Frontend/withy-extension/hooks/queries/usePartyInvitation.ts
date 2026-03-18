import { useMutation, UseMutationOptions } from '@tanstack/react-query';
import { inviteFriend } from '@/api/endpoints/party';
import { ApiResponse } from '@/types/party';

interface InviteFriendPayload {
  partyId: number;
  targetUserId: number;
}

/**
 * 친구 초대 Mutation Hook
 */
export function useInviteFriend(
  options?: Omit<
    UseMutationOptions<
      ApiResponse<boolean>,
      Error,
      InviteFriendPayload
    >,
    'mutationFn'
  >
) {
  return useMutation({
    mutationFn: ({ partyId, targetUserId }) => inviteFriend(partyId, targetUserId),
    ...options,
  });
}
