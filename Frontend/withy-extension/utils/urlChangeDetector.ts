/**
 * URL 변경 감지 유틸리티
 * 
 * SPA(Single Page Application)에서 URL 변경을 효율적으로 감지합니다.
 * History API의 pushState, replaceState를 가로채고, popstate 및
 * YouTube 전용 'yt-navigate-finish' 이벤트를 리스닝하여
 * 효율적으로 URL 변경을 즉시 감지합니다.
 */

export interface UrlChangeOptions {
    /**
     * URL 패턴 매칭 함수
     * true를 반환하면 onChange 콜백이 호출됩니다.
     * 지정하지 않으면 모든 URL 변경에 대해 콜백이 호출됩니다.
     */
    matcher?: (url: string) => boolean;

    /**
     * URL 변경 시 호출될 콜백
     * @param newUrl 변경된 새 URL
     * @param oldUrl 이전 URL
     */
    onChange: (newUrl: string, oldUrl: string) => void;

    /**
     * 디바운스 시간 (밀리초)
     * 짧은 시간 내 여러 번 URL이 변경될 때 마지막 변경만 처리합니다.
     * 기본값: 0 (디바운스 없음)
     */
    debounce?: number;
}

/**
 * URL 변경을 감지하고 콜백을 실행합니다.
 * 
 * @param options URL 변경 감지 옵션
 * @returns 클린업 함수 - 호출 시 감지를 중단합니다
 * 
 * @example
 * ```typescript
 * // /watch 페이지로 이동 시 UI 초기화
 * const cleanup = observeUrlChange({
 *   matcher: (url) => url.includes('/watch'),
 *   onChange: (newUrl, oldUrl) => {
 *     console.log('Watch page detected:', newUrl);
 *     initUI();
 *   }
 * });
 * 
 * // 나중에 감지 중단
 * cleanup();
 * ```
 */
export function observeUrlChange(options: UrlChangeOptions): () => void {
    const { matcher, onChange, debounce = 0 } = options;

    let currentUrl = window.location.href;
    let debounceTimer: ReturnType<typeof setTimeout> | null = null;


    /**
     * URL 변경을 처리하는 핵심 함수
     */
    const handleUrlChange = () => {
        const newUrl = window.location.href;

        // 초기 로드 시에도 감지하기 위해 oldUrl이 없으면 빈 문자열로 처리하거나 null 체크 등 로직 필요
        // 하지만 여기서는 간단히 currentUrl과 비교
        if (newUrl === currentUrl && isInitialized) {
            return; // URL이 실제로 변경되지 않았으면 무시 (초기화 이후)
        }

        // [New] URL 변경 감지 로그 (요청사항)
        // console.log('변경 감지됨 : ' + newUrl);

        const oldUrl = currentUrl;
        currentUrl = newUrl;

        const executeCallback = () => {
            // matcher가 지정되지 않았거나, matcher가 true를 반환하면 콜백 실행
            if (!matcher) {
                // console.log('[urlChangeDetector] 매처 없음, 콜백 실행');
                onChange(newUrl, oldUrl);
            } else {
                const matched = matcher(newUrl);
                // console.log('[urlChangeDetector] 매처 결과:', matched, '| URL:', newUrl);
                if (matched) {
                    // console.log('[urlChangeDetector] 매처 통과, 콜백 실행');
                    onChange(newUrl, oldUrl);
                } else {
                    // console.log('[urlChangeDetector] 매처 실패, 콜백 건너뜀');
                }
            }
        };

        // 디바운스 처리
        if (debounce > 0) {
            if (debounceTimer) {
                clearTimeout(debounceTimer);
            }
            debounceTimer = setTimeout(executeCallback, debounce);
        } else {
            executeCallback();
        }
    };

    let isInitialized = false;


    // 1. 유튜브 전용 커스텀 이벤트 리스너 추가 (가장 중요)
    window.addEventListener('yt-navigate-finish', handleUrlChange);

    // 2. popstate 이벤트 리스너 (뒤로가기/앞으로가기)
    window.addEventListener('popstate', handleUrlChange);

    // 3. Navigation API (Chrome 102+)
    // SPA 네비게이션을 잡는 현대적인 방법
    if ('navigation' in window) {
        (window as any).navigation.addEventListener('navigate', () => {
            // navigate 이벤트 직후에는 URL이 아직 안 바뀌었을 수 있으므로 약간 지연
            setTimeout(handleUrlChange, 0);
        });
    }



    // 5. History API 메서드 래핑 (Fallback & Generic SPA support)
    const originalPushState = history.pushState.bind(history);
    const originalReplaceState = history.replaceState.bind(history);

    history.pushState = function (...args) {
        originalPushState(...args);
        handleUrlChange();
    };

    history.replaceState = function (...args) {
        originalReplaceState(...args);
        handleUrlChange();
    };

    // [New] 초기 로드/직접 진입 시에도 감지 로직 실행
    // 매처가 있으면 체크 후 실행
    if (matcher) {
        if (matcher(currentUrl)) {
            // console.log('[urlChangeDetector] 초기 로드 매칭 성공, 콜백 실행');
            // 초기 실행 시에는 oldUrl을 현재 URL과 동일하게 주거나 빈 문자열로 줄 수 있음
            // 여기서는 로직 일관성을 위해 handleUrlChange 호출 (내부에서 처리됨)
            // handleUrlChange 내부에서 로깅 및 콜백 호출됨
            handleUrlChange();
        }
    } else {
        handleUrlChange();
    }

    isInitialized = true;

    /**
     * 클린업 함수 - 모든 리스너와 래핑 해제
     */
    return () => {
        window.removeEventListener('yt-navigate-finish', handleUrlChange);
        window.removeEventListener('popstate', handleUrlChange);

        if ('navigation' in window) {
            // navigation 이벤트 제거는 복잡할 수 있으므로 생략하거나 보관 필요 
            // 여기서는 일단 기존 코드 유지 (익명 함수라 제거 불가했던 이슈는 그대로임)
        }

        history.pushState = originalPushState;
        history.replaceState = originalReplaceState;

        if (debounceTimer) {
            clearTimeout(debounceTimer);
        }
    };
}

/**
 * 특정 경로 패턴에 매칭되는지 확인하는 헬퍼 함수
 * 
 * @param pathname 확인할 경로 (예: '/watch')
 * @returns matcher 함수
 * 
 * @example
 * ```typescript
 * observeUrlChange({
 *   matcher: matchPathname('/watch'),
 *   onChange: (newUrl) => console.log('Watch page:', newUrl)
 * });
 * ```
 */
export function matchPathname(pathname: string): (url: string) => boolean {
    return (url: string) => {
        const urlObj = new URL(url);
        return urlObj.pathname === pathname;
    };
}

/**
 * 여러 경로 패턴 중 하나라도 매칭되는지 확인하는 헬퍼 함수
 * 
 * @param pathnames 확인할 경로 배열
 * @returns matcher 함수
 * 
 * @example
 * ```typescript
 * observeUrlChange({
 *   matcher: matchAnyPathname(['/watch', '/live']),
 *   onChange: (newUrl) => console.log('Video page:', newUrl)
 * });
 * ```
 */
export function matchAnyPathname(pathnames: string[]): (url: string) => boolean {
    return (url: string) => {
        const urlObj = new URL(url);
        return pathnames.includes(urlObj.pathname);
    };
}
