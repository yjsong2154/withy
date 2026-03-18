# TanStack Query 설정 가이드

Chrome Extension에서 TanStack Query를 사용하기 위한 완벽한 설정 가이드입니다.

## 📁 파일 구조

```
widdy-extension/
├── lib/
│   └── queryClient.ts              # QueryClient 설정
├── api/
│   ├── client.ts                   # API client (fetch wrapper)
│   └── endpoints/
│       └── example.ts              # API endpoint 함수들
├── hooks/
│   └── queries/
│       ├── index.ts                # 모든 hooks export
│       ├── useExampleQuery.ts      # Query hooks
│       └── useMutationExample.ts   # Mutation hooks
├── components/
│   └── QueryProvider.tsx           # QueryClientProvider wrapper
└── .env.example                    # 환경 변수 예시
```

---

## 🚀 사용 방법

### 1. QueryProvider 설정

모든 entrypoint에서 `QueryProvider`로 앱을 감싸야 합니다.

#### Popup에서 사용

```tsx
// entrypoints/popup/App.tsx
import { QueryProvider } from '@/components/QueryProvider';

function App() {
  return (
    <QueryProvider>
      <div>Your Popup Content</div>
    </QueryProvider>
  );
}

export default App;
```

#### Content Script에서 사용

```tsx
// entrypoints/content/index.tsx
import { QueryProvider } from '@/components/QueryProvider';
import ReactDOM from 'react-dom/client';

const root = document.createElement('div');
root.id = 'widdy-extension-root';
document.body.appendChild(root);

ReactDOM.createRoot(root).render(
  <QueryProvider>
    <YourContentComponent />
  </QueryProvider>
);
```

---

### 2. 새로운 API 추가하기

#### Step 1: API Endpoint 함수 작성

```typescript
// api/endpoints/party.ts
import { get, post } from '../client';

export interface Party {
  id: string;
  name: string;
  leaderId: string;
  members: string[];
}

export function getParty(partyId: string): Promise<Party> {
  return get<Party>(`/parties/${partyId}`);
}

export function createParty(name: string): Promise<Party> {
  return post<Party>('/parties', { name });
}
```

#### Step 2: Query Hook 작성

```typescript
// hooks/queries/usePartyQuery.ts
import { useQuery } from '@tanstack/react-query';
import { getParty, Party } from '../../api/endpoints/party';

// Query Keys 정의
export const partyKeys = {
  all: ['parties'] as const,
  detail: (id: string) => [...partyKeys.all, id] as const,
};

// Query Hook
export function useParty(partyId: string) {
  return useQuery({
    queryKey: partyKeys.detail(partyId),
    queryFn: () => getParty(partyId),
    enabled: !!partyId, // partyId가 있을 때만 실행
  });
}
```

#### Step 3: Mutation Hook 작성

```typescript
// hooks/queries/usePartyMutation.ts
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { createParty } from '../../api/endpoints/party';
import { partyKeys } from './usePartyQuery';

export function useCreateParty() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (name: string) => createParty(name),
    onSuccess: () => {
      // 파티 목록 캐시 무효화
      queryClient.invalidateQueries({ queryKey: partyKeys.all });
    },
  });
}
```

#### Step 4: Export

```typescript
// hooks/queries/index.ts
export { useParty, partyKeys } from './usePartyQuery';
export { useCreateParty } from './usePartyMutation';
```

---

### 3. 컴포넌트에서 사용하기

#### Query 사용 예시

```tsx
import { useParty } from '@/hooks/queries';

function PartyInfo({ partyId }: { partyId: string }) {
  const { data, isLoading, error, refetch } = useParty(partyId);

  if (isLoading) return <div>로딩 중...</div>;
  if (error) return <div>에러: {error.message}</div>;
  if (!data) return <div>파티를 찾을 수 없습니다</div>;

  return (
    <div>
      <h2>{data.name}</h2>
      <p>멤버 수: {data.members.length}</p>
      <button onClick={() => refetch()}>새로고침</button>
    </div>
  );
}
```

