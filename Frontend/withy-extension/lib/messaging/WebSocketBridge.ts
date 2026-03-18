/**
 * WebSocket Bridge
 * 
 * 컴포넌트에서 백그라운드 WebSocket과 통신하기 위한 브릿지 클래스
 * chrome.runtime.sendMessage를 사용하여 백그라운드와 메시지를 주고받습니다.
 */

import type {
  ExtensionMessage,
  WSConnectRequestMessage,
  WSDisconnectRequestMessage,
  WSChatSendMessage,
  WSVideoSendMessage,
  WSHandshakeSendMessage,
  WSExtensionSendMessage,
  WSStatusUpdateMessage,
  WSChatReceivedMessage,
  WSVideoReceivedMessage,
  WSHandshakeReceivedMessage,
  WSExtensionReceivedMessage,
} from '@/types/messages';

type MessageHandler<T extends ExtensionMessage> = (message: T) => void;

export class WebSocketBridge {
  private listeners: Map<string, Set<MessageHandler<any>>> = new Map();
  private messageListener: ((message: ExtensionMessage) => void) | null = null;

  constructor() {
    // console.log('🌉 [WebSocketBridge] 초기화 중...');
    this.setupMessageListener();
    // console.log('✅ [WebSocketBridge] 초기화 완료');
  }

  /**
   * Chrome Runtime 메시지 리스너 설정
   */
  private setupMessageListener(): void {
    // console.log('🎧 [WebSocketBridge] 메시지 리스너 설정 중...');
    this.messageListener = (message: ExtensionMessage) => {
      // console.log('📨 [WebSocketBridge] 메시지 수신:', message.type);

      const handlers = this.listeners.get(message.type);
      if (handlers) {
        handlers.forEach(handler => handler(message));
      }
    };

    chrome.runtime.onMessage.addListener(this.messageListener);
    // console.log('✅ [WebSocketBridge] 메시지 리스너 등록 완료');
  }

  /**
   * 메시지 리스너 등록
   */
  on<T extends ExtensionMessage>(
    messageType: T['type'],
    handler: MessageHandler<T>
  ): () => void {
    if (!this.listeners.has(messageType)) {
      this.listeners.set(messageType, new Set());
    }

    this.listeners.get(messageType)!.add(handler);

    // 리스너 제거 함수 반환
    return () => {
      const handlers = this.listeners.get(messageType);
      if (handlers) {
        handlers.delete(handler);
      }
    };
  }

  /**
   * 메시지 리스너 제거
   */
  off<T extends ExtensionMessage>(
    messageType: T['type'],
    handler: MessageHandler<T>
  ): void {
    const handlers = this.listeners.get(messageType);
    if (handlers) {
      handlers.delete(handler);
    }
  }

  /**
   * WebSocket 연결 요청
   */
  async requestConnect(handshakeData?: { deviceType?: string; browser?: string }): Promise<boolean> {
    // console.log('🔌 [WebSocketBridge] 연결 요청 전송:', handshakeData);
    const message: WSConnectRequestMessage = {
      type: 'WS_CONNECT_REQUEST',
      payload: handshakeData ? { handshakeData } : undefined,
    };

    try {
      // console.log('📤 [WebSocketBridge] chrome.runtime.sendMessage 호출...');
      const response = await chrome.runtime.sendMessage(message);
      // console.log('📥 [WebSocketBridge] 연결 응답 수신:', response);
      return response.payload.success;
    } catch (error) {
      // console.error('❌ [WebSocketBridge] 연결 요청 실패:', error);
      return false;
    }
  }

  /**
   * WebSocket 연결 해제 요청
   */
  async requestDisconnect(): Promise<void> {
    const message: WSDisconnectRequestMessage = {
      type: 'WS_DISCONNECT_REQUEST',
    };

    try {
      await chrome.runtime.sendMessage(message);
    } catch (error) {
      // console.error('❌ 연결 해제 요청 실패:', error);
    }
  }

  /**
   * 채팅 메시지 전송
   */
  async sendChatMessage(content: string, messageType: 'CHAT' | 'SYSTEM' = 'CHAT'): Promise<boolean> {
    const message: WSChatSendMessage = {
      type: 'WS_CHAT_SEND',
      payload: { content, messageType },
    };

    try {
      const response = await chrome.runtime.sendMessage(message);
      return response.success;
    } catch (error) {
      // console.error('❌ 채팅 메시지 전송 실패:', error);
      return false;
    }
  }

