/**
 * Video Sync Types
 * 
 * 서버와의 비디오 상태 동기화를 위한 타입 정의
 */

// 명령어 타입
export type VideoCommandType = 'PLAY' | 'PAUSE' | 'SEEK' | 'CHANGE_CONTENT';

// 서버와 주고받는 메시지 페이로드 (공통 구조)
export interface VideoStatePayload {
    commandType: VideoCommandType;
    currentPosition: number; // 초 단위 (Float)
    isPlaying: boolean;
    partyUrl: string;       // 현재 콘텐츠 URL
    timestamp: number;      // Unix Timestamp
}
