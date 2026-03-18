# useMediaMetadata (Chrome Extension)

`useMediaMetadata` 훅은 클라이언트 사이드에서 `fetch`와 `DOMParser`를 사용하여 YouTube 및 Netflix URL의 메타데이터를 추출합니다.

## 주의사항 (Prerequisites)

이 훅은 교차 출처 리소스 공유(CORS) 제한 없이 외부 페이지 내용을 가져오기 위해 확장 프로그램의 `host_permissions` 권한이 필요합니다.
`wxt.config.ts` 또는 `manifest.json`에 다음 권한이 포함되어 있어야 합니다:

```json
"host_permissions": [
  "*://*.youtube.com/*",
  "*://*.netflix.com/*"
]
```

## 사용법 (Usage)

```tsx
import { useMediaMetadata } from '@/hooks/useMediaMetadata';

export default function Popup() {
  const { metadata, loading, error, fetchMetadata } = useMediaMetadata();

  const handleCheck = () => {
    // 예: 사용자가 입력한 URL 또는 현재 탭 URL
    fetchMetadata('https://www.netflix.com/watch/12345');
  };

  return (
    <div>
      <button onClick={handleCheck}>정보 가져오기</button>

      {loading && <span>분석 중...</span>}
      
      {metadata && (
          <div>
              <h4>{metadata.title}</h4>
              <p>{metadata.contentId}</p>
          </div>
      )}
    </div>
  );
}
```

## 구현 방식 (Implementation Details)

- **DOMParser**: `cheerio`와 같은 무거운 라이브러리 대신 브라우저 내장 API인 `DOMParser`를 사용하여 HTML을 파싱합니다.
- **Client-side Fetch**: 확장 프로그램의 권한을 이용해 클라이언트에서 직접 페이지를 요청합니다.

## 반환 값 (Return Values)

| 속성 | 타입 | 설명 |
|---|---|---|
| `metadata` | `MediaMetadata \| null` | 파싱된 메타데이터 |
| `loading` | `boolean` | 로딩 상태 |
| `error` | `string \| null` | 에러 메시지 |
| `fetchMetadata` | `(url: string) => Promise<void>` | 요청 함수 |
