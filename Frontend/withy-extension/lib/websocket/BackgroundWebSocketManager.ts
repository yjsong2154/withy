/**
 * Background WebSocket Manager
 * 
 * 백그라운드 스크립트에서 실행되는 WebSocket 연결 관리자
 * 컴포넌트 생명주기와 독립적으로 WebSocket 연결을 유지합니다.
 */

import { WebSocketClient } from './WebSocketClient';
import type {
  ExtensionMessage,
  WSConnectRequestMessage,
  WSDisconnectRequestMessage,
  WSChatSendMessage,
  WSVideoSendMessage,
  WSHandshakeSendMessage,
  WSExtensionSendMessage,
  WSChatClearRequestMessage,
} from '@/types/messages';
import type { ChatMessageResponse } from '@/types/websocket/chat';
import type { HandshakeResponse } from '@/types/websocket/handshake';
import type { VideoStatePayload } from '@/types/websocket/video';
import type { ExtensionMessage as ExtensionEventMessage } from '@/types/websocket/extension';

export class BackgroundWebSocketManager {
  private wsClient: WebSocketClient;
  private isConnected = false;

  constructor() {
    // console.log('🏗️ [BackgroundWSManager] 생성자 호출');
    this.wsClient = new WebSocketClient();
    this.setupMessageListener();
    this.setupConnectionListener();
    this.setupStorageListener();
    // console.log('✅ [BackgroundWSManager] 초기화 완료');
  }

  /*
   * Chrome Storage 변경 리스너 설정
   * 인증 정보 변경 시 자동으로 재연결 시도
   */
  private setupStorageListener(): void {
    // console.log('📦 [BackgroundWSManager] Storage 리스너 설정 중...');

    this.storageListener = (changes, areaName) => {
      if (areaName !== 'local') return;

      const keys = ['authToken', 'partyId', 'userId'];
      const hasAuthChanges = keys.some(key => Object.prototype.hasOwnProperty.call(changes, key));

      if (hasAuthChanges) {
        // console.log('♻️ [BackgroundWSManager] 인증 정보 변경 감지');

        // 변경된 값 확인 (디버깅)
        // if (changes.authToken) console.log('   - AuthToken changed:', changes.authToken.newValue);
        // if (changes.partyId) console.log('   - PartyID changed:', changes.partyId.newValue);

        // 중요: partyId나 authToken이 삭제된 경우(로그아웃/강퇴)는 재연결하지 않음
        const isRemoval = (changes.partyId && !changes.partyId.newValue) ||
          (changes.authToken && !changes.authToken.newValue);

        // 연결 해제
        if (this.isConnected) {
          // console.log('   - 기존 연결 해제...');
          this.wsClient.disconnect();
        }

        if (isRemoval) {
          // console.log('🛑 [BackgroundWSManager] 인증 정보 삭제됨 - 재연결 안 함');
          return;
        }

        // 인증 정보가 갱신된 경우에만 재연결
        // 약간의 지연 후 재연결 (데이터 저장 완료 보장)
        setTimeout(() => {
          this.autoConnect({
            deviceType: 'chrome-extension',
            browser: 'Chrome'
          });
        }, 500);
      }
    };

    chrome.storage.onChanged.addListener(this.storageListener);
  }

  /**
   * Chrome Runtime 메시지 리스너 설정
   */
  /**
   * Chrome Runtime 메시지 리스너 설정
   */
  private setupMessageListener(): void {
    // console.log('🎧 [BackgroundWSManager] 메시지 리스너 설정 중...');

    this.messageListener = (message: ExtensionMessage, sender, sendResponse) => {
      // console.log('📨 [BackgroundWSManager] 메시지 수신:', message.type, message);

      switch (message.type) {
        case 'WS_CONNECT_REQUEST':
          this.handleConnectRequest(message as WSConnectRequestMessage, sendResponse);
          return true; // 비동기 응답을 위해 true 반환

        case 'WS_DISCONNECT_REQUEST':
          this.handleDisconnectRequest(message as WSDisconnectRequestMessage, sendResponse);
          return false;

        case 'WS_CHAT_SEND':
          this.handleChatSend(message as WSChatSendMessage, sendResponse);
          return false;

        case 'WS_VIDEO_SEND':
          this.handleVideoSend(message as WSVideoSendMessage, sendResponse);
          return false;

        case 'WS_HANDSHAKE_SEND':
          this.handleHandshakeSend(message as WSHandshakeSendMessage, sendResponse);
          return false;

        case 'WS_EXTENSION_SEND':
          this.handleExtensionSend(message as WSExtensionSendMessage, sendResponse);
          return false;

        case 'WS_CHAT_CLEAR_REQUEST':
          this.handleChatClearRequest(message as WSChatClearRequestMessage, sendResponse);
          return true; // 비동기 응답



        default:
          // console.warn('⚠️ 알 수 없는 메시지 타입:', message.type);
          return false;
      }
    };

    chrome.runtime.onMessage.addListener(this.messageListener);
  }

