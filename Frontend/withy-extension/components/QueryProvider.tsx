import { QueryClientProvider } from '@tanstack/react-query';
import { queryClient } from '../lib/queryClient';
import { ReactNode } from 'react';

/**
 * QueryProvider Component
 * 
 * TanStack Query의 QueryClientProvider를 래핑한 컴포넌트입니다.
 * App의 최상위에서 사용하여 모든 하위 컴포넌트에서 query hooks를 사용할 수 있게 합니다.
 * 
 * @example
 * ```tsx
 * // entrypoints/popup/App.tsx
 * import { QueryProvider } from '@/components/QueryProvider';
 * 
 * function App() {
 *   return (
 *     <QueryProvider>
 *       <YourApp />
 *     </QueryProvider>
 *   );
 * }
 * ```
 */
interface QueryProviderProps {
    children: ReactNode;
}

export function QueryProvider({ children }: QueryProviderProps) {
    return (
        <QueryClientProvider client={queryClient}>
            {children}
        </QueryClientProvider>
    );
}
