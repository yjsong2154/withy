import { useMutation, UseMutationOptions } from '@tanstack/react-query';
import { sendFriendRequest } from '@/api/endpoints/user';
import { ApiResponse, FriendRequestPayload } from '@/types/user';

/**
 * 친구 신청 Mutation Hook
 */
export function useFriendRequest(
    options?: Omit<
        UseMutationOptions<
            ApiResponse<void>,
            Error,
            FriendRequestPayload
        >,
        'mutationFn'
    >
) {
    return useMutation({
        mutationFn: sendFriendRequest,
        ...options,
    });
}