  /**
   * WebSocket 연결 상태 리스너 설정
   */
  private setupConnectionListener(): void {
    // console.log('🎧 [BackgroundWSManager] 연결 상태 리스너 설정 중...');
    this.wsClient.addConnectionListener((isConnected) => {
      // console.log('🔔 [BackgroundWSManager] 연결 상태 변경:', isConnected);
      this.isConnected = isConnected;
      this.broadcastStatusUpdate(isConnected);

      // 연결 성공 시, 현재 탭이 waiting-room이 아니라면 알림을 띄우거나 
      // 추가적인 동작을 수행할 수 있음 (옵션)
    });
  }

  /**
   * 연결 요청 처리
   */
  private async handleConnectRequest(
    message: WSConnectRequestMessage,
    sendResponse: (response: any) => void
  ): Promise<void> {
    try {
      // console.log('🔌 [BackgroundWSManager] WebSocket 연결 요청 처리 중...');

      // 이미 연결되어 있으면 성공 응답
      if (this.isConnected) {
        // console.log('✅ [BackgroundWSManager] 이미 연결되어 있음');
        sendResponse({ type: 'WS_CONNECT_RESPONSE', payload: { success: true } });
        return;
      }

      // console.log('🚀 [BackgroundWSManager] 새로운 WebSocket 연결 시작...');

      // WebSocket 연결
      await this.wsClient.connect();

      // 핸드셰이크 전송 (옵션)
      if (message.payload?.handshakeData) {
        this.wsClient.sendHandshake(message.payload.handshakeData);
      }

      // console.log('✅ [BackgroundWSManager] WebSocket 연결 성공');

      // 서비스 구독 설정 (중요: 연결 후 반드시 호출해야 함)
      this.setupServiceSubscriptions();

      sendResponse({ type: 'WS_CONNECT_RESPONSE', payload: { success: true } });

    } catch (error) {
      // console.error('❌ [BackgroundWSManager] WebSocket 연결 실패:', error);
      // console.error('❌ [BackgroundWSManager] 에러 스택:', error instanceof Error ? error.stack : 'No stack');
      sendResponse({
        type: 'WS_CONNECT_RESPONSE',
        payload: {
          success: false,
          error: error instanceof Error ? error.message : 'Unknown error'
        }
      });
    }
  }

  /**
   * 연결 해제 요청 처리
   */
  private handleDisconnectRequest(
    message: WSDisconnectRequestMessage,
    sendResponse: (response: any) => void
  ): void {
    // console.log('🔌 WebSocket 연결 해제 요청');
    this.wsClient.disconnect();
    sendResponse({ success: true });
  }

  /**
   * 채팅 메시지 전송 처리
   */
  private handleChatSend(
    message: WSChatSendMessage,
    sendResponse: (response: any) => void
  ): void {
    try {
      if (!this.isConnected) {
        throw new Error('WebSocket이 연결되어 있지 않습니다');
      }
      const chatService = this.wsClient.getChatService();
      // ChatService.sendMessage는 content만 받거나 (content, type) 받음
      chatService.sendMessage(message.payload.content);

      sendResponse({ success: true });
    } catch (error) {
      // console.error('❌ 채팅 메시지 전송 실패:', error);
      sendResponse({ success: false, error: error instanceof Error ? error.message : 'Unknown error' });
    }
  }

