import ReactDOM from 'react-dom/client';
import NetflixOverlay from '@/components/NetflixOverlay';

import { observeUrlChange } from '@/utils/urlChangeDetector';
import { hasValidSession } from '@/utils/storage';

import { getPartyDetail } from '@/api/endpoints/party';

export default defineContentScript({
  // matches: 이 스크립트가 실행될 웹사이트 URL 패턴입니다.
  matches: [
    '*://localhost/*',
    '*://watchwithwithy.vercel.app/*',
    'https://3.36.95.236.nip.io/*'
  ],
  cssInjectionMode: 'ui',

  async main(ctx) {
    // console.log('Widdy extension loaded (Isolated World) - Waiting Room');

    let ui: any = null;
    let isInitializing = false;

    // Waiting Room 여부 확인 함수
    const isWaitingRoom = () => window.location.pathname.includes('/waiting-room');

    // Extension Sync Function
    // 페이지의 localStorage에서 인증 정보를 읽어와 확장 프로그램과 동기화
    // Extension Sync Function
    // 페이지의 localStorage에서 인증 정보를 읽어와 확장 프로그램 스토리지에 직접 저장
    const syncExtensionData = async () => {
      try {
        const storageStr = localStorage.getItem('auth-storage');
        if (!storageStr) {
          // console.log('[WaitingRoom] No auth-storage found in localStorage');
          return;
        }

        const storage = JSON.parse(storageStr);
        const token = storage.state?.accessToken;
        const userId = storage.state?.user?.data?.userId;

        // URL에서 partyId 추출 (예: /waiting-room/123)
        const pathParts = window.location.pathname.split('/');
        const partyIdIndex = pathParts.indexOf('waiting-room') + 1;
        const rawPartyId = pathParts[partyIdIndex];
        const partyId = rawPartyId && !isNaN(parseInt(rawPartyId)) ? parseInt(rawPartyId) : null;

        if (token && userId) {
          const currentDocs = await chrome.storage.local.get(['authToken', 'partyId', 'userId']);

          const isPartyChanged = currentDocs.partyId !== partyId;
          const isUserChanged = currentDocs.userId !== userId;
          const isTokenChanged = currentDocs.authToken !== token;

          // 데이터가 변경된 경우에만 업데이트 (무한 루프 방지)
          if (isPartyChanged || isUserChanged || isTokenChanged) {
            // console.log('[WaitingRoom] 🔄 Syncing extension data directly to storage...', { partyId, userId });

            // 파티가 변경되었으면 채팅 기록 삭제
            if (isPartyChanged) {
              // console.log('[WaitingRoom] Party changed, clearing chat history.');
              await chrome.storage.local.remove('chat_history');
            }

            await chrome.storage.local.set({
              authToken: token,
              partyId: partyId,
              userId: userId,
              lastSynced: new Date().toISOString()
            });
            // console.log('[WaitingRoom] Storage updated successfully.');
          } else {
            // console.log('[WaitingRoom] Storage is already up to date. Skipping sync.');
          }
        } else {
          // console.log('[WaitingRoom] Missing required auth data for sync', { token: !!token, userId: !!userId });
        }
      } catch (e) {
        // console.error('[WaitingRoom] Failed to auto-sync extension data', e);
      }
    };

    // Layout adjustment function for Waiting Room
    // 넷플릭스처럼 오른쪽 여백을 만들어줌
    const adjustLayout = (expanded: boolean) => {
      if (!isWaitingRoom()) return;

      const sidebarWidth = '380px';
      const targets = [
        document.body,
        document.querySelector('#root'), // React root
        document.querySelector('#__next'), // Next.js root (if applicable)
        document.querySelector('main')
      ].filter(Boolean) as HTMLElement[];

      if (expanded) {
        targets.forEach(el => {
          el.style.width = `calc(100% - ${sidebarWidth})`;
          el.style.transition = 'width 0.3s ease-in-out';
        });
      } else {
        targets.forEach(el => {
          el.style.width = '';
          el.style.transition = 'width 0.3s ease-in-out';
        });
      }

      // 리사이즈 이벤트 트리거
      setTimeout(() => {
        window.dispatchEvent(new Event('resize'));
      }, 300);
    };

    const initUI = async () => {
      if (ui) return;

      // [Debug] Start Init
      // console.log('[WaitingRoom] initUI started. Checking session...');

      // [Race Condition Fix]
      // 1. 잠금(isInitializing) 없이 초기 검사 수행

      // 세션 데이터 확인
      const isValid = await hasValidSession();
      if (!isValid) {
        // console.log('[WaitingRoom] ⏳ Waiting for valid session data...');
        return;
      }

      // 2. 마운트를 위해 잠금 시작
      if (isInitializing) {
        // console.log('[WaitingRoom] Initialization locked (already initializing).');
        return;
      }
      isInitializing = true;

      try {
        if (ui) return; // 이중 체크

        const config = await getStoredConfig();
        // console.log('[WaitingRoom] Session Valid. Config:', config);

        // [New] Guest isMovable logic
        const pathParts = window.location.pathname.split('/');
        const partyIdIndex = pathParts.indexOf('waiting-room') + 1;
        const rawPartyId = pathParts[partyIdIndex];
        const partyIdFromUrl = rawPartyId && !isNaN(parseInt(rawPartyId)) ? parseInt(rawPartyId) : null;

        if (partyIdFromUrl) {
          const storage = await chrome.storage.local.get('userRole');
          console.log('[WaitingRoom] Checked UserRole:', storage.userRole);

          // Host가 아니면 (Guest)
          if (storage.userRole !== 'Host') {
            try {
              const response = await getPartyDetail(partyIdFromUrl);
              // isActive가 false면 true (이동 가능), true면 false (이동 불가/시작됨)
              const isMovable = !response.data.isActive;
              await chrome.storage.local.set({ isMovable });
              // console.log('[WaitingRoom] Guest isMovable set to:', isMovable);
            } catch (e) {
              // console.error('[WaitingRoom] Failed to set isMovable:', e);
            }
          } else {
            // console.log('[WaitingRoom] User is Host, skipping isMovable check.');
          }
        }

        // console.log('[WaitingRoom] Creating Shadow Root UI...');

        ui = await createShadowRootUi(ctx, {
          name: 'widdy-waiting-room-overlay',
          position: 'inline',
          anchor: 'body',
          append: 'last',
          onMount: (container) => {
            // console.log('[WaitingRoom] onMount triggered.');
            const app = document.createElement('div');
            container.append(app);
            const root = ReactDOM.createRoot(app);
            root.render(
              <>
                {/* Waiting Room에서는 PageBlocker가 필요 없을 수도 있지만, 
                                    Netflix 스타일을 그대로 가져오려면 유지하거나, 
                                    필요에 따라 prop으로 제어할 수 있습니다. 
                                    일단은 포함시킵니다. */}
                <NetflixOverlay
                  isNetflix={true} // 스타일 재사용을 위해 true로 설정
                  onToggle={adjustLayout}
                  redirectMode="NEW_TAB"
                />
              </>
            );
            return root;
          },
          onRemove: (root) => {
            root?.unmount();
            document.body.style.width = ''; // cleanup
          },
        });
        ui.mount();
        // console.log('[WaitingRoom] UI Mounted successfully.');

        // 초기 레이아웃 조정 (기본 열림 상태 가정)
        // NetflixOverlay가 기본적으로 open 상태라면 여기서도 맞춰줘야 함.
        // NetflixOverlay 내부 state가 true로 시작하므로 여기서도 바로 적용.
        adjustLayout(true);

      } catch (e) {
        // console.error('[WaitingRoom] UI Init Failed', e);
      } finally {
        isInitializing = false;
      }
    };

    const cleanupUI = () => {
      if (ui) {
        // console.log('[WaitingRoom] Removing UI...');
        ui.remove();
        ui = null;
        // 레이아웃 원복
        adjustLayout(false);
      }
    };

    // URL 변경 감지
    const stopObserving = observeUrlChange({
      matcher: (url) => url.includes('/waiting-room'),
      onChange: (newUrl, oldUrl) => {
        // console.log('[WaitingRoom] 🎯 URL changed to/in waiting room:', oldUrl, '->', newUrl);

        // [New] URL 변경 시 동기화 시도 (initUI 내부에서 제거됨)
        syncExtensionData();
        initUI();
      }
    });

    const stopObservingNonWaitingRoom = observeUrlChange({
      matcher: (url) => !url.includes('/waiting-room'),
      onChange: async (newUrl) => {
        // console.log('[WaitingRoom] Left waiting room ->', newUrl);
        cleanupUI();

        // Check if Host
        const storage = await chrome.storage.local.get('userRole');
        if (storage.userRole === 'Host') {
          // console.log('[WaitingRoom] Host leaving, triggering cleanup cleanup...');
          chrome.runtime.sendMessage({ type: 'HOST_LEAVE_CLEANUP' });
        } else {
          // Waiting Room을 벗어나면 partyId 삭제 (게스트 인 경우)
          // console.log('[WaitingRoom] Guest leaving waiting room, triggering GUEST cleanup...');
          chrome.runtime.sendMessage({ type: 'GUEST_LEAVE_CLEANUP' });
        }
      }
    });

    // 탭 닫기/브라우저 종료 시 정리 (Host인 경우)
    window.addEventListener('beforeunload', () => {
      // 비동기 처리가 보장되지 않으므로 간단한 메시지 전송만 시도
      // 하지만 beforeunload에서 async/storage get은 불안정할 수 있음.
      // Role을 미리 가지고 있는 것이 좋음.
      // 여기서는 일단 시도.

      // Note: beforeunload에서 비동기 작업은 차단될 수 있음.
      // 최신 브라우저는 sendBeacon 등을 권장하지만, extension messaging은 일부 동작할 수 있음.
      // 확실하게 하려면 userRole을 component state나 변수로 가지고 있어야 함.
      // 그러나 main 함수 scope 변수로 접근 가능.

      // storage get is async, might not work in beforeunload.
      // Best effort cleanup.
      chrome.storage.local.get('userRole', (items) => {
        if (items.userRole === 'Host') {
          chrome.runtime.sendMessage({ type: 'HOST_LEAVE_CLEANUP' });
        }
      });
    });

    // 초기 로드 체크 제거됨 (URL 감지기에서 처리)


    // Storage Listener
    const handleStorageChange = (changes: any, areaName: string) => {
      if (areaName === 'local') {
        const relevantKeys = ['authToken', 'partyId', 'userId'];
        const hasChanges = relevantKeys.some(key => changes[key]);
        if (hasChanges) {
          console.log('[WaitingRoom] 📦 Storage changed, checking if UI can be initialized...');
          if (isWaitingRoom()) {
            initUI();
          }
        }
      }
    };

    chrome.storage.onChanged.addListener(handleStorageChange);

    // [New] Listen for messages from background (Warning Modal)
    const messageListener = (message: any, sender: any, sendResponse: any) => {
      if (message.type === 'SHOW_WARNING_MODAL') {
        // console.log('[WaitingRoom] Received Warning Modal:', message.payload.message);
        alert(message.payload.message);

        // 확인 누르면 홈으로 이동 (beforeunload 무시를 위해 백그라운드에 요청)
        chrome.runtime.sendMessage({
          type: 'REQUEST_FORCE_REDIRECT',
          payload: { url: 'https://watchwithwithy.vercel.app/home' }
        });
      }


    };
    chrome.runtime.onMessage.addListener(messageListener);

    // Listen for custom event from page
    window.addEventListener('WIDDY_OPEN_PARTY_TAB', handleOpenPartyTab as EventListener);

    return () => {
      stopObserving();
      stopObservingNonWaitingRoom();
      cleanupUI();
      chrome.storage.onChanged.removeListener(handleStorageChange);
      chrome.runtime.onMessage.removeListener(messageListener);
      window.removeEventListener('WIDDY_OPEN_PARTY_TAB', handleOpenPartyTab as EventListener);
    };
  },
});

// Custom Event listener handler
const handleOpenPartyTab = (event: CustomEvent<{ url: string }>) => {
  const url = event.detail?.url;
  if (url) {
    // console.log('[WaitingRoom] 🚀 Received WIDDY_OPEN_PARTY_TAB event', url);
    console.log('[WaitingRoom] 🚀 Sending OPEN_TAB via WIDDY_OPEN_PARTY_TAB event (Default: Reuse Tab)', url);
    chrome.runtime.sendMessage({ type: 'OPEN_TAB', payload: { url, forceNewTab: false } });
  }
};
