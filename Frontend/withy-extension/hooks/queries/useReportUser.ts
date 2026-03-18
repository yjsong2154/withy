import { useMutation, UseMutationOptions } from '@tanstack/react-query';
import { reportUser, ReportUserRequest, ReportUserResponse } from '@/api/endpoints/report';
import { ApiResponse } from '@/types/party';

/**
 * 유저 신고 Mutation Hook
 * 
 * @example
 * ```tsx
 * function MessageItem() {
 *   const reportUserMutation = useReportUser();
 *   
 *   const handleReport = (chatId: number) => {
 *     reportUserMutation.mutate({ chatId, reason: "신고하기" }, {
 *       onSuccess: () => {
 *         console.log('신고가 접수되었습니다!');
 *       },
 *       onError: (error) => {
 *         console.error('신고 실패:', error);
 *       },
 *     });
 *   };
 *   
 *   return (
 *     <button onClick={() => handleReport(messageId)}>
 *       {reportUserMutation.isPending && <div>신고 중...</div>}
 *       신고하기
 *     </button>
 *   );
 * }
 * ```
 */
export function useReportUser(
    options?: Omit<
        UseMutationOptions<
            ApiResponse<ReportUserResponse>,
            Error,
            ReportUserRequest
        >,
        'mutationFn'
    >
) {
    return useMutation({
        mutationFn: reportUser,
        ...options,
    });
}