  /**
   * 비디오 메시지 전송 처리
   */
  private handleVideoSend(
    message: WSVideoSendMessage,
    sendResponse: (response: any) => void
  ): void {
    try {
      if (!this.isConnected) {
        throw new Error('WebSocket이 연결되어 있지 않습니다');
      }

      const videoService = this.wsClient.getVideoService();
      const { commandType, currentPosition, isPlaying, partyUrl } = message.payload;

      switch (commandType) {
        case 'PLAY':
          videoService.sendPlay(currentPosition, partyUrl);
          break;
        case 'PAUSE':
          videoService.sendPause(currentPosition, partyUrl);
          break;
        case 'SEEK':
          videoService.sendSeek(currentPosition, isPlaying, partyUrl);
          break;
        case 'CHANGE_CONTENT':
          videoService.sendChangeContent(partyUrl);
          break;
      }

      sendResponse({ success: true });
    } catch (error) {
      // console.error('❌ 비디오 메시지 전송 실패:', error);
      sendResponse({ success: false, error: error instanceof Error ? error.message : 'Unknown error' });
    }
  }

  /**
   * 핸드셰이크 메시지 전송 처리
   */
  private handleHandshakeSend(
    message: WSHandshakeSendMessage,
    sendResponse: (response: any) => void
  ): void {
    try {
      if (!this.isConnected) {
        throw new Error('WebSocket이 연결되어 있지 않습니다');
      }
      const handshakeService = this.wsClient.getHandshakeService();
      handshakeService.sendHandshake(message.payload);
      sendResponse({ success: true });
    } catch (error) {
      // console.error('❌ 핸드셰이크 전송 실패:', error);
      sendResponse({ success: false, error: error instanceof Error ? error.message : 'Unknown error' });
    }
  }

  /**
   * 확장 메시지 전송 처리
   */
  private handleExtensionSend(
    message: WSExtensionSendMessage,
    sendResponse: (response: any) => void
  ): void {
    try {
      if (!this.isConnected) {
        throw new Error('WebSocket이 연결되어 있지 않습니다');
      }
      // ExtensionService는 수신 전용이므로 VideoService를 사용
      const videoService = this.wsClient.getVideoService();
      const { commandType, currentPosition, isPlaying, partyUrl } = message.payload;

      switch (commandType) {
        case 'PLAY':
          videoService.sendPlay(currentPosition, partyUrl);
          break;
        case 'PAUSE':
          videoService.sendPause(currentPosition, partyUrl);
          break;
        case 'SEEK':
          videoService.sendSeek(currentPosition, isPlaying, partyUrl);
          break;
        case 'CHANGE_CONTENT':
          videoService.sendChangeContent(partyUrl);
          break;
      }

      sendResponse({ success: true });
    } catch (error) {
      // console.error('❌ 확장 메시지 전송 실패:', error);
      sendResponse({ success: false, error: error instanceof Error ? error.message : 'Unknown error' });
    }
  }

  /**
   * 연결 상태 업데이트 브로드캐스트
   */
  private broadcastStatusUpdate(isConnected: boolean): void {
    const message: ExtensionMessage = {
      type: 'WS_STATUS_UPDATE',
      payload: { isConnected }
    };

    // 모든 탭에 상태 업데이트 전송
    chrome.tabs.query({}, (tabs) => {
      tabs.forEach((tab) => {
        if (tab.id) {
          chrome.tabs.sendMessage(tab.id, message).catch(() => {
            // 탭이 메시지를 받을 수 없는 경우 무시 (예: 확장 프로그램이 주입되지 않은 페이지)
          });
        }
      });
    });

    // console.log('📡 연결 상태 브로드캐스트:', isConnected);
  }

  /**
   * 채팅 기록 삭제 요청 처리
   */
  private handleChatClearRequest(
    message: WSChatClearRequestMessage,
    sendResponse: (response: any) => void
  ): void {
    // console.log('🧹 [BackgroundWSManager] 채팅 기록 삭제 요청');
    chrome.storage.local.remove('chat_history', () => {
      // console.log('✅ [BackgroundWSManager] 채팅 기록 삭제 완료');
      sendResponse({ success: true });
    });
  }

