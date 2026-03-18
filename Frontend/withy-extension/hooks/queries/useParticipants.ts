import { useQuery, UseQueryOptions } from '@tanstack/react-query';
import { getParticipants } from '../../api/endpoints/party';
import { Participant, ApiResponse } from '../../types/party';

/**
 * 참여자 목록 조회 Query Hook
 * 
 * @example
 * ```tsx
 * function ParticipantList({ partyId }: { partyId: number }) {
 *   const { data, isLoading, error } = useParticipants(partyId);
 *   
 *   if (isLoading) return <div>로딩 중...</div>;
 *   if (error) return <div>오류 발생!</div>;
 *   
 *   return (
 *     <ul>
 *       {data?.data.map(participant => (
 *         <li key={participant.userId}>{participant.nickname}</li>
 *       ))}
 *     </ul>
 *   );
 * }
 * ```
 */
export function useParticipants(
    partyId: number,
    options?: Omit<
        UseQueryOptions<ApiResponse<Participant[]>, Error>,
        'queryKey' | 'queryFn'
    >
) {
    return useQuery({
        queryKey: ['participants', partyId],
        queryFn: () => getParticipants(partyId),
        ...options,
    });
}