#### Mutation 사용 예시

```tsx
import { useCreateParty } from '@/hooks/queries';
import { useState } from 'react';

function CreatePartyForm() {
  const [name, setName] = useState('');
  const createParty = useCreateParty();

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    
    createParty.mutate(name, {
      onSuccess: (data) => {
        console.log('파티 생성 성공:', data);
        setName('');
      },
      onError: (error) => {
        console.error('파티 생성 실패:', error);
      },
    });
  };

  return (
    <form onSubmit={handleSubmit}>
      <input
        value={name}
        onChange={(e) => setName(e.target.value)}
        placeholder="파티 이름"
      />
      <button type="submit" disabled={createParty.isPending}>
        {createParty.isPending ? '생성 중...' : '파티 생성'}
      </button>
      {createParty.isError && (
        <div>에러: {createParty.error.message}</div>
      )}
    </form>
  );
}
```

---

## 🔑 주요 개념

### Query Keys

Query Key는 캐시를 식별하는 고유 키입니다.

```typescript
// ✅ 좋은 예시 - 계층 구조
const userKeys = {
  all: ['users'] as const,
  lists: () => [...userKeys.all, 'list'] as const,
  detail: (id: string) => [...userKeys.all, 'detail', id] as const,
};

// ❌ 나쁜 예시 - 일관성 없음
const queryKey1 = 'users';
const queryKey2 = ['user', id];
```

### Stale Time vs GC Time

```typescript
{
  staleTime: 1000 * 60 * 5,  // 5분간 "신선한" 상태 유지
  gcTime: 1000 * 60 * 10,    // 10분간 메모리에 캐시 유지
}
```

- **staleTime**: 데이터가 "신선한" 상태로 유지되는 시간. 이 시간 동안은 refetch 안 함
- **gcTime**: 사용하지 않는 캐시가 메모리에서 제거되기까지의 시간

### Invalidate vs Refetch

```typescript
// 캐시를 stale로 표시하고, 활성 쿼리만 refetch
queryClient.invalidateQueries({ queryKey: ['users'] });

// 즉시 refetch (활성 여부 무관)
queryClient.refetchQueries({ queryKey: ['users'] });

// 캐시에서 완전히 제거
queryClient.removeQueries({ queryKey: ['users', '123'] });
```

---

## 💡 Chrome Extension 특화 팁

### 1. Storage와 연동

```typescript
// Chrome Storage에서 초기 데이터 가져오기
export function useStoredParty() {
  return useQuery({
    queryKey: ['stored-party'],
    queryFn: async () => {
      const result = await chrome.storage.local.get(['currentParty']);
      return result.currentParty;
    },
  });
}
```

### 2. Background Script와 통신

```typescript
// Background script에 메시지 보내기
export function useSendMessage() {
  return useMutation({
    mutationFn: async (message: any) => {
      return chrome.runtime.sendMessage(message);
    },
  });
}
```

### 3. Popup 최적화

Popup은 자주 열고 닫으므로:

```typescript
{
  refetchOnWindowFocus: false,  // 포커스 시 refetch 비활성화
  staleTime: 1000 * 60 * 5,     // 5분간 캐시 유지
}
```

---

## 📝 체크리스트

새로운 API를 추가할 때 확인하세요:

- [ ] `api/endpoints/` 에 endpoint 함수 작성
- [ ] `hooks/queries/` 에 query hook 작성
- [ ] `hooks/queries/` 에 mutation hook 작성 (필요시)
- [ ] `hooks/queries/index.ts` 에 export 추가
- [ ] Query keys 정의 및 export
- [ ] TypeScript 타입 정의
- [ ] onSuccess에서 적절한 캐시 무효화
- [ ] Error handling 구현

---

## 🔗 참고 자료

- [TanStack Query 공식 문서](https://tanstack.com/query/latest)
- [React Query Best Practices](https://tkdodo.eu/blog/practical-react-query)
- [Chrome Extension API](https://developer.chrome.com/docs/extensions/reference/)
