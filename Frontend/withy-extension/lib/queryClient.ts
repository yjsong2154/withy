import { QueryClient } from '@tanstack/react-query';

/**
 * TanStack Query Client 설정
 * 
 * Chrome Extension 환경에 최적화된 설정:
 * - staleTime: 데이터가 "신선한" 상태로 유지되는 시간 (5분)
 * - gcTime: 사용하지 않는 캐시 데이터가 메모리에 유지되는 시간 (10분)
 * - retry: 실패한 요청 재시도 횟수
 * - refetchOnWindowFocus: 윈도우 포커스 시 자동 refetch (extension에서는 false 권장)
 */
export const queryClient = new QueryClient({
    defaultOptions: {
        queries: {
            // 5분간 데이터를 fresh 상태로 유지
            staleTime: 1000 * 10,

            // 10분간 캐시 유지
            gcTime: 1000 * 60,

            // 실패 시 1번만 재시도
            retry: 1,

            // Extension popup은 자주 열고 닫으므로 window focus refetch 비활성화
            refetchOnWindowFocus: false,

            // 네트워크 재연결 시 refetch
            refetchOnReconnect: true,
        },
        mutations: {
            // Mutation 실패 시 재시도 안함
            retry: 0,
        },
    },
});
