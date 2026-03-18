import { get, put, patch, del, post } from '../client';
import { UpdatePartyRequest, PartyResponse, PartyDetailResponse, ApiResponse, Participant, PartyPasswordResponse } from '../../types/party';

/**
 * 파티 API 엔드포인트
 */

/**
 * 파티 정보 수정
 * PUT /api/v1/parties/{partyId}
 * 
 * @param partyId - 파티 ID
 * @param data - 수정할 파티 정보
 * @returns 수정된 파티 정보
 */
export function updateParty(
    partyId: number,
    data: UpdatePartyRequest
): Promise<ApiResponse<PartyResponse>> {
    return put<ApiResponse<PartyResponse>>(`/api/v1/parties/${partyId}`, data);
}

/**
 * 친구 초대 (DM 발송)
 */
export async function inviteFriend(partyId: number, targetUserId: number): Promise<ApiResponse<boolean>> {
    return post<ApiResponse<boolean>>(`/api/v1/parties/${partyId}/invitations`, {
        targetUserId,
        message: "같이 시청해요!"
    });
}

/**
 * 파티 상세 정보 조회
 * GET /api/v1/parties/{partyId}
 * 
 * @param partyId - 파티 ID
 * @returns 파티 상세 정보
 */
export function getPartyDetail(
    partyId: number
): Promise<ApiResponse<PartyDetailResponse>> {
    return get<ApiResponse<PartyDetailResponse>>(`/api/v1/parties/${partyId}`);
}

/**
 * 참여자 목록 조회
 * GET /api/v1/parties/{partyId}/participants
 * 
 * @param partyId - 파티 ID
 * @returns 참여자 목록
 */
export function getParticipants(
    partyId: number
): Promise<ApiResponse<Participant[]>> {
    return get<ApiResponse<Participant[]>>(`/api/v1/parties/${partyId}/participants`);
}

/**
 * 참여자 역할 변경 (승급/강등/위임)
 * PATCH /api/v1/parties/{partyId}/participants/{targetUserId}
 * 
 * @param partyId - 파티 ID
 * @param targetUserId - 대상 유저 ID
 * @param newRole - 변경할 역할 ("MANAGER", "GUEST", "HOST")
 */
export function updateParticipantRole(
    partyId: number,
    targetUserId: number,
    newRole: 'MANAGER' | 'GUEST' | 'HOST'
): Promise<ApiResponse<void>> {
    return patch<ApiResponse<void>>(`/api/v1/parties/${partyId}/participants/${targetUserId}`, { newRole });
}

/**
 * 참여자 강제 퇴장 (Ban)
 * DELETE /api/v1/parties/{partyId}/participants/{targetUserId}?status=BANNED
 * 
 * @param partyId - 파티 ID
 * @param targetUserId - 강퇴할 유저 ID
 */
export function banParticipant(
    partyId: number,
    targetUserId: number
): Promise<ApiResponse<void>> {
    return del<ApiResponse<void>>(`/api/v1/parties/${partyId}/participants/${targetUserId}?status=BANNED`);
}

/**
 * 파티 활성화 (시작)
 * PATCH /api/v1/parties/{partyId}/active
 * 
 * @param partyId - 파티 ID
 */
export function activateParty(
    partyId: number
): Promise<ApiResponse<void>> {
    return patch<ApiResponse<void>>(`/api/v1/parties/${partyId}/active`, {});
}

/**
 * 파티 비밀번호 조회 (방장 전용)
 * GET /api/v1/parties/{partyId}/password
 * 
 * @param partyId - 파티 ID
 * @returns 파티 비밀번호
 */
export function getPartyPassword(
    partyId: number
): Promise<ApiResponse<PartyPasswordResponse>> {
    return get<ApiResponse<PartyPasswordResponse>>(`/api/v1/parties/${partyId}/password`);
}
/**
 * 파티 종료 (삭제) - 방장 전용
 * DELETE /api/v1/parties/{partyId}
 * 
 * @param partyId - 파티 ID
 */
export function deleteParty(
    partyId: number
): Promise<ApiResponse<void>> {
    return del<ApiResponse<void>>(`/api/v1/parties/${partyId}`);
}
