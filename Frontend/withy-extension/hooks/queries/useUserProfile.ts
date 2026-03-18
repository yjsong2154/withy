import { useQuery, UseQueryOptions } from '@tanstack/react-query';
import { getUserProfile, getMyProfile } from '@/api/endpoints/user';
import { UserProfile } from '@/types/user';
import { ApiResponse } from '@/types/party';

/**
 * 유저 프로필 조회 Hook
 */
export function useUserProfile(
    userId: number,
    options?: Omit<
        UseQueryOptions<ApiResponse<UserProfile>, Error>,
        'queryKey' | 'queryFn'
    >
) {
    return useQuery({
        queryKey: ['userProfile', userId],
        queryFn: () => getUserProfile(userId),
        enabled: !!userId, // userId가 있을 때만 실행
        ...options,
    });
}

/**
 * 내 프로필 조회 Hook
 */
export function useMyProfile(
    options?: Omit<
        UseQueryOptions<ApiResponse<UserProfile>, Error>,
        'queryKey' | 'queryFn'
    >
) {
    return useQuery({
        queryKey: ['myProfile'],
        queryFn: getMyProfile,
        ...options,
    });
}