  /**
   * WebSocket 서비스 구독 설정
   * 백그라운드에서 수신한 메시지를 모든 탭으로 전달
   */
  setupServiceSubscriptions(): void {
    // 채팅 메시지 수신
    this.wsClient.getChatService().subscribe((message: ChatMessageResponse) => {
      // 1. 저장소에 저장 (비동기)
      chrome.storage.local.get(['chat_history'], (result) => {
        const history = (result.chat_history as ChatMessageResponse[]) || [];

        // 중복 체크
        if (!history.some(msg => msg.id === message.id)) {
          history.push(message);
          // 최대 100개 저장
          if (history.length > 100) history.shift();
          chrome.storage.local.set({ chat_history: history });
        }
      });

      const extensionMessage: ExtensionMessage = {
        type: 'WS_CHAT_RECEIVED',
        payload: message
      };

      // [DEBUG] Spoiler Check
      // [DEBUG] Spoiler Check
      // if (message.isSpoiler) {
      //   console.log('🕵️ [Background] Broadcasting Spoiler Message:', {
      //     id: message.id,
      //     content: message.content,
      //     isSpoiler: message.isSpoiler
      //   });
      // }

      this.broadcastToAllTabs(extensionMessage);
    });

    // 비디오 상태 수신
    this.wsClient.getVideoService().subscribe(async (state: VideoStatePayload) => {
      // 1. CHANGE_CONTENT(새 탭 열기/URL 변경) 또는 SEEK(이동)인 경우 특별 처리
      if ((state.commandType === 'CHANGE_CONTENT' || state.commandType === 'SEEK') && state.partyUrl) {

        // 스토리지 조회
        const { activePartyTabId, isMovable } = (await chrome.storage.local.get(['activePartyTabId', 'isMovable'])) as { activePartyTabId?: number; isMovable?: boolean };

        // [DEBUG LOG]
        console.log(`[Background] ${state.commandType} received`, {
          partyUrl: state.partyUrl,
          activePartyTabId,
          isMovable
        });

        if (activePartyTabId) {
          // Case A: 이미 활성 탭이 있는 경우
          // console.log(`[Background] Active tab exists (${activePartyTabId}), sending ${state.commandType}.`);

          chrome.tabs.get(activePartyTabId, (tab) => {
            if (chrome.runtime.lastError || !tab) {
              // console.log('[Background] Active tab ID found but tab does not exist (closed?). Removing ID.');
              chrome.storage.local.remove('activePartyTabId'); // 잘못된 ID 삭제

              // 탭이 닫혀 있어서 ID를 지웠으므로, 여기서 바로 '새 탭 열기' 로직(Case B)으로 재진입 할 수도 있음.
              // 하지만 현재 구조상 return 하므로 이번 요청은 무시됨. 
              // 다음 요청부터는 ID가 없으므로 Case B로 가게 됨.
            } else {
              // console.log(`[Background] Sending ${state.commandType} to existing tab:`, activePartyTabId);
              const extensionMessage: ExtensionMessage = {
                type: 'WS_VIDEO_RECEIVED',
                payload: state
              };
              chrome.tabs.sendMessage(activePartyTabId, extensionMessage);
            }
          });
          return;
        }

        // Case B: 활성 탭이 없는 경우 -> isMovable 확인
        if (isMovable) {
          // console.log('[Background] No active tab & isMovable=TRUE. -> Opening new tab.');

          // 1. isMovable = false 로 변경 (일회성)
          await chrome.storage.local.set({ isMovable: false });

          // 2. 새 탭 생성
          chrome.tabs.create({ url: state.partyUrl }, (tab) => {
            if (tab.id) {
              // 3. activePartyTabId 저장
              chrome.storage.local.set({ activePartyTabId: tab.id });
              // console.log(`[Background] New party tab created: ${tab.id}. isMovable set to FALSE.`);

              // [NEW] 4. Waiting Room 탭 새로고침 (파티 상태 업데이트 반영을 위해)
              setTimeout(() => {
                chrome.tabs.query({}, (tabs) => {
                  const waitingRoomTab = tabs.find(t => t.url && t.url.includes('/waiting-room'));
                  if (waitingRoomTab && waitingRoomTab.id) {
                    // console.error(msg);('[Background] Reloading waiting room tab:', waitingRoomTab.id);
                    chrome.tabs.reload(waitingRoomTab.id);
                  }
                });
              }, 1000);
            }
          });
        } else {
          // console.log('[Background] No active tab & isMovable=FALSE. -> Ignoring request.');
        }

        return;
      }


      const extensionMessage: ExtensionMessage = {
        type: 'WS_VIDEO_RECEIVED',
        payload: state
      };
      this.broadcastToAllTabs(extensionMessage);
    });

    // 핸드셰이크 응답 수신
    this.wsClient.getHandshakeService().subscribe((response: HandshakeResponse) => {
      const extensionMessage: ExtensionMessage = {
        type: 'WS_HANDSHAKE_RECEIVED',
        payload: {
          commandType: response.playbackState === 'playing' ? 'PLAY' : 'PAUSE',
          currentPosition: response.currentPosition,
          isPlaying: response.playbackState === 'playing',
          partyUrl: '', // HandshakeResponse에 URL이 없으므로 빈 문자열
          timestamp: Date.now(),
        }
      };
      this.broadcastToAllTabs(extensionMessage);
    });

    // 확장 메시지 수신 (파티 관리 이벤트)
    this.wsClient.getExtensionService().subscribe({
      onUserBanned: (data: ExtensionEventMessage) => {
        // console.log('🚫 [BackgroundWSManager] 유저 차단 이벤트 수신 -> 브로드캐스트:', data);
        this.broadcastToAllTabs({
          type: 'WS_EXTENSION_RECEIVED',
          payload: data
        });
      },
      onUserMuted: (data: ExtensionEventMessage) => {
        // console.log('🔇 [BackgroundWSManager] 유저 뮤트 이벤트 수신 -> 브로드캐스트:', data);
        this.broadcastToAllTabs({
          type: 'WS_EXTENSION_RECEIVED',
          payload: data
        });
      },
      onParticipantStatusUpdate: (data: ExtensionEventMessage) => {
        // console.log('🔄 [BackgroundWSManager] 참여자 상태 업데이트 -> 브로드캐스트:', data);
        this.broadcastToAllTabs({
          type: 'WS_EXTENSION_RECEIVED',
          payload: data
        });
      },
      onPartyActive: (data: ExtensionEventMessage) => {
        // console.log('🎉 파티 활성화 브로드캐스트 처리:', data);
        // 호스트가 아닌 경우에만 처리 (GUEST)
        if (data.role !== 'HOST' && data.initialState?.partyUrl) {
          // console.log('🎬 [BackgroundWSManager] 게스트 자동 입장 처리 ->', data.initialState.partyUrl);

          const videoState: VideoStatePayload = {
            commandType: 'CHANGE_CONTENT',
            currentPosition: data.initialState.currentPosition || 0,
            isPlaying: data.initialState.isPlaying || false,
            partyUrl: data.initialState.partyUrl,
            timestamp: Date.now()
          };

          const extensionMessage: ExtensionMessage = {
            type: 'WS_VIDEO_RECEIVED',
            payload: videoState
          };
          this.broadcastToAllTabs(extensionMessage);
        }
      },
      onPartyDeleted: (data: ExtensionEventMessage) => {
        // console.log('🚨 [BackgroundWSManager] onPartyDeleted received. Full Data:', JSON.stringify(data, null, 2));
        // data.role은 'GUEST' 등이 올 수 있음. 본인이 Host면 이미 나갔으므로 상관없음.
        // Guest인 경우 cleanup 수행
        // console.log('🚨 [BackgroundWSManager] Triggering cleanup for Party Deleted...');
        this.handlePartyEndCleanup('호스트가 파티를 삭제하여 종료되었습니다.');
      },
      onPartyEnded: (data: ExtensionEventMessage) => {
        // console.log('🚨 [BackgroundWSManager] onPartyEnded received. Full Data:', JSON.stringify(data, null, 2));
        // console.log('🚨 [BackgroundWSManager] Triggering cleanup for Party Ended...');
        this.handlePartyEndCleanup('호스트 접속 종료로 파티가 끝났습니다.');
      }
    });
  }

