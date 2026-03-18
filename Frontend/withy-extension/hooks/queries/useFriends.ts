import { useQuery, UseQueryOptions } from '@tanstack/react-query';
import { getFriends } from '@/api/endpoints/user';
import { ApiResponse } from '@/types/party';
import { Friend } from '@/types/user';

/**
 * 친구 목록 조회 Hook
 */
export function useFriends(
  options?: Omit<
    UseQueryOptions<ApiResponse<Friend[]>, Error>,
    'queryKey' | 'queryFn'
  >
) {
  return useQuery({
    queryKey: ['friends'],
    queryFn: getFriends,
    ...options,
  });
}
