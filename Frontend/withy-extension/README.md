# Widdy Extension (WXT + React)

## Widdy란 무엇인가요?
Widdy는 넷플릭스와 유튜브에서 영상을 보며 실시간 채팅과 소통을 할 수 있게 해주는 크롬 익스텐션입니다. "파티장(Party Leader)" 모드와 "참여자(User)" 모드를 제공하여, 파티장은 세션을 관리하고 참여자는 영상에 집중할 수 있는 환경을 제공합니다.

## 프로젝트 구조 및 주요 파일 설명

### 1. Entrypoints (`/entrypoints`)
WXT가 자동으로 빌드하여 확장 프로그램의 각 부분으로 변환하는 진입점 파일들입니다.

- **`popup/App.tsx` (팝업 윈도우)**
  - 확장 프로그램 아이콘을 클릭했을 때 나타나는 작은 창입니다.
  - **주요 기능**: 사용자가 **"파티장(Party Leader)"**과 **"참여자(User)"** 중 자신의 역할을 선택할 수 있습니다.
  - **상태 관리**: 선택한 역할은 `chrome.storage.local`을 통해 저장되어 창을 닫아도 유지됩니다.
  
- **`overlay.content.tsx` (Content Script)**
  - 유튜브(`youtube.com`)와 넷플릭스(`netflix.com`) 페이지에서 실행됩니다.
  - **주요 기능**: 웹페이지 위에 안전하게 UI를 그리기 위해 Shadow DOM을 사용하여 채팅창(`NetflixOverlay`)을 주입합니다.
  
- **`background.ts`**
  - 확장 프로그램의 백그라운드 작업을 처리하는 서비스 워커입니다. (현재는 초기화 로그 외 특별한 로직 없음)

### 2. Components (`/components`)
재사용 가능한 React 컴포넌트들입니다.

- **`NetflixOverlay.tsx`**
  - 영상 위에 떠 있는 채팅창의 메인 컨테이너입니다.
  - 채팅창 열기/닫기, 모달 관리, 메시지 목록 표시 등을 담당합니다.


  
- **`chat/` 폴더**: 채팅창 내부 UI 컴포넌트들입니다.
  - **`ActionButtons.tsx`**: 채팅창 상단의 버튼들(초대, 참여자, 설정)을 관리합니다. **파티장**에게만 "파티 설정" 버튼이 보이도록 처리되어 있습니다.
  - **`ChatHeader.tsx`**: 채팅창의 헤더 부분입니다.
  - **`MessageList.tsx`**, **`MessageItem.tsx`**: 채팅 메시지들을 보여주는 리스트와 개별 말풍선 컴포넌트입니다.
  - **`ChatInput.tsx`**: 메시지 입력창입니다.

- **`modals/` 폴더**: 각종 팝업 모달들입니다.
  - **`InviteModal.tsx`**: 친구 초대 창.
  - **`ParticipantsModal.tsx`**: 현재 참여 중인 사용자 목록 창.
  - **`SettingsModal.tsx`**: 파티 설정 창.
  - **`UserProfileModal.tsx`**: 사용자 프로필 정보 창.

### 3. 설정 파일
- **`wxt.config.ts`**: WXT 프레임워크 설정 파일입니다. 권한(`storage` 등)과 실행될 웹사이트(`host_permissions`)를 정의합니다.

## 시작하기 (Getting Started)

### 1. 패키지 설치
```bash
npm install
```

### 2. 개발 서버 실행
```bash
npm run dev
# 또는 파이어폭스용
npm run dev:firefox
```
실행하면 확장 프로그램이 설치된 새로운 크롬 창이 열립니다.

### 3. 배포용 빌드
```bash
npm run build
```
빌드 결과물은 `.output/` 폴더에 생성됩니다.
