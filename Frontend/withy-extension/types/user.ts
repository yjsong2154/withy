/**
 * User Profile Type Definitions
 */

export interface UserProfile {
    id: number;
    nickname: string | null;
    profileImageUrl: string | null;
    email: string | null;
    preferredLanguage: string | null;
    status: 'ONLINE' | 'OFFLINE' | null;
}

export interface BlockedUser {
    id: number;
    nickname: string;
    profileImageUrl: string | null;
}

export interface ApiResponse<T> {
    status: number;
    message: string;
    data: T;
}


export interface FriendRequestPayload {
    receiverId: number;
}

export interface Friend {
    userId: number;
    nickname: string;
    profileImageUrl: string | null;
    status: 'ONLINE' | 'OFFLINE';
}
