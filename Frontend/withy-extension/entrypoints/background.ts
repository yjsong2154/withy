import { BackgroundWebSocketManager } from '@/lib/websocket/BackgroundWebSocketManager';

export default defineBackground(() => {
  // console.log('🚀 [Background] Background script started', { id: browser.runtime.id });

  const preventDuplicateTabs = async () => {
    try {
      const tabs = await chrome.tabs.query({});
      const targetDomain = 'watchwithwithy.vercel.app';
      const targetTabs = tabs.filter(t => t.url && t.url.includes(targetDomain));

      if (targetTabs.length > 1) {
        // ID 기준으로 정렬 (작은 ID가 먼저 생성된 탭)
        targetTabs.sort((a, b) => (a.id || 0) - (b.id || 0));

        // 마지막 탭(새 탭)을 제외한 나머지 탭 닫기 (오래된 탭 닫기)
        const tabsToRemove = targetTabs.slice(0, targetTabs.length - 1).map(t => t.id).filter((id): id is number => id !== undefined);

        if (tabsToRemove.length > 0) {
          // console.log(`🛡️ [Background] Closing old duplicate tabs for ${targetDomain}:`, tabsToRemove);
          await chrome.tabs.remove(tabsToRemove);
        }
      }
    } catch (error) {
      // console.error('❌ [Background] Error checking for duplicate tabs:', error);
    }
  };

  // Initial check on startup
  preventDuplicateTabs();

  let wsManager: BackgroundWebSocketManager | null = null;
  let isServiceActive = false;

  const startService = async () => {
    if (isServiceActive) return;

    // Race condition prevention: Set flag BEFORE async operation
    isServiceActive = true;

    // console.log('🏭 [Background] Starting Extension Service (Party ID found)...');
    wsManager = new BackgroundWebSocketManager();

    try {
      await wsManager.autoConnect({
        deviceType: 'chrome-extension',
        browser: 'Chrome'
      });
      // console.log('✅ [Background] Service Started & WebSocket Connected');
    } catch (error) {
      console.error('❌ [Background] Failed to start service:', error);
      // Reset flag if connection fails so we can try again later
      isServiceActive = false;
      if (wsManager) {
        wsManager.destroy();
        wsManager = null;
      }
    }
  };

  const stopService = () => {
    if (!isServiceActive) return;

    // console.log('🛑 [Background] Stopping Extension Service (Party ID removed)...');
    if (wsManager) {
      wsManager.destroy(); // 리소스 정리 호출
      wsManager = null;
    }
    isServiceActive = false;
    // console.log('✅ [Background] Service Stopped');
  };

  // 1. Check storage on load
  chrome.storage.local.get(['partyId'], (items) => {
    if (items.partyId) {
      startService();
    } else {
      // console.log('💤 [Background] No Party ID found. Service standing by.');
    }
  });

  // 2. Listen for storage changes
  chrome.storage.onChanged.addListener((changes, namespace) => {
    if (namespace === 'local' && changes.partyId) {
      const { newValue, oldValue } = changes.partyId;
      // console.log(`📦 [Background] Storage changed: partyId ${oldValue} -> ${newValue}`);

      if (newValue) {
        startService();
      } else {
        stopService();
      }
    }
  });

  // 0. Browser Startup Cleanup
  chrome.runtime.onStartup.addListener(() => {
    // console.log('🧹 [Background] Browser started, clearing all extension storage...');
    chrome.storage.local.clear();
  });

  let isCreatingTab = false;

  // 3. Tab Open Listener (Always active to support joining flows, or restrict?)
  // User said "features shouldn't work", but this might block the ability to *start* the party flow if the extension calls this.
  // However, usually the frontend (React) calls this. 
  // Safety: If no partyId, we probably shouldn't be opening random tabs via extension? 
  // But this is usually safe to keep always on as it's just a helper.
  chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
    // [New] Guest Leave Cleanup
    if (message.type === 'GUEST_LEAVE_CLEANUP') {
      // console.log('🧹 [Background] Guest leaving waiting room. Cleaning up...');

      chrome.storage.local.get(['activePartyTabId'], (items) => {
        const tabId = items.activePartyTabId as number;
        if (tabId) {
          // console.log(`[Background] Closing active party tab: ${tabId}`);
          chrome.tabs.remove(tabId, () => {
            if (chrome.runtime.lastError) {
              // Ignore
            }
          });
        }
      });

      // Clear all party related data
      chrome.storage.local.remove(['partyId', 'activePartyTabId', 'isMovable', 'userRole', 'chatLogs', 'authToken'], () => {
        sendResponse({ success: true });
      });

      stopService();
      return true;
    }

    // [New] Host Leave Cleanup
    if (message.type === 'HOST_LEAVE_CLEANUP') {
      // console.log('🧹 [Background] Host leaving waiting room. Cleaning up...');

      chrome.storage.local.get(['activePartyTabId'], (items) => {
        const tabId = items.activePartyTabId as number;
        if (tabId) {
          // console.log(`[Background] Closing active party tab: ${tabId}`);
          chrome.tabs.remove(tabId, () => {
            // Ignore error if tab doesn't exist
            if (chrome.runtime.lastError) {
              // console.log('[Background] Tab closure error (maybe already closed):', chrome.runtime.lastError);
            }
          });
        }
      });

      // Clear all party related data
      // console.log('[Background] Clearing party storage data...');
      chrome.storage.local.remove(['partyId', 'activePartyTabId', 'chatLogs', 'authToken', 'userId'], () => {
        // console.log('[Background] Storage cleared.');
        sendResponse({ success: true });
      });

      // Stop service if running
      stopService();

      return true; // Keep channel open for async response
    }

    // [New] Leave Party (User initiated from Chat)
    if (message.type === 'LEAVE_PARTY') {
      // console.log('👋 [Background] User requested to LEAVE PARTY.');

      // 1. Waiting Room 탭을 찾아 /home으로 리다이렉트
      chrome.tabs.query({}, (tabs) => {
        const waitingRoomTab = tabs.find(t => t.url && t.url.includes('/waiting-room'));
        if (waitingRoomTab && waitingRoomTab.id) {
          // console.log('[Background] Executing redirect script on waiting room tab:', waitingRoomTab.id);
          chrome.scripting.executeScript({
            target: { tabId: waitingRoomTab.id },
            world: 'MAIN',
            func: () => {
              window.onbeforeunload = null;
              window.location.href = 'https://watchwithwithy.vercel.app/home';
            }
          }).catch(err => console.error('[Background] Failed to execute redirect script:', err));
        }
      });

      // 2. 활성 파티 탭 닫기 (현재 탭일 수 있음)
      chrome.storage.local.get(['activePartyTabId'], (items) => {
        const tabId = items.activePartyTabId as number;
        if (tabId) {
          // console.log(`[Background] Closing active party tab: ${tabId}`);
          chrome.tabs.remove(tabId, () => {
            if (chrome.runtime.lastError) { /* ignore */ }
          });
        }
      });

      // 3. 스토리지 초기화
      // console.log('[Background] Clearing storage.');
      chrome.storage.local.remove(['partyId', 'activePartyTabId', 'isMovable', 'userRole', 'chatLogs', 'authToken'], () => {
        sendResponse({ success: true });
      });

      if (wsManager) {
        wsManager.destroy(); // wsManager Cleanup
        wsManager = null;
      }
      isServiceActive = false;

      return true;
    }

    if (message.type === 'OPEN_TAB') {
      const { url, forceNewTab } = message.payload;
      // console.log('🚀 [Background] OPEN_TAB request:', url, 'forceNewTab:', forceNewTab);

      if (isCreatingTab) {
        // console.log('🔒 [Background] Tab creation in progress, ignoring request.');
        sendResponse({ success: false, message: 'Tab creation in progress' });
        return true;
      }

      // [New Logic] Reuse existing tab if forceNewTab is false (default)
      if (!forceNewTab) {
        chrome.tabs.query({}, (tabs) => {
          // 정확히 일치하는 URL을 가진 탭 찾기
          const existingTab = tabs.find(t => t.url === url);

          if (existingTab && existingTab.id && existingTab.windowId) {
            // console.log('♻️ [Background] Found existing tab, focusing:', existingTab.id);

            // 1. 윈도우 포커스
            chrome.windows.update(existingTab.windowId, { focused: true });

            // 2. 탭 활성화
            chrome.tabs.update(existingTab.id, { active: true });

            // 3. activePartyTabId 업데이트 (혹시 다를 경우를 대비)
            chrome.storage.local.set({ activePartyTabId: existingTab.id });

            sendResponse({ success: true, tabId: existingTab.id, reused: true });
            return;
          }

          // 일치하는 탭이 없으면 새 탭 생성 로직으로 진행
          createNewTab(url, sendResponse);
        });
        return true; // 비동기 응답
      }

      // forceNewTab === true, 무조건 새 탭 생성
      createNewTab(url, sendResponse);
      return true;
    }

    // Helper function for creating tabs
    function createNewTab(url: string, sendResponse: (response: any) => void) {
      isCreatingTab = true;
      // Safety timeout in case callback never fires
      setTimeout(() => {
        if (isCreatingTab) isCreatingTab = false;
      }, 2000);

      // Always create new tab
      // console.log('✨ [Background] Creating new tab (Force or Not Found).');
      chrome.tabs.create({ url }, (tab) => {
        // console.log('✅ [Background] Tab created:', tab.id);
        isCreatingTab = false;

        if (tab.id) {
          // Save active party tab ID
          chrome.storage.local.set({ activePartyTabId: tab.id });
          sendResponse({ success: true, tabId: tab.id });
        } else {
          sendResponse({ success: false, message: 'Tab created but no ID' });
        }
      });
    }
    if (message.type === 'GET_CURRENT_TAB_ID') {
      // console.log('[Background] GET_CURRENT_TAB_ID received from:', sender.tab?.id);
      const tabId = sender.tab?.id;
      sendResponse({
        type: 'GET_CURRENT_TAB_ID_RESPONSE',
        payload: { tabId }
      });
      return true;
    }

    if (message.type === 'REQUEST_FORCE_REDIRECT') {
      if (sender.tab && sender.tab.id) {
        console.log('[Background] Received REQUEST_FORCE_REDIRECT from:', sender.tab.id);
        chrome.scripting.executeScript({
          target: { tabId: sender.tab.id },
          world: 'MAIN',
          func: (url) => {
            window.onbeforeunload = null;
            window.location.href = url;
          },
          args: [message.payload.url]
        }).catch(err => console.error('[Background] Failed to execute force redirect:', err));
      }
      return true;
    }
  });

  // 4. Tab Update Listener (Only works when Service is Active)
  chrome.tabs.onUpdated.addListener((tabId, changeInfo, tab) => {
    // Only proceed if service is active and wsManager exists
    if (!isServiceActive || !wsManager) return;

    if (changeInfo.status === 'complete' && tab.url) {
      const isYouTubeWatch = tab.url.includes('youtube.com/watch');
      const isNetflixWatch = tab.url.includes('netflix.com/watch');

      if (isYouTubeWatch || isNetflixWatch) {
        chrome.storage.local.get(['userRole', 'activePartyTabId'], (result) => {
          const role = result.userRole;
          const activePartyTabId = result.activePartyTabId;

          // Host이고 activePartyTabId가 존재할 때만 콘텐츠 변경 전송
          if ((role === 'Host' || role === 'HOST') && activePartyTabId) {
            // console.log('👑 [Background] Host entered video page:', tab.url);
            if (tab.url && wsManager) {
              wsManager.sendChangeContent(tab.url);
            }
          }
        });
      }
    }
  });

  // 5. Duplicate Tab Prevention Listener
  chrome.tabs.onUpdated.addListener((tabId, changeInfo, tab) => {
    if (changeInfo.status === 'complete' && tab.url && tab.url.includes('watchwithwithy.vercel.app')) {
      preventDuplicateTabs();
    }
  });
});
