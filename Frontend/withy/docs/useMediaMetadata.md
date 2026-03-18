# useMediaMetadata (Next.js)

`useMediaMetadata` 훅은 YouTube 및 Netflix URL을 파싱하여 메타데이터(제목, ID 등)를 가져오는 기능을 제공합니다.
Next.js의 Server Actions를 사용하여 서버 사이드에서 안전하게 데이터를 추출합니다.

## 사용법 (Usage)

```tsx
import { useMediaMetadata } from '@/hooks/useMediaMetadata';

export default function MyComponent() {
  const { metadata, loading, error, fetchMetadata, reset } = useMediaMetadata();

  const handleSearch = (url: string) => {
    fetchMetadata(url);
  };

  return (
    <div>
      <input type="text" onChange={(e) => handleSearch(e.target.value)} />
      
      {loading && <p>로딩 중...</p>}
      {error && <p className="text-red-500">{error}</p>}
      
      {metadata && (
        <div className="card">
            <h3>{metadata.title}</h3>
            <p>Platform: {metadata.platform}</p>
            <p>ID: {metadata.contentId}</p>
            {metadata.platform === 'netflix' && (
                <p>Genres: {metadata.genres?.join(', ')}</p>
            )}
        </div>
      )}
    </div>
  );
}
```

## 반환 값 (Return Values)

| 속성 | 타입 | 설명 |
|---|---|---|
| `metadata` | `MediaMetadata \| null` | 파싱된 메타데이터 객체 |
| `loading` | `boolean` | 데이터 로딩 중 여부 |
| `error` | `string \| null` | 에러 메시지 |
| `fetchMetadata` | `(url: string) => Promise<void>` | 메타데이터 요청 함수 |
| `reset` | `() => void` | 상태 초기화 함수 |

## 지원 플랫폼

- **YouTube**: 동영상 제목, Video ID 추출
- **Netflix**: 작품 제목, Content ID, 장르 추출
