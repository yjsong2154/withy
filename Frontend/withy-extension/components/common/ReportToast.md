# ReportToast 사용 가이드

## 개요
신고 완료 시 오른쪽 아래에 표시되는 토스트 알림 컴포넌트입니다.

## 파일 위치
- 컴포넌트: `components/common/ReportToast.tsx`
- 훅: `hooks/useReportToast.ts`

## 사용 방법

### 1. 기본 사용법

```tsx
import React from 'react';
import ReportToast from '@/components/common/ReportToast';
import { useReportToast } from '@/hooks/useReportToast';

const YourComponent = () => {
    const { 
        isReportToastVisible, 
        reportedNickname, 
        showReportToast, 
        hideReportToast 
    } = useReportToast();

    const handleReport = (nickname: string) => {
        // 신고 API 호출 로직
        // ...
        
        // 신고 성공 시 토스트 표시
        showReportToast(nickname);
    };

    return (
        <div>
            <button onClick={() => handleReport('홍길동')}>
                사용자 신고
            </button>

            {isReportToastVisible && (
                <ReportToast 
                    nickname={reportedNickname}
                    onClose={hideReportToast}
                />
            )}
        </div>
    );
};
```

### 2. UserProfileModal에 적용 예시

```tsx
import React from 'react';
import { useReportToast } from '@/hooks/useReportToast';
import ReportToast from '@/components/common/ReportToast';

const UserProfileModal = ({ userId, onClose }: UserProfileModalProps) => {
    const { data: userProfileData } = useUserProfile(userId);
    const { 
        isReportToastVisible, 
        reportedNickname, 
        showReportToast, 
        hideReportToast 
    } = useReportToast();

    const user = userProfileData?.data;
    const displayName = user?.nickname || "알 수 없음";

    const handleReportUser = () => {
        // TODO: 신고 API 호출
        // await reportUserAPI(userId);
        
        // 신고 성공 시 토스트 표시
        showReportToast(displayName);
        
        // 선택사항: 모달 닫기
        // onClose();
    };

    return (
        <>
            <div className="modal">
                {/* 기존 모달 내용 */}
                <button onClick={handleReportUser}>
                    사용자 신고
                </button>
            </div>

            {/* 토스트 표시 */}
            {isReportToastVisible && (
                <ReportToast 
                    nickname={reportedNickname}
                    onClose={hideReportToast}
                />
            )}
        </>
    );
};
```

### 3. 커스텀 지속 시간 설정

```tsx
<ReportToast 
    nickname="홍길동"
    onClose={hideReportToast}
    duration={5000} // 5초 동안 표시 (기본값: 3000ms)
/>
```

## Props

### ReportToast

| Prop | Type | Required | Default | Description |
|------|------|----------|---------|-------------|
| `nickname` | `string` | ✅ | - | 신고된 사용자의 닉네임 |
| `onClose` | `() => void` | ✅ | - | 토스트가 닫힐 때 호출되는 콜백 |
| `duration` | `number` | ❌ | `3000` | 토스트 표시 시간 (밀리초) |

## 훅 반환값

### useReportToast()

| 반환값 | Type | Description |
|--------|------|-------------|
| `isReportToastVisible` | `boolean` | 토스트 표시 여부 |
| `reportedNickname` | `string` | 신고된 사용자 닉네임 |
| `showReportToast` | `(nickname: string) => void` | 토스트 표시 함수 |
| `hideReportToast` | `() => void` | 토스트 숨김 함수 |

## 특징

- ✅ 오른쪽 아래에 자동으로 표시
- ✅ 설정된 시간 후 자동으로 사라짐
- ✅ 부드러운 슬라이드 인 애니메이션
- ✅ 진행 상황을 보여주는 프로그레스 바
- ✅ 깔끔한 디자인과 체크 아이콘

## 다음 단계

이 컴포넌트를 실제 신고 API와 연결하려면:

1. 신고 API 엔드포인트 확인
2. API 호출 함수 작성 (예: `hooks/queries/useReportUser.ts`)
3. 신고 버튼 클릭 시 API 호출 후 토스트 표시
4. 에러 처리 추가 (선택사항)
