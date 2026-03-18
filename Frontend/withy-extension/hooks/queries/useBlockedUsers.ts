import { useQuery } from '@tanstack/react-query';
import { getBlockedUsers } from '@/api/endpoints/user';

/**
 * 차단된 사용자 목록 조회 Hook
 */
export function useBlockedUsers() {
    return useQuery({
        queryKey: ['blockedUsers'],
        queryFn: async () => {
            const response = await getBlockedUsers();
            return response.data;
        },
        staleTime: 1000 * 60 * 5, // 5분 캐싱
    });
}
