import { useQuery, UseQueryOptions } from '@tanstack/react-query';
import { getUsers, getUser, User } from '../../api/endpoints/example';

/**
 * Query Keys
 * 
 * Query key는 캐시를 식별하는 고유 키입니다.
 * 배열 형태로 정의하며, 계층 구조를 가질 수 있습니다.
 */
export const userKeys = {
    all: ['users'] as const,
    lists: () => [...userKeys.all, 'list'] as const,
    list: (filters?: Record<string, unknown>) =>
        [...userKeys.lists(), filters] as const,
    details: () => [...userKeys.all, 'detail'] as const,
    detail: (id: string) => [...userKeys.details(), id] as const,
};

/**
 * 사용자 목록 조회 Query Hook
 * 
 * @example
 * ```tsx
 * function UserList() {
 *   const { data, isLoading, error } = useUsers();
 *   
 *   if (isLoading) return <div>Loading...</div>;
 *   if (error) return <div>Error: {error.message}</div>;
 *   
 *   return (
 *     <ul>
 *       {data?.map(user => (
 *         <li key={user.id}>{user.name}</li>
 *       ))}
 *     </ul>
 *   );
 * }
 * ```
 */
export function useUsers(
    options?: Omit<UseQueryOptions<User[], Error>, 'queryKey' | 'queryFn'>
) {
    return useQuery({
        queryKey: userKeys.lists(),
        queryFn: getUsers,
        ...options,
    });
}

/**
 * 특정 사용자 조회 Query Hook
 * 
 * @example
 * ```tsx
 * function UserProfile({ userId }: { userId: string }) {
 *   const { data: user, isLoading } = useUser(userId);
 *   
 *   if (isLoading) return <div>Loading...</div>;
 *   
 *   return <div>{user?.name}</div>;
 * }
 * ```
 */
export function useUser(
    userId: string,
    options?: Omit<UseQueryOptions<User, Error>, 'queryKey' | 'queryFn'>
) {
    return useQuery({
        queryKey: userKeys.detail(userId),
        queryFn: () => getUser(userId),
        enabled: !!userId, // userId가 있을 때만 쿼리 실행
        ...options,
    });
}
