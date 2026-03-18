/**
 * 파티 관련 타입 정의
 */

/**
 * 공통 API 응답 타입
 */
export interface ApiResponse<T> {
    status: number;
    message: string;
    data: T;
}

/**
 * 플랫폼 타입
 */
export type Platform = 'OTT' | 'NETFLIX' | 'YOUTUBE' | 'DISNEY_PLUS';

/**
 * 참여자 역할 타입
 */
export type ParticipantRole = 'HOST' | 'MANAGER' | 'GUEST';

/**
 * 참여자 상태 타입
 */
export type ParticipantStatus = 'JOINED' | 'LEFT' | 'KICKED' | 'BANNED';

/**
 * 참여자 정보 타입
 */
export interface Participant {
    userId: number;
    nickname: string;
    profileImage: string;
    role: ParticipantRole;
    status: ParticipantStatus;
}

/**
 * 파티 정보 수정 요청 타입
 * PUT /api/v1/parties/{partyId}
 */
export interface UpdatePartyRequest {
    title: string;
    maxParticipants: number;
    isPrivate: boolean;
    password?: string;
    contentId: string;
    contentTitle: string;
    platform: Platform;
}

/**
 * 파티 응답 타입
 */
export interface PartyResponse {
    partyId: number;
    title: string;
    maxParticipants: number;
    currentParticipants: number;
    isPrivate: boolean;
    contentId: string;
    contentTitle: string;
    platform: Platform;
    hostId: string;
    createdAt: string;
    updatedAt: string;
}

/**
 * 파티 상세 조회 응답 타입
 * GET /api/v1/parties/{partyId}
 */
export interface PartyDetailResponse {
    partyId: number;
    title: string;
    hostName: string;
    hostProfileImage: string;
    contentId: number;
    tmdbId: number;
    contentTitle: string;
    posterPath: string;
    backdropPath: string;
    platform: Platform;
    currentParticipants: number;
    maxParticipants: number;
    isActive: boolean;
    isPrivate: boolean;
    scheduledActiveTime: string;
    createdAt: string;
    startUrl: string;
    externalId: string;
}

/**
 * 파티 비밀번호 조회 응답 타입
 * GET /api/v1/parties/{partyId}/password
 */
export interface PartyPasswordResponse {
    password: string | null;
}
