/**
 * Chat Message Types
 * 
 * 채팅 메시지 송수신을 위한 타입 정의
 */

/**
 * 메시지 타입
 */
export type MessageType = 'TEXT' | 'EMOJI' | 'TALK';

/**
 * 채팅 메시지 전송 요청 (Client -> Server)
 * 
 * Destination: /pub/chat/message
 */
export interface ChatMessageRequest {
    /** 채팅방(파티) ID */
    partyId: number;
    /** 보낸 유저 ID */
    userId: number;
    /** 채팅 내용 */
    content: string;
    /** 메시지 타입 (TEXT, EMOJI, TALK) */
    type: MessageType;
}

/**
 * 채팅 메시지 응답 (Server -> Client)
 * 
 * Subscription: /sub/chat/room/{partyId}
 * 
 * API 응답 예시:
 * {
 *   "id": 505,
 *   "partyId": 1,
 *   "userId": 101,
 *   "nickname": "영주",
 *   "content": "안녕하세요! 영화 시작하나요?",
 *   "type": "TEXT",
 *   "isSpoiler": false,
 *   "isProfanity": false,
 *   "createdAt": "2024-05-20T14:30:00"
 * }
 */
export interface ChatMessageResponse {
    /** 채팅 로그 ID */
    id: number;
    /** 채팅방(파티) ID */
    partyId: number;
    /** 보낸 유저 ID */
    userId: number;
    /** 보낸 유저 닉네임 */
    nickname: string;
    /** 채팅 내용 (필터링 후 텍스트) */
    content: string;
    /** 메시지 타입 */
    type: MessageType;
    /** 스포일러 포함 여부 */
    isSpoiler: boolean;
    /** 비속어(공격성) 포함 여부 */
    isProfanity: boolean;
    /** 전송 시각 (ISO 8601 형식) */
    createdAt: string;
    /** 메시지 삭제 여부 */
    isDeleted?: boolean;
}