  /**
   * 파티 종료 시 클린업 및 알림 처리
   * (Party Deleted / Party Ended)
   */
  private handlePartyEndCleanup(warningMessage: string): void {
    // console.log(`[Background] handlePartyEndCleanup START. message="${warningMessage}"`);

    // 1. 활성 파티 탭 닫기
    chrome.storage.local.get(['activePartyTabId', 'userRole'], (items) => {
      // console.log('[Background] Cleanup - Storage items:', items);

      // Host가 아닌 경우에만 알림/움직임 처리?
      // 보통 삭제/종료는 게스트에게 전파됨.
      // 여기서 role 체크를 추가할 수 있음.
      if (items.userRole === 'Host') {
        // console.log('[Background] User is HOST. Cleanup ignored (Host manages their own leave).');
        return;
      }

      const tabId = items.activePartyTabId as number;
      if (tabId) {
        // console.log(`[Background] Closing active party tab: ${tabId}`);
        chrome.tabs.remove(tabId, () => {
          if (chrome.runtime.lastError) {
            // console.log('[Background] Failed to close tab (maybe already closed):', chrome.runtime.lastError);
          } else {
            // console.log('[Background] Tab closed successfully.');
          }
        });
      } else {
        // console.log('[Background] No activePartyTabId found to close.');
      }
    });

    // 2. 스토리지 초기화
    // console.log('[Background] Clearing party-related storage data...');
    chrome.storage.local.remove(['partyId', 'activePartyTabId', 'isMovable', 'userRole', 'chatLogs', 'authToken'], () => {
      // console.log('[Background] Storage cleared.');
    });

    // 3. 대기실 등 탭에 경고 모달 전송 및 리다이렉트 유도
    const modalMessage: ExtensionMessage = {
      type: 'SHOW_WARNING_MODAL',
      payload: { message: warningMessage }
    };

    // console.log('[Background] Broadcasting SHOW_WARNING_MODAL to all tabs...');
    // 모든 탭에 브로드캐스트 (대기실이 받아서 처리함)
    this.broadcastToAllTabs(modalMessage);

    // 4. 서비스 종료
    // 약간의 딜레이 후 종료 (메시지 전송 보장)
    setTimeout(() => {
      // console.log('[Background] Destroying BackgroundWSManager instance...');
      this.destroy();
    }, 500);
  }

