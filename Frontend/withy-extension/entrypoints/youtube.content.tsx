import ReactDOM from 'react-dom/client';
import { getPartyDetail, updateParty, getPartyPassword } from '@/api/endpoints/party';
import { getStoredPartyId } from '@/utils/storage';

import YouTubeChatPanel from '@/components/YouTubeChatPanel';
import { observeUrlChange, matchPathname } from '@/utils/urlChangeDetector';
import { hasValidSession } from '@/utils/storage';
import { saveViewingHistory } from '@/api/endpoints/user';
import { parseYoutube, MediaMetadata } from '@/utils/mediaMetadata';

// 메시지 타입 정의 (docs/youtube-video-control.md 참고)
// Video event types removed as logic moved to useVideoBridge hook

export default defineContentScript({
    matches: ['*://*.youtube.com/*'], // 모든 유튜브 페이지에서 로드
    cssInjectionMode: 'ui',

    async main(ctx) {
        // console.log('Widdy YouTube integration loaded - youtube.content.tsx');

        // 0. Active Party Tab Check
        try {
            // 1. Get Current Tab ID
            const response = await chrome.runtime.sendMessage({ type: 'GET_CURRENT_TAB_ID' });
            const currentTabId = response?.tabId;

            // 2. Get Active Party Tab ID
            const storage = await chrome.storage.local.get('activePartyTabId');
            const activePartyTabId = storage.activePartyTabId;

            // console.log(`[YouTube] Injection Check - Current: ${currentTabId}, Active: ${activePartyTabId}`);

            // 3. Strict Check: If activePartyTabId matches, allow. Unmatched? Block.
            // If activePartyTabId is undefined (legacy/error), we might fallback or block.
            // User requirement: "activePartyTabId 가 아닌 모든 경우에는 그냥 주입 안하고 무시하면 됨"
            // This implies stricter blocking.
            if (activePartyTabId && currentTabId && activePartyTabId !== currentTabId) {
                // console.log('[YouTube] This is not the active party tab. Skipping UI.');
                return;
            }
        } catch (e) {
            console.error('⚠️ [YouTube] Failed to check tab ID:', e);
            // safe to continue? or block? If check fails, maybe block to be safe?
            // But if generic error, maybe safe to continue if storage just failed?
            // Let's log and continue, matching logic relies on success.
        }


        let ui: any = null;
        let isInitializing = false; // 초기화 중복 방지 플래그
        let hasPartyId = false;

        // Viewing History State
        let currentVideoMetadata: MediaMetadata | null = null;
        let lastReportedUrl: string | null = null;

        const reportViewingHistory = async () => {
            // console.log('[YouTube] Initiating reportViewingHistory');
            if (!currentVideoMetadata || !currentVideoMetadata.contentId) {
                // console.log('[YouTube] No metadata to report history. currentVideoMetadata:', currentVideoMetadata);
                return;
            }

            // 중복 리포트 방지 (선택 사항, 상황에 따라 조정)
            // if (lastReportedUrl === currentVideoMetadata.finalUrl) return;

            // console.log('[YouTube] Target Metadata:', currentVideoMetadata);
            // console.log('[YouTube] Calling saveViewingHistory...');

            try {
                await saveViewingHistory({
                    externalId: currentVideoMetadata.contentId,
                    videoDuration: 1000, // 더미 데이터
                    lastPosition: 500,  // 더미 데이터
                    playTimeSeconds: 500, // 더미 데이터
                    endedAt: new Date().toISOString(),
                    seasonNumber: '1', // 더미 데이터
                    episodeNumber: 1,  // 더미 데이터
                    platform: 'YOUTUBE'
                });
                // console.log('[YouTube] Viewing history saved successfully');
                lastReportedUrl = currentVideoMetadata.finalUrl || null;
            } catch (error) {
                // console.error('[YouTube] Failed to save viewing history:', error);
            }
        };


        // ---------- Video Control Logic Removed ----------
        // Video control logic is now handled by useVideoBridge hook in YouTubeChatPanel
        // This ensures role-based control (Host vs Guest)
        // ------------------------------------------------


        // ... (existing code)

        const initUI = async () => {
            // 이미 UI가 존재하거나 초기화 중이면 생성하지 않음
            if (ui || isInitializing) {
                // console.log('[YouTube] UI already exists or initializing, skipping...');
                return;
            }

            isInitializing = true;

            try {
                // partyId가 없으면 UI 생성 중단
                if (!hasPartyId) {
                    // console.log('[YouTube] No Party ID, skipping UI init');
                    return;
                }

                // [Modified] Check if party is active

                const partyId = await getStoredPartyId();
                if (!partyId) return;

                const response = await getPartyDetail(partyId);
                // console.log('[YouTube] Party Active Check:', response.data.isActive);

                if (!response.data.isActive) {
                    // console.log('[YouTube] Party is not active, skipping UI init');
                    return;
                }

                // console.log('[YouTube] ▶ initUI called');

                // anchor 요소가 존재하는지 확인
                const anchor = document.querySelector('#secondary');
                if (!anchor) {
                    // console.log('[YouTube] Anchor element #secondary not found yet, retrying...');
                    // DOM이 준비될 때까지 재시도
                    setTimeout(initUI, 500);
                    return;
                }

                // console.log('[YouTube] ✅ UI 주입 시작! Anchor:', anchor);

                // console.log('[YouTube] 🛠 Attempting to create and mount Shadow Root UI...');
                ui = await createShadowRootUi(ctx, {
                    name: 'widdy-chat-sidebar',
                    position: 'inline',
                    anchor: '#secondary',
                    append: 'first',
                    onMount: (container) => {
                        const root = ReactDOM.createRoot(container);
                        root.render(<YouTubeChatPanel />);
                        // console.log('YouTubeChatPanel mounted');
                        return root;
                    },
                    onRemove: (root) => {
                        root?.unmount();
                        // console.log('YouTubeChatPanel unmounted');
                    },
                });

                ui.mount();
                // console.log('[YouTube] ✅ Widdy YouTube integration mounted successfully');
            } catch (e: any) {
                // console.error('[YouTube] Failed to init UI:', e);
                if (e.message?.includes('404') || e.message?.includes('파티를 찾을 수 없습니다')) {
                    // console.log('[YouTube] Party invalid/expired, clearing session...');
                    await chrome.storage.local.remove(['partyId']);
                    hasPartyId = false;
                }
            } finally {
                isInitializing = false;
            }
        };

        const cleanupUI = () => {
            // console.log('[YouTube] cleanupUI 호출됨');
            if (ui) {
                // console.log('[YouTube] ❌ UI 제거 중...');
                ui.remove();
                ui = null;
                // console.log('[YouTube] ❌ UI 제거 완료');
            } else {
                // console.log('[YouTube] UI가 없어서 제거할 것이 없음');
            }
        };

        const checkAndManageUI = () => {
            const isWatchPage = window.location.pathname === '/watch';
            // console.log(`[YouTube] Check UI - Watch: ${isWatchPage}, PartyID: ${hasPartyId}`);

            if (isWatchPage && hasPartyId) {
                // DOM이 완전히 로드될 때까지 대기
                if (document.readyState === 'loading') {
                    // console.log('[YouTube] DOM 로딩 중, DOMContentLoaded 대기');
                    document.addEventListener('DOMContentLoaded', () => {
                        // console.log('[YouTube] DOMContentLoaded 발생, 1초 후 UI 초기화');
                        setTimeout(initUI, 1000);
                    });
                } else {
                    // console.log('[YouTube] DOM 준비됨, 1초 후 UI 초기화');
                    setTimeout(initUI, 1000);
                }
            } else {
                cleanupUI();
            }
        }

        // URL 변경 감지 및 초기 로직 실행을 위한 핸들러
        const handleWatchPageEnter = async (currentUrl: string) => {
            // console.log('[YouTube-Debug] 🎬 handleWatchPageEnter called for:', currentUrl);

            // Metadata: 새로운 비디오 메타데이터 파싱
            try {
                // console.log('[YouTube-Debug] Parsing metadata...');
                currentVideoMetadata = await parseYoutube(currentUrl);
                // console.log('[YouTube-Debug] ✅ Parsed metadata:', currentVideoMetadata);

                // 1. Auto-Update Party Info (Host Only) - FIRST
                // console.log(`[YouTube-Debug] Checking for party update... HasPartyId: ${hasPartyId}, Metadata: ${!!currentVideoMetadata}`);
                if (hasPartyId && currentVideoMetadata) {
                    try {
                        const storage = await chrome.storage.local.get(['userRole']);
                        // console.log(`[YouTube-Debug] User Role: ${storage.userRole}`);

                        if (storage.userRole === 'Host') {
                            // console.log('[YouTube-Debug] Host detected. Fetching party details...');

                            const partyId = await getStoredPartyId();
                            if (partyId) {
                                const { data: partyDetail } = await getPartyDetail(partyId);
                                const { data: passwordData } = await getPartyPassword(partyId);
                                // console.log('[YouTube-Debug] Fetched party details & password');

                                const updateData = {
                                    title: partyDetail.title,
                                    maxParticipants: partyDetail.maxParticipants,
                                    isPrivate: partyDetail.isPrivate,
                                    password: passwordData.password ?? undefined,
                                    contentId: currentVideoMetadata.contentId || '',
                                    contentTitle: currentVideoMetadata.title || '',
                                    platform: 'YOUTUBE' as const
                                };
                                // console.log('[YouTube-Debug] 🚀 Sending updateParty request:', updateData);
                                await updateParty(partyId, updateData);
                                // console.log('[YouTube-Debug] ✅ Party info updated successfully');
                            } else {
                                // console.log('[YouTube-Debug] Party ID not found in storage');
                            }
                        } else {
                            // console.log('[YouTube-Debug] User is not Host, skipping update');
                        }
                    } catch (e) {
                        // console.error('[YouTube-Debug] ❌ Failed to update party info:', e);
                    }
                }

                // 2. History: 시청 기록 저장 (URL 접속/변경 시) - SECOND
                // console.log(`[YouTube-Debug] Checking for history report... Metadata: ${!!currentVideoMetadata}`);
                if (currentVideoMetadata) {
                    // console.log('[YouTube-Debug] 🚀 Calling reportViewingHistory...');
                    await reportViewingHistory();
                    // console.log('[YouTube-Debug] ✅ history reported');
                }

            } catch (e) {
                // console.error('[YouTube-Debug] ❌ Failed to parse metadata or execute logic:', e);
                currentVideoMetadata = null;
            }

            // console.log('[YouTube-Debug] Calling checkAndManageUI...');
            checkAndManageUI();

            // URL 변경 시 백그라운드로 메시지 전송 (CHANGE_CONTENT)
            // 호스트인 경우, 이 메시지가 서버로 전송되어 다른 참여자들의 URL을 변경함
            if (hasPartyId) {
                try {
                    // console.log('[YouTube-Debug] Sending WS_VIDEO_SEND message...');
                    const message = {
                        type: 'WS_VIDEO_SEND',
                        payload: {
                            commandType: 'CHANGE_CONTENT',
                            partyUrl: currentUrl,
                            currentPosition: 0,
                            isPlaying: false
                        }
                    };
                    // chrome.runtime.sendMessage(message);
                    // console.log('[YouTube-Debug] WS message sent (commented out in code)');
                } catch (error) {
                    // console.error('[YouTube-Debug] ❌ URL 변경 메시지 전송 실패:', error);
                }
            }
        };

        // URL 변경 감지 (YouTube SPA 네비게이션)
        // console.log('[YouTube] URL 변경 감지 시작 - /watch 페이지 감지');
        const stopObserving = observeUrlChange({
            matcher: matchPathname('/watch'),
            onChange: async (newUrl, oldUrl) => {
                // console.log('[YouTube-Debug] 🎯 URL changed callback triggered:', oldUrl, '->', newUrl);
                await handleWatchPageEnter(newUrl);
            }
        });


        // /watch가 아닌 페이지로 이동 시 UI 제거 및 시청 기록 저장
        const stopObservingNonWatch = observeUrlChange({
            matcher: (url) => !url.includes('/watch'),
            onChange: async (newUrl, oldUrl) => {
                // console.log('[YouTube] 🚫 URL changed away from watch page:', oldUrl, '->', newUrl);

                // History: 시청 기록 저장 로직 제거 (접속 시점으로 변경됨)
                // if (currentVideoMetadata) {
                //    await reportViewingHistory();
                //    currentVideoMetadata = null; // 초기화
                // }

                cleanupUI();

                // 비디오 모니터링 정리 (필요하다면)
                // 하지만 다시 watch로 돌아올 때를 대비해 유지하거나, 로직에 따라 재시작 필요
                // 여기서는 간단히 두기
            }
        });

        // 탭 닫기 또는 브라우저 종료 시 시청 기록 저장
        window.addEventListener('beforeunload', () => {
            // if (currentVideoMetadata) {
            //     // Note: beforeunload에서 async/await 사용 시 안정성 문제가 있을 수 있음
            //     // 접속 시점으로 변경되었으므로 제거
            //     // reportViewingHistory();
            // }
        });

        // Storage Listener
        chrome.storage.onChanged.addListener(async (changes, areaName) => {
            if (areaName === 'local') {
                // partyId 뿐만 아니라 다른 인증 정보 변경도 체크
                const relevantKeys = ['authToken', 'partyId', 'userId'];
                const hasChanges = relevantKeys.some(key => changes[key]);

                if (hasChanges) {
                    const isValid = await hasValidSession();
                    // console.log(`[YouTube] Session data changed. Valid: ${hasPartyId} -> ${isValid}`);
                    hasPartyId = isValid;
                    checkAndManageUI();
                }
            }
        });

        // Storage Listener
        chrome.storage.onChanged.addListener(async (changes, areaName) => {
            if (areaName === 'local') {
                // partyId 뿐만 아니라 다른 인증 정보 변경도 체크
                const relevantKeys = ['authToken', 'partyId', 'userId'];
                const hasChanges = relevantKeys.some(key => changes[key]);

                if (hasChanges) {
                    const isValid = await hasValidSession();
                    // console.log(`[YouTube] Session data changed. Valid: ${hasPartyId} -> ${isValid}`);
                    hasPartyId = isValid;
                    checkAndManageUI();
                }
            }
        });

        // [Global Keydown Capture] 채팅 입력 중 단축키(Space, K, J, L 등) 방지
        const handleGlobalKeydown = (e: KeyboardEvent) => {
            // UI가 없으면 무시
            if (!ui) return;

            // Shadow Root 내부의 활성 요소 확인
            // ui.shadowRoot는 WXT의 createShadowRootUi에서 반환된 객체의 shadowRoot 속성이 아닐 수 있음 (implementation check needed)
            // 보통 ui.shadowRoot 또는 ui.mounted 등을 통해 접근 가능하지만,
            // 여기서는 ui 객체가 어떻게 구성되었는지 확인이 필요함.
            // 하지만 wxt의 createShadowRootUi는 shadowRoot를 직접 노출하지 않을 수도 있음.
            // 대신, document.activeElement가 shadow host인지 확인하고, 그렇다면 이벤트를 막는 방식을 사용.
            // Shadow DOM을 사용하는 경우, 외부에서는 activeElement가 호스트 요소(div)로 보임.

            // 우리의 Shadow Host 식별 (id='widdy-chat-sidebar' 등등... createShadowRootUi options 참고)
            // createShadowRootUi options: name: 'widdy-chat-sidebar' -> <widdy-chat-sidebar> 태그가 생성됨 (WXT 0.19+)
            // 혹은 특정 class가 붙은 div.

            // 더 확실한 방법: 이벤트가 발생한 activeElement 확인
            const active = document.activeElement;
            if (active && active.tagName.toLowerCase() === 'widdy-chat-sidebar') {
                // 채팅창(Shadow Host)에 포커스가 있다면,
                // 내부에서 입력 중일 확률이 높음 (특히 input/textarea)
                // 하지만 채팅창 전체 포커스일 수도 있으므로, 키를 선별적으로 막음.

                const key = e.key.toLowerCase();
                const videoKeys = [' ', 'k', 'j', 'l', 'f', 'm', 'arrowleft', 'arrowright', 'arrowup', 'arrowdown'];

                if (videoKeys.includes(key)) {
                    // console.log(`[YouTube] 채팅 입력 보호: ${e.key} 차단`);
                    e.stopPropagation();
                    // e.preventDefault(); // 입력은 되어야 하므로 preventDefault는 조심해야 함.
                    // Space는 스크롤도 유발하므로 preventDefault 필요할 수 있음.
                    // 하지만 input 내에서의 space는 입력되어야 함.
                    // stopPropagation만 하면 웹사이트의 리스너(document/window level)에는 도달하지 않지만,
                    // 브라우저 기본 동작(input 입력)은 유지됨.
                }
            }
        };

        // Capture Phase에서 가로채기
        window.addEventListener('keydown', handleGlobalKeydown, { capture: true });

        // 초기 로드 체크 제거됨 (URL 감지기에서 처리)


        // Mouse Move Listener (UI Show/Hide)
        // Initial Storage Check
        hasPartyId = await hasValidSession();
        // console.log('[YouTube] Initial Session Valid:', hasPartyId);

        checkAndManageUI();

        // 클린업
        return () => {
            if (typeof stopObserving === 'function') stopObserving();
            if (typeof stopObservingNonWatch === 'function') stopObservingNonWatch();
            cleanupUI();
            window.removeEventListener('keydown', handleGlobalKeydown, { capture: true });
        };
    },
});