import { post } from '../client';
import { ApiResponse } from '@/types/party';

/**
 * 유저 신고 요청 DTO
 */
export interface ReportUserRequest {
    chatId: number;
    reason: string;
}

/**
 * 유저 신고 응답 (빈 객체)
 */
export type ReportUserResponse = Record<string, never>;

/**
 * 특정 채팅 메시지를 기반으로 유저를 신고합니다.
 * 
 * @param data - 신고 요청 데이터 (chatId, reason)
 * @returns API 응답
 */
export async function reportUser(
    data: ReportUserRequest
): Promise<ApiResponse<ReportUserResponse>> {
    return post<ApiResponse<ReportUserResponse>>('/api/v1/users/reports', data);
}
