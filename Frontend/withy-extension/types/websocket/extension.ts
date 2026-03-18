export type ExtensionMessageType = 'USER_BANNED' | 'USER_MUTED' | 'PARTICIPANT_STATUS_UPDATE' | 'PARTY_DELETED' | 'PARTY_ENDED';

export interface ExtensionMessage {
    type: ExtensionMessageType;
    targetUserId?: number;
    partyId?: number;
    role?: 'HOST' | 'MANAGER' | 'GUEST';
    status?: 'JOINED' | 'BANNED' | 'MUTED' | 'ACTIVE';
    timestamp?: string;
    serverTime?: number;
    initialState?: {
        isPlaying: boolean;
        currentPosition: number;
        lastCommand: string;
        partyUrl: string;
    };
}

export interface ExtensionServiceCallback {
    onUserBanned: (data: ExtensionMessage) => void;
    onUserMuted: (data: ExtensionMessage) => void;
    onParticipantStatusUpdate: (data: ExtensionMessage) => void;
    onPartyActive?: (data: ExtensionMessage) => void;
    onPartyDeleted?: (data: ExtensionMessage) => void;
    onPartyEnded?: (data: ExtensionMessage) => void;
}
