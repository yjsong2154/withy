import ReactDOM from 'react-dom/client';
import { getPartyDetail, updateParty, getPartyPassword } from '@/api/endpoints/party';
import { getStoredPartyId } from '@/utils/storage';
import NetflixOverlay from '@/components/NetflixOverlay';

import { observeUrlChange } from '@/utils/urlChangeDetector';
import { hasValidSession } from '@/utils/storage';
import { saveViewingHistory } from '@/api/endpoints/user';
import { parseNetflix, MediaMetadata } from '@/utils/mediaMetadata';

export default defineContentScript({
    // matches: 이 스크립트가 실행될 웹사이트 URL 패턴입니다.
    // 여기서는 유튜브와 넷플릭스의 모든 페이지에서 실행되도록 설정했습니다.
    matches: ['*://*.netflix.com/*'],

    // cssInjectionMode: 'ui'는 스타일이 Shadow DOM 안에 주입되도록 하여 
    // 원래 웹사이트의 스타일과 충돌하지 않게 합니다.
    cssInjectionMode: 'ui',

    /**
     * Main entry point for the content script.
     * This function runs when the page loads on YouTube or Netflix.
     */
    async main(ctx) {
        // console.log('Widdy extension loaded (Isolated World) - Netflix');

        // 0. Active Party Tab Check
        try {
            // 1. Get Current Tab ID
            const response = await chrome.runtime.sendMessage({ type: 'GET_CURRENT_TAB_ID' });
            const currentTabId = response?.tabId;

            // 2. Get Active Party Tab ID
            const storage = await chrome.storage.local.get('activePartyTabId');
            const activePartyTabId = storage.activePartyTabId;

            // console.log(`[Netflix] Injection Check - Current: ${currentTabId}, Active: ${activePartyTabId}`);

            if (activePartyTabId && currentTabId && activePartyTabId !== currentTabId) {
                // console.log('[Netflix] This is not the active party tab. Skipping UI.');
                return;
            }
        } catch (e) {
            // console.error('⚠️ [Netflix] Failed to check tab ID:', e);
        }


        // Check if we are on Netflix
        const isNetflix = window.location.hostname.includes('netflix.com');
        let ui: any = null;
        let isInitializing = false;

        let hasPartyId = false;

        // Viewing History State
        let currentVideoMetadata: MediaMetadata | null = null;

        const reportViewingHistory = async () => {
            // console.log('[Netflix] Initiating reportViewingHistory');
            if (!currentVideoMetadata || !currentVideoMetadata.contentId) {
                // console.log('[Netflix] No metadata to reporting history. currentVideoMetadata:', currentVideoMetadata);
                return;
            }

            // console.log('[Netflix] Target Metadata:', currentVideoMetadata);
            // console.log('[Netflix] Calling saveViewingHistory...');

            try {
                await saveViewingHistory({
                    externalId: currentVideoMetadata.contentId,
                    videoDuration: 1000, // 더미 데이터
                    lastPosition: 500,  // 더미 데이터
                    playTimeSeconds: 500, // 더미 데이터
                    endedAt: new Date().toISOString(),
                    seasonNumber: '1', // 더미 데이터
                    episodeNumber: 1,  // 더미 데이터
                    platform: 'OTT'
                });
                // console.log('[Netflix] Viewing history saved successfully');
            } catch (error) {
                // console.error('[Netflix] Failed to save viewing history:', error);
            }
        };

        // 플레이어 제어 메시지 리스너 (팝업 -> Content Script -> Main World)
        chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
            // console.log('[Netflix-Isolated] 메시지 수신:', message);

            // Control messages should be allowed? 
            // If partyId is missing, maybe we shouldn't control? 
            // But if popup sends it, maybe it's fine. 
            // The popup shouldn't be active if no partyId though (usually).
            // For now, I'll leave this as is, as it reacts to explicit user/extension action.

            if (message.type === 'PLAYER_CONTROL') {
                const { action, value } = message;

                // Main World로 메시지 전달
                window.postMessage({
                    type: 'WIDDY_NETFLIX_CONTROL',
                    payload: { action, value }
                }, '*');

                sendResponse({ success: true, forwarded: true });
            }

            return true;
        });

        // Layout adjustment function for Netflix Sidebar
        const adjustLayout = (expanded: boolean) => {
            if (!isNetflix) return;
            const sidebarWidth = '380px';
            const targets = [
                document.body,
                document.querySelector('#appMountPoint'),
                document.querySelector('.nf-player-container'),
                document.querySelector('.AkiraPlayer'),
                document.querySelector('.sizing-wrapper')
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
            setTimeout(() => {
                window.dispatchEvent(new Event('resize'));
            }, 300);
        };


        const initUI = async () => {
            if (ui || isInitializing) return;
            isInitializing = true;

            try {
                // Additional check
                if (!hasPartyId) {
                    // console.log('[Netflix] No Party ID, skipping UI init');
                    return;
                }

                // [Modified] Check if party is active
                const partyId = await getStoredPartyId();
                if (!partyId) return;

                const response = await getPartyDetail(partyId);
                // console.log('[Netflix] Party Active Check:', response.data.isActive);

                if (!response.data.isActive) {
                    // console.log('[Netflix] Party is not active, skipping UI init');
                    return;
                }

                // console.log('[Netflix] Initializing UI...');

                ui = await createShadowRootUi(ctx, {
                    name: 'widdy-overlay',
                    position: 'inline',
                    anchor: 'body',
                    append: 'last',
                    onMount: (container) => {
                        const app = document.createElement('div');
                        container.append(app);
                        const root = ReactDOM.createRoot(app);
                        root.render(
                            <>

                                <NetflixOverlay
                                    isNetflix={isNetflix}
                                    onToggle={adjustLayout}
                                />
                            </>
                        );
                        return root;
                    },
                    onRemove: (root) => {
                        root?.unmount();
                        if (isNetflix) {
                            document.body.style.marginRight = '';
                        }
                    },
                });
                ui.mount();
                // console.log('[Netflix] UI Mounted');
            } catch (e: any) {
                // console.error('[Netflix] UI Init Failed', e);
                // 404 Error handling included in error logging or here if needed explicitly
                if (e.message?.includes('404') || e.message?.includes('파티를 찾을 수 없습니다')) {
                    await chrome.storage.local.remove(['partyId']);
                    hasPartyId = false;
                }
            } finally {
                isInitializing = false;
            }
        };

        const cleanupUI = () => {
            if (ui) {
                // console.log('[Netflix] Removing UI...');
                ui.remove();
                ui = null;
                adjustLayout(false); // 레이아웃 복원
            }
        };

        const checkAndManageUI = () => {
            const isWatchPage = window.location.pathname.includes('/watch');
            // console.log(`[Netflix] Check UI - Watch: ${isWatchPage}, PartyID: ${hasPartyId}`);

            if (isWatchPage && hasPartyId) {
                initUI();
            } else {
                cleanupUI();
            }
        }

        // Storage Listener
        chrome.storage.onChanged.addListener(async (changes, areaName) => {
            if (areaName === 'local') {
                // partyId 뿐만 아니라 다른 인증 정보 변경도 체크
                const relevantKeys = ['authToken', 'partyId', 'userId'];
                const hasChanges = relevantKeys.some(key => changes[key]);

                if (hasChanges) {
                    const isValid = await hasValidSession();
                    // console.log(`[Netflix] Session data changed. Valid: ${hasPartyId} -> ${isValid}`);
                    hasPartyId = isValid;
                    checkAndManageUI();
                }
            }
        });

        // Initial Storage Check
        hasPartyId = await hasValidSession();
        // console.log('[Netflix] Initial Session Valid:', hasPartyId);


        // [Global Keydown Capture] 채팅 입력 중 단축키(Space, Enter, F 등) 방지
        const handleGlobalKeydown = (e: KeyboardEvent) => {
            if (!ui) return;

            const active = document.activeElement;
            // Netflix Overlay의 Shadow Host 이름 확인 ('widdy-overlay')
            if (active && active.tagName.toLowerCase() === 'widdy-overlay') {
                const key = e.key.toLowerCase();
                // 넷플릭스 단축키: Space, Enter, F, M, Up, Down, Left, Right
                const videoKeys = [' ', 'enter', 'f', 'm', 'arrowleft', 'arrowright', 'arrowup', 'arrowdown'];

                if (videoKeys.includes(key)) {
                    // console.log(`[Netflix] 채팅 입력 보호: ${e.key} 차단`);
                    e.stopPropagation();
                }
            }
        };

        // Capture Phase에서 가로채기
        window.addEventListener('keydown', handleGlobalKeydown, { capture: true });


        // URL 변경 감지 및 초기 로직 실행을 위한 핸들러
        const handleWatchPageEnter = async (currentUrl: string) => {
            // console.log('[Netflix-Debug] 🎬 handleWatchPageEnter called for:', currentUrl);

            // Metadata: 새로운 비디오 메타데이터 파싱
            try {
                // console.log('[Netflix-Debug] Parsing metadata...');
                currentVideoMetadata = await parseNetflix(currentUrl);
                // console.log('[Netflix-Debug] ✅ Parsed metadata:', currentVideoMetadata);

                // 1. Auto-Update Party Info (Host Only) - FIRST
                // console.log(`[Netflix-Debug] Checking for party update... HasPartyId: ${hasPartyId}, Metadata: ${!!currentVideoMetadata}`);
                if (hasPartyId && currentVideoMetadata) {
                    try {
                        const storage = await chrome.storage.local.get(['userRole']);
                        // console.log(`[Netflix-Debug] User Role: ${storage.userRole}`);

                        if (storage.userRole === 'Host') {
                            console.log('[Netflix-Debug] Host detected. Fetching party details...');

                            const partyId = await getStoredPartyId();
                            if (partyId) {
                                const { data: partyDetail } = await getPartyDetail(partyId);
                                const { data: passwordData } = await getPartyPassword(partyId);
                                // console.log('[Netflix-Debug] Fetched party details & password');

                                const updateData = {
                                    title: partyDetail.title,
                                    maxParticipants: partyDetail.maxParticipants,
                                    isPrivate: partyDetail.isPrivate,
                                    password: passwordData.password ?? undefined,
                                    contentId: currentVideoMetadata.contentId || '',
                                    contentTitle: currentVideoMetadata.title || '',
                                    platform: 'OTT' as const
                                };
                                // console.log('[Netflix-Debug] 🚀 Sending updateParty request:', updateData);
                                await updateParty(partyId, updateData);
                                // console.log('[Netflix-Debug] ✅ Party info updated successfully');
                            } else {
                                // console.log('[Netflix-Debug] Party ID not found in storage');
                            }
                        } else {
                            // console.log('[Netflix-Debug] User is not Host, skipping update');
                        }
                    } catch (e) {
                        // console.error('[Netflix-Debug] ❌ Failed to update party info:', e);
                    }
                }

                // 2. History: 시청 기록 저장 (URL 접속/변경 시) - SECOND
                // console.log(`[Netflix-Debug] Checking for history report... Metadata: ${!!currentVideoMetadata}`);
                if (currentVideoMetadata) {
                    // console.log('[Netflix-Debug] 🚀 Calling reportViewingHistory...');
                    await reportViewingHistory();
                    // console.log('[Netflix-Debug] ✅ history reported');
                }
            } catch (e) {
                // console.error('[Netflix-Debug] ❌ Failed to parse metadata or execute logic:', e);
                currentVideoMetadata = null;
            }

            // console.log('[Netflix-Debug] Calling checkAndManageUI...');
            checkAndManageUI();

            // URL 변경 시 백그라운드로 메시지 전송 (CHANGE_CONTENT)
            if (hasPartyId) {
                try {
                    // console.log('[Netflix-Debug] Sending WS_VIDEO_SEND message...');
                    const message = {
                        type: 'WS_VIDEO_SEND',
                        payload: {
                            commandType: 'CHANGE_CONTENT',
                            partyUrl: currentUrl,
                            currentPosition: 0,
                            isPlaying: false
                        }
                    };
                    chrome.runtime.sendMessage(message, (response) => {
                        // console.log('[Netflix] 📤 URL 변경 메시지 전송 완료, 응답:', response);
                    });
                } catch (error) {
                    // console.error('[Netflix-Debug] ❌ URL 변경 메시지 전송 실패:', error);
                }
            }
        };

        // URL 변경 감지 (/watch 포함 여부)
        const stopObserving = observeUrlChange({
            matcher: (url) => url.includes('/watch'),
            onChange: async (newUrl, oldUrl) => {
                // console.log('[Netflix-Debug] 🎯 URL changed callback triggered:', oldUrl, '->', newUrl);
                await handleWatchPageEnter(newUrl);
            }
        });


        // /watch가 아닌 곳으로 갈 때 정리
        const stopObservingNonWatch = observeUrlChange({
            matcher: (url) => !url.includes('/watch'),
            onChange: async (newUrl) => {
                // console.log('[Netflix] Left watch page ->', newUrl);

                // History: 시청 기록 저장 로직 제거 (접속 시점으로 변경됨)
                // if (currentVideoMetadata) {
                //    await reportViewingHistory();
                //    currentVideoMetadata = null;
                // }

                cleanupUI();
            }
        });

        // 탭 닫기 또는 브라우저 종료 시 시청 기록 저장
        window.addEventListener('beforeunload', () => {
            // if (currentVideoMetadata) {
            //     reportViewingHistory();
            // }
        });

        // 초기 로드 체크 제거됨 (URL 감지기에서 처리)


        return () => {
            stopObserving();
            stopObservingNonWatch();
            cleanupUI();
            window.removeEventListener('keydown', handleGlobalKeydown, { capture: true });
        };
    },
});

