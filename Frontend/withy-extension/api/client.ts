/**
 * API Client 설정
 * 
 * 모든 API 요청의 기본 설정을 관리합니다.
 * - baseURL: API 서버 주소
 * - headers: 공통 헤더
 * - 인증 토큰 관리
 */

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'https://api.example.com';

/**
 * Chrome Storage에서 인증 토큰 가져오기
 */
export async function getAuthToken(): Promise<string | null> {
    try {
        // 1. Chrome Storage에서 토큰 확인
        const result = await chrome.storage.local.get(['authToken']);
        if (typeof result.authToken === 'string' && result.authToken) {
            return result.authToken;
        }

        return null;
    } catch (error) {
        // console.error('Failed to get auth token:', error);
        return null;
    }
}

/**
 * API 요청을 위한 공통 fetch 함수
 */
export async function apiClient<T>(
    endpoint: string,
    options: RequestInit = {}
): Promise<T> {
    const token = await getAuthToken();

    const headers: Record<string, string> = {
        'Content-Type': 'application/json',
        ...(options.headers as Record<string, string>),
    };

    // 토큰이 있으면 Authorization 헤더 추가
    if (token) {
        headers['Authorization'] = `Bearer ${token}`;
    }

    const url = `${API_BASE_URL}${endpoint}`;

    // [DEBUG] 상세 로그 출력
    // console.log(`%c[API Request] ${options.method || 'GET'} ${url}`, 'color: cyan; font-weight: bold');
    // console.log('[API Request Details]', {
    //     url,
    //     method: options.method || 'GET',
    //     headers,
    //     body: options.body ? JSON.parse(options.body as string) : null,
    //     token: token ? `${token.substring(0, 10)}...` : 'NONE'
    // });

    // if (options.body) {
    //     console.log('[API Request] Body:', options.body);
    // }

    try {
        const response = await fetch(url, {
            ...options,
            headers,
        });

        // console.log(`%c[API Response] ${response.status} ${response.statusText}`, response.ok ? 'color: green' : 'color: red');

        if (!response.ok) {
            const errorText = await response.text();
            // console.error('[API Error Response] Body:', errorText);
            // console.error('[API Error Details]', {
            //     status: response.status,
            //     statusText: response.statusText,
            //     url: response.url,
            //     headers: Object.fromEntries(response.headers.entries())
            // });

            try {
                const errorJson = JSON.parse(errorText);
                throw new Error(errorJson.message || 'API request failed');
            } catch (e) {
                throw new Error(`API request failed: ${response.status} ${response.statusText} - ${errorText}`);
            }
        }

        const data = await response.json();
        // console.log('[API Response] Data:', data);
        return data;
    } catch (error) {
        // console.error('[API Network/Parsing Error]', error);
        throw error;
    }
}

/**
 * GET 요청
 */
export function get<T>(endpoint: string, options?: RequestInit): Promise<T> {
    return apiClient<T>(endpoint, { ...options, method: 'GET' });
}

/**
 * POST 요청
 */
export function post<T>(
    endpoint: string,
    data?: unknown,
    options?: RequestInit
): Promise<T> {
    return apiClient<T>(endpoint, {
        ...options,
        method: 'POST',
        body: JSON.stringify(data),
    });
}

/**
 * PUT 요청
 */
export function put<T>(
    endpoint: string,
    data?: unknown,
    options?: RequestInit
): Promise<T> {
    return apiClient<T>(endpoint, {
        ...options,
        method: 'PUT',
        body: JSON.stringify(data),
    });
}

/**
 * DELETE 요청
 */
export function del<T>(endpoint: string, options?: RequestInit): Promise<T> {
    return apiClient<T>(endpoint, { ...options, method: 'DELETE' });
}

/**
 * PATCH 요청
 */
export function patch<T>(
    endpoint: string,
    data?: unknown,
    options?: RequestInit
): Promise<T> {
    return apiClient<T>(endpoint, {
        ...options,
        method: 'PATCH',
        body: JSON.stringify(data),
    });
}
