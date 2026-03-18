/**
 * Chat API
 * 
 * 채팅 관련 REST API 요청을 처리합니다.
 */

import { ApiResponse } from '@/types/party';
import { post, del } from './client';

export interface TranslationRequest {
    chatId: number;
    partyId: number;
    content: string;
    targetLang: string;
}

export interface TranslationResponse {
    translatedContent: string;
}

/**
 * 메시지 번역 요청
 * 
 * @param request 번역 요청 정보
 * @returns 번역된 메시지 정보
 */
export async function translateMessage(request: TranslationRequest): Promise<ApiResponse<TranslationResponse>> {
    // console.log('[API] translateMessage request:', request);
    return post<ApiResponse<TranslationResponse>>('/api/v1/chats/translate', request);
}

/**
 * 메시지 삭제 요청 (호스트/매니저 권한)
 * 
 * @param chatId 삭제할 메시지 ID
 * @param token (Optional) 인증 토큰 (apiClient에서 자동 처리됨)
 */
export async function deleteMessage(chatId: number, token?: string): Promise<ApiResponse<void>> {
    return del<ApiResponse<void>>(`/api/chat/messages/${chatId}`);
}
