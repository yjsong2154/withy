/**
 * Netflix Main World Script
 * 
 * 이 스크립트는 'MAIN' 월드에서 실행되므로 window.netflix 객체에 직접 접근할 수 있습니다.
 * Content Script (Isolated World)로부터 window.postMessage를 통해 명령을 받아 처리합니다.
 */

export default defineContentScript({
    matches: ['*://*.netflix.com/*'],
    world: 'MAIN',
    main() {
        // console.log('[Widdy] Netflix Main World Script Loaded (netflix-player.ts)');

        // [Focus Protection] Idle State Detection
        const observer = new MutationObserver((mutations) => {
            mutations.forEach((mutation) => {
                if (mutation.attributeName === 'class') {
                    const target = mutation.target as HTMLElement;
                    const isIdle = target.classList.contains('idle-user');
                    // console.log('[Widdy-Main] 🕵️‍♂️ Idle State Changed:', isIdle);

                    window.postMessage({
                        type: 'WIDDY_NETFLIX_IDLE_STATE',
                        payload: { isIdle }
                    }, '*');
                }
            });
        });

        const waitForPlayerView = setInterval(() => {
            const playerView = document.querySelector('.watch-video--player-view');
            if (playerView) {
                clearInterval(waitForPlayerView);
                // console.log('[Widdy-Main] ✅ Player View found, attaching observer.');
                observer.observe(playerView, { attributes: true, attributeFilter: ['class'] });
            }
        }, 1000);

        // [Focus Protection] Global Focus Tracking (Capture Phase)
        window.addEventListener('focus', (e) => {
            const target = e.target as HTMLElement;
            // console.log('[Widdy-Main] 👁️ Focus captured on:', target);

            window.postMessage({
                type: 'WIDDY_NETFLIX_FOCUS_CHANGED',
                payload: {
                    tagName: target.tagName,
                    className: target.className,
                    id: target.id,
                    dataUia: target.getAttribute('data-uia')
                }
            }, '*');
        }, true);

        // 넷플릭스 API 타입 정의
        interface NetflixAPI {
            appContext: {
                state: {
                    playerApp: {
                        getAPI: () => {
                            videoPlayer: {
                                getAllPlayerSessionIds: () => string[];
                                getVideoPlayerBySessionId: (sessionId: string) => NetflixPlayer;
                            };
                        };
                    };
                };
            };
        }

        interface NetflixPlayer {
            play: () => void;
            pause: () => void;
            seek: (milliseconds: number) => void;
            getCurrentTime: () => number;
        }

        // 넷플릭스 플레이어 객체를 가져오는 헬퍼 함수
        function getNetflixPlayer(): NetflixPlayer | null {
            try {
                // @ts-ignore
                if (!window.netflix) {
                    // console.error('[Widdy-Main] Netflix API를 찾을 수 없습니다.');
                    return null;
                }

                // @ts-ignore
                const videoPlayer = window.netflix.appContext.state.playerApp.getAPI().videoPlayer;
                const playerSessionId = videoPlayer.getAllPlayerSessionIds()[0];

                if (!playerSessionId) {
                    // console.error('[Widdy-Main] 플레이어 세션 ID를 찾을 수 없습니다.');
                    return null;
                }

                const player = videoPlayer.getVideoPlayerBySessionId(playerSessionId);
                return player;
            } catch (error) {
                // console.error('[Widdy-Main] 플레이어를 가져오는 중 오류 발생:', error);
                return null;
            }
        }

        // 메시지 리스너 (Isolated World와의 통신)
        window.addEventListener('message', (event) => {
            // 보안: 신뢰할 수 있는 소스인지 확인 (여기서는 같은 window)
            if (event.source !== window) return;

            const message = event.data;

            // WIDDY_NETFLIX_CONTROL 타입의 메시지만 처리
            if (message && message.type === 'WIDDY_NETFLIX_CONTROL') {
                const { action, value } = message.payload;
                // console.log('[Widdy-Main] 명령 수신:', action, value);

                const player = getNetflixPlayer();

                if (action === 'CHECK_VIDEO') {
                    if (player) {
                        // console.log('[Widdy-Main] 플레이어 확인됨:', player);
                    } else {
                        // console.log('[Widdy-Main] 플레이어 없음');
                    }
                    // 필요하다면 다시 postMessage로 응답을 보낼 수 있음
                    return;
                }

                if (!player) {
                    // console.error('[Widdy-Main] 플레이어를 제어할 수 없습니다.');
                    return;
                }

                try {
                    switch (action) {
                        case 'PLAY':
                            player.play();
                            // console.log('[Widdy-Main] 재생');
                            break;
                        case 'PAUSE':
                            player.pause();
                            // console.log('[Widdy-Main] 일시정지');
                            break;
                        case 'SEEK':
                            if (value !== undefined) {
                                player.seek(value);
                                // console.log(`[Widdy-Main] ${value}ms로 이동`);
                            }
                            break;
                        case 'GET_TIME':
                            const time = player.getCurrentTime();
                            // console.log(`[Widdy-Main] 현재 시간: ${time}ms`);
                            break;
                        default:
                        // console.warn('[Widdy-Main] 알 수 없는 명령:', action);
                    }
                } catch (err) {
                    // console.error('[Widdy-Main] 실행 오류:', err);
                }
            }
        });
    },
});
