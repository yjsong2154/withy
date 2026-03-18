/**
 * Chrome Extension Message Types
 * 
 * 백그라운드 스크립트와 컨텐츠/팝업 간 통신을 위한 메시지 타입 정의
 */

// ============================================================================
// Base Message Types
// ============================================================================

export type MessageType =
    | 'WS_CONNECT_REQUEST'
    | 'WS_CONNECT_RESPONSE'
    | 'WS_DISCONNECT_REQUEST'
    | 'WS_STATUS_UPDATE'
    | 'WS_CHAT_SEND'
    | 'WS_CHAT_RECEIVED'
    | 'WS_CHAT_CLEAR_REQUEST' // 채팅 기록 삭제 요청
    | 'WS_VIDEO_SEND'
    | 'WS_VIDEO_RECEIVED'
    | 'WS_HANDSHAKE_SEND'
    | 'WS_HANDSHAKE_RECEIVED'
    | 'WS_EXTENSION_SEND'
    | 'WS_EXTENSION_RECEIVED'
    | 'GET_CURRENT_TAB_ID'
    | 'GET_CURRENT_TAB_ID_RESPONSE';

export interface BaseMessage {
    type: MessageType;
}

// ============================================================================
// Connection Management Messages
// ============================================================================

export interface WSConnectRequestMessage extends BaseMessage {
    type: 'WS_CONNECT_REQUEST';
    payload?: {
        handshakeData?: {
            deviceType?: string;
            browser?: string;
        };
    };
}

export interface WSConnectResponseMessage extends BaseMessage {
    type: 'WS_CONNECT_RESPONSE';
    payload: {
        success: boolean;
        error?: string;
    };
}

export interface WSDisconnectRequestMessage extends BaseMessage {
    type: 'WS_DISCONNECT_REQUEST';
}

export interface WSStatusUpdateMessage extends BaseMessage {
    type: 'WS_STATUS_UPDATE';
    payload: {
        isConnected: boolean;
        error?: string;
    };
}

// ============================================================================
// Chat Messages
// ============================================================================

export interface WSChatSendMessage extends BaseMessage {
    type: 'WS_CHAT_SEND';
    payload: {
        content: string;
        messageType?: 'CHAT' | 'SYSTEM';
    };
}

import type { ChatMessageResponse } from './websocket/chat';

export interface WSChatReceivedMessage extends BaseMessage {
    type: 'WS_CHAT_RECEIVED';
    payload: ChatMessageResponse;
}

export interface WSChatClearRequestMessage extends BaseMessage {
    type: 'WS_CHAT_CLEAR_REQUEST';
    payload: {
        partyId?: number; // 특정 파티의 채팅만 지우려면 추가 (현재는 전체 삭제로 구현)
    };
}

// ============================================================================
// Video Sync Messages
// ============================================================================

export interface WSVideoSendMessage extends BaseMessage {
    type: 'WS_VIDEO_SEND';
    payload: {
        commandType: 'PLAY' | 'PAUSE' | 'SEEK' | 'CHANGE_CONTENT';
        currentPosition: number;
        isPlaying: boolean;
        partyUrl: string;
    };
}

export interface WSVideoReceivedMessage extends BaseMessage {
    type: 'WS_VIDEO_RECEIVED';
    payload: {
        commandType: 'PLAY' | 'PAUSE' | 'SEEK' | 'CHANGE_CONTENT';
        currentPosition: number;
        isPlaying: boolean;
        partyUrl: string;
        timestamp: number;
    };
}

// ============================================================================
// Handshake Messages
// ============================================================================

export interface WSHandshakeSendMessage extends BaseMessage {
    type: 'WS_HANDSHAKE_SEND';
    payload?: {
        deviceType?: string;
        browser?: string;
    };
}

export interface WSHandshakeReceivedMessage extends BaseMessage {
    type: 'WS_HANDSHAKE_RECEIVED';
    payload: {
        commandType: 'PLAY' | 'PAUSE' | 'SEEK' | 'CHANGE_CONTENT';
        currentPosition: number;
        isPlaying: boolean;
        partyUrl: string;
        timestamp: number;
    };
}

// ============================================================================
// Extension Messages
// ============================================================================

export interface WSExtensionSendMessage extends BaseMessage {
    type: 'WS_EXTENSION_SEND';
    payload: {
        commandType: 'PLAY' | 'PAUSE' | 'SEEK' | 'CHANGE_CONTENT';
        currentPosition: number;
        isPlaying: boolean;
        partyUrl: string;
    };
}

export interface WSExtensionReceivedMessage extends BaseMessage {
    type: 'WS_EXTENSION_RECEIVED';
    payload: any; // Allow generic payload for extension events
}

// ============================================================================
// Union Type
// ============================================================================

export type ExtensionMessage =
    | WSConnectRequestMessage
    | WSConnectResponseMessage
    | WSDisconnectRequestMessage
    | WSStatusUpdateMessage
    | WSChatSendMessage
    | WSChatReceivedMessage
    | WSChatClearRequestMessage
    | WSVideoSendMessage
    | WSVideoReceivedMessage
    | WSHandshakeSendMessage
    | WSHandshakeReceivedMessage
    | WSExtensionSendMessage
    | WSExtensionReceivedMessage
    | {
        type: 'SHOW_WARNING_MODAL';
        payload: {
            message: string;
        };
    }
    | {
        type: 'WS_PARTY_ENDED';
    }
    | {
        type: 'GET_CURRENT_TAB_ID';
    }
    | {
        type: 'GET_CURRENT_TAB_ID_RESPONSE';
        payload: {
            tabId: number;
        };
    };
