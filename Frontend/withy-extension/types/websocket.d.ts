/**
 * WebSocket 관련 타입 정의
 */

/**
 * 웹소켓 연결 상태
 */
export enum ConnectionStatus {
  DISCONNECTED = 'DISCONNECTED',
  CONNECTING = 'CONNECTING',
  CONNECTED = 'CONNECTED',
  ERROR = 'ERROR',
}

/**
 * 핸드셰이크 응답 데이터
 */
export interface HandshakeResponse {
  /** 파티 ID */
  partyId: number;
  /** 현재 재생 위치 (초 단위) */
  currentPosition: number;
  /** 재생 상태 (playing, paused 등) */
  playbackState: 'playing' | 'paused';
  /** 마지막 업데이트 시간 */
  lastUpdated: string;
  /** 추가 메타데이터 */
  [key: string]: any;
}

/**
 * 핸드셰이크 요청 데이터 (필요시 디바이스 정보 전송)
 */
export interface HandshakeRequest {
  /** 디바이스 타입 */
  deviceType?: string;
  /** 브라우저 정보 */
  browser?: string;
  /** 추가 정보 */
  [key: string]: any;
}
