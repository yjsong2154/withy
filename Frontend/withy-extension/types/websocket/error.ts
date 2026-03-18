/**
 * WebSocket Error Types
 * 
 * 에러 응답 관련 타입 정의
 */

/**
 * WebSocket 에러 응답
 * 
 * Subscription: /user/queue/errors
 * 
 * 공격성 메시지나 시스템 오류 발생 시 해당 유저에게만 전달
 * 예시: "비속어가 포함되어 전송할 수 없습니다."
 */
export interface WebSocketError {
    /** 에러 메시지 */
    message: string;
    /** 에러 발생 시각 */
    timestamp?: string;
    /** 에러 코드 */
    code?: string;
    /** 추가 정보 */
    [key: string]: any;
}
