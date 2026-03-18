// ... existing code ...
import { get, post } from '../client';
import { ApiResponse } from '@/types/party'; // Using generic ApiResponse from party or defining new one
import { UserProfile, BlockedUser, FriendRequestPayload, Friend } from '@/types/user';

/**
 * 특정 유저의 상세 프로필 조회
 */
export async function getUserProfile(userId: number): Promise<ApiResponse<UserProfile>> {
    return get<ApiResponse<UserProfile>>(`/api/v1/users/${userId}`);
}

/**
 * 내 프로필 조회
 */
export async function getMyProfile(): Promise<ApiResponse<UserProfile>> {
    return get<ApiResponse<UserProfile>>('/api/v1/users/me');
}

/**
 * 차단된 사용자 목록 조회
 */
export async function getBlockedUsers(): Promise<ApiResponse<BlockedUser[]>> {
    return get<ApiResponse<BlockedUser[]>>('/api/v1/users/blocks');
}

/**
 * 유저 차단
 */
export async function blockUser(blockedId: number): Promise<ApiResponse<void>> {
    return post<ApiResponse<void>>('/api/v1/users/blocks', { blockedId });
}

/**
 * 친구 신청 발송
 */
export async function sendFriendRequest(payload: FriendRequestPayload): Promise<ApiResponse<void>> {
    return post<ApiResponse<void>>('/api/v1/users/friends/requests', payload);
}

/**
 * 친구 목록 조회
 */
export async function getFriends(): Promise<ApiResponse<Friend[]>> {
    return get<ApiResponse<Friend[]>>('/api/v1/users/friends');
}

interface ViewingHistoryRequest {
    externalId: string;
    videoDuration: number;
    lastPosition: number;
    playTimeSeconds: number;
    endedAt: string; // ISO string
    seasonNumber: string;
    episodeNumber: number;
    platform: 'YOUTUBE' | 'OTT';
}

/**
 * 시청 기록 저장
 */
export async function saveViewingHistory(data: ViewingHistoryRequest): Promise<ApiResponse<void>> {
    // console.log('[API Request] saveViewingHistory Payload:', data);
    try {
        const response = await post<ApiResponse<void>>('/api/v1/users/me/histories', data);
        // console.log('[API Response] saveViewingHistory Result:', response);
        return response;
    } catch (error) {
        // console.error('[API Error] saveViewingHistory Failed:', error);
        throw error;
    }
}