  /**
   * 모든 탭에 메시지 브로드캐스트
   */
  private broadcastToAllTabs(message: ExtensionMessage): void {
    chrome.tabs.query({}, (tabs) => {
      tabs.forEach((tab) => {
        if (tab.id) {
          chrome.tabs.sendMessage(tab.id, message).catch(() => {
            // 탭이 메시지를 받을 수 없는 경우 무시
          });
        }
      });
    });
  }

  /**
   * 자동 연결 시작 (선택적)
   */
  async autoConnect(handshakeData?: { deviceType?: string; browser?: string }): Promise<void> {
    try {
      // console.log('🔌 자동 WebSocket 연결 시작...');
      await this.wsClient.connect();

      if (handshakeData) {
        this.wsClient.sendHandshake(handshakeData);
      }

      // 서비스 구독 설정
      this.setupServiceSubscriptions();

      // console.log('✅ 자동 WebSocket 연결 완료');
    } catch (error) {
      // console.error('❌ 자동 WebSocket 연결 실패:', error);
    }
  }

  /**
   * 콘텐츠 변경 명령 전송 (Host용)
   * 백그라운드 스크립트에서 직접 호출
   */
  public sendChangeContent(partyUrl: string): void {
    try {
      if (!this.isConnected) {
        // console.warn('⚠️ [BackgroundWSManager] WebSocket이 연결되어 있지 않아 CHANGE_CONTENT를 보낼 수 없습니다.');
        return;
      }
      // console.log('🎬 [BackgroundWSManager] CHANGE_CONTENT 전송 ->', partyUrl);
      this.wsClient.getVideoService().sendChangeContent(partyUrl);
    } catch (error) {
      // console.error('❌ [BackgroundWSManager] CHANGE_CONTENT 전송 실패:', error);
    }
  }

  /**
   * 리소스 정리 및 연결 종료
   * 서비스가 중단되거나 재시작될 때 반드시 호출해야 함
   */
  public destroy(): void {
    // console.log('🛑 [BackgroundWSManager] 리소스 정리 중...');

    // 1. WebSocket 연결 해제
    if (this.wsClient) {
      this.wsClient.disconnect();
    }

    // 2. Chrome 메시지 리스너 제거
    if (this.messageListener) {
      chrome.runtime.onMessage.removeListener(this.messageListener);
      this.messageListener = null;
    }

    // 3. Storage 리스너 제거
    if (this.storageListener) {
      chrome.storage.onChanged.removeListener(this.storageListener);
      this.storageListener = null;
    }

    this.isConnected = false;
    // console.log('✅ [BackgroundWSManager] 리소스 정리 완료');
  }

  // 리스너 참조 보관용 변수
  private messageListener: ((message: ExtensionMessage, sender: chrome.runtime.MessageSender, sendResponse: (response: any) => void) => boolean | undefined) | null = null;
  private storageListener: ((changes: { [key: string]: chrome.storage.StorageChange }, areaName: string) => void) | null = null;
}
