import { useMutation, useQueryClient, UseMutationOptions } from '@tanstack/react-query';
import { updateParty } from '../../api/endpoints/party';
import { UpdatePartyRequest, PartyResponse, ApiResponse } from '../../types/party';

/**
 * 파티 정보 수정 Mutation Hook
 * 
 * @example
 * ```tsx
 * function SettingsModal({ partyId }: { partyId: number }) {
 *   const updatePartyMutation = useUpdateParty();
 *   
 *   const handleSubmit = (data: UpdatePartyRequest) => {
 *     updatePartyMutation.mutate({ partyId, data }, {
 *       onSuccess: () => {
 *         console.log('파티 정보가 수정되었습니다!');
 *       },
 *       onError: (error) => {
 *         console.error('파티 정보 수정 실패:', error);
 *       },
 *     });
 *   };
 *   
 *   return (
 *     <form onSubmit={handleSubmit}>
 *       {updatePartyMutation.isPending && <div>저장 중...</div>}
 *       {updatePartyMutation.isError && <div>오류 발생!</div>}
 *     </form>
 *   );
 * }
 * ```
 */
export function useUpdateParty(
    options?: Omit<
        UseMutationOptions<
            ApiResponse<PartyResponse>,
            Error,
            { partyId: number; data: UpdatePartyRequest }
        >,
        'mutationFn'
    >
) {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: ({ partyId, data }) => updateParty(partyId, data),
        onSuccess: (response, variables, context, mutation) => {
            // 파티 관련 캐시 무효화 (필요시 추가)
            // queryClient.invalidateQueries({ queryKey: ['party', variables.partyId] });

            options?.onSuccess?.(response, variables, context, mutation);
        },
        ...options,
    });
}