  /**
   * 비디오 메시지 전송
   */
  async sendVideoMessage(
    commandType: 'PLAY' | 'PAUSE' | 'SEEK' | 'CHANGE_CONTENT',
    currentPosition: number,
    isPlaying: boolean,
    partyUrl: string
  ): Promise<boolean> {
    const message: WSVideoSendMessage = {
      type: 'WS_VIDEO_SEND',
      payload: { commandType, currentPosition, isPlaying, partyUrl },
    };

    try {
      const response = await chrome.runtime.sendMessage(message);
      return response.success;
    } catch (error) {
      // console.error('❌ 비디오 메시지 전송 실패:', error);
      return false;
    }
  }

  /**
   * 핸드셰이크 메시지 전송
   */
  async sendHandshake(data?: { deviceType?: string; browser?: string }): Promise<boolean> {
    const message: WSHandshakeSendMessage = {
      type: 'WS_HANDSHAKE_SEND',
      payload: data,
    };

    try {
      const response = await chrome.runtime.sendMessage(message);
      return response.success;
    } catch (error) {
      // console.error('❌ 핸드셰이크 전송 실패:', error);
      return false;
    }
  }

  /**
   * 확장 메시지 전송
   */
  async sendExtensionMessage(
    commandType: 'PLAY' | 'PAUSE' | 'SEEK' | 'CHANGE_CONTENT',
    currentPosition: number,
    isPlaying: boolean,
    partyUrl: string
  ): Promise<boolean> {
    const message: WSExtensionSendMessage = {
      type: 'WS_EXTENSION_SEND',
      payload: { commandType, currentPosition, isPlaying, partyUrl },
    };

    try {
      const response = await chrome.runtime.sendMessage(message);
      return response.success;
    } catch (error) {
      // console.error('❌ 확장 메시지 전송 실패:', error);
      return false;
    }
  }

  /**
   * 채팅 기록 삭제 요청
   */
  async sendClearChatRequest(partyId?: number): Promise<boolean> {
    const message: any = {
      type: 'WS_CHAT_CLEAR_REQUEST',
      payload: { partyId }
    };
    try {
      const response = await chrome.runtime.sendMessage(message);
      return response.success;
    } catch (error) {
      // console.error('❌ 채팅 기록 삭제 요청 실패:', error);
      return false;
    }
  }

  /**
   * 연결 상태 업데이트 구독
   */
  onStatusUpdate(handler: (isConnected: boolean, error?: string) => void): () => void {
    return this.on<WSStatusUpdateMessage>('WS_STATUS_UPDATE', (message) => {
      handler(message.payload.isConnected, message.payload.error);
    });
  }

  /**
   * 채팅 메시지 수신 구독
   */
  onChatReceived(handler: MessageHandler<WSChatReceivedMessage>): () => void {
    return this.on<WSChatReceivedMessage>('WS_CHAT_RECEIVED', handler);
  }

  /**
   * 비디오 상태 수신 구독
   */
  onVideoReceived(handler: MessageHandler<WSVideoReceivedMessage>): () => void {
    return this.on<WSVideoReceivedMessage>('WS_VIDEO_RECEIVED', handler);
  }

  /**
   * 핸드셰이크 응답 수신 구독
   */
  onHandshakeReceived(handler: MessageHandler<WSHandshakeReceivedMessage>): () => void {
    return this.on<WSHandshakeReceivedMessage>('WS_HANDSHAKE_RECEIVED', handler);
  }

  /**
   * 확장 메시지 수신 구독
   */
  onExtensionReceived(handler: MessageHandler<WSExtensionReceivedMessage>): () => void {
    return this.on<WSExtensionReceivedMessage>('WS_EXTENSION_RECEIVED', handler);
  }

  /**
   * 리소스 정리
   */
  destroy(): void {
    if (this.messageListener) {
      chrome.runtime.onMessage.removeListener(this.messageListener);
      this.messageListener = null;
    }
    this.listeners.clear();
  }
}

// 싱글톤 인스턴스
export const wsBridge = new WebSocketBridge();
