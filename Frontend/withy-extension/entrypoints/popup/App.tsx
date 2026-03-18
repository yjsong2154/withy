import { useState, useEffect } from 'react';
import './App.css';
import GIF from '../../assets/GIF.gif';
import { useWebSocket } from '@/hooks/websocket';

/**
 * Popup App Component
 * 
 * The main entry point for the extension's popup window.
 * Handles the "Party Host" vs "User" role switching logic and WebSocket connection.
 */
function App() {
  // State to track the current user role
  const [role, setRole] = useState<'Host' | 'USER'>('USER');

  // WebSocket connection hook
  const { isConnected, connectionError, connect, disconnect, sendHandshake } = useWebSocket();

  useEffect(() => {
    // 팝업이 로드되었는지 확인
    // console.log('🎯 팝업 App 컴포넌트 마운트됨!');
    // console.log('현재 시간:', new Date().toLocaleTimeString());

    // Load saved role from storage when popup opens
    chrome.storage.local.get(['userRole'], (result) => {
      // console.log('💾 저장된 역할 로드:', result.userRole);
      if (result.userRole) {
        setRole(result.userRole as 'Host' | 'USER');
      }
    });
  }, []);

  /**
   * Updates the role state and persists it to chrome.storage.local
   * This ensures the role is remembered even after closing the popup.
   */
  const changeRole = (newRole: 'Host' | 'USER') => {
    setRole(newRole);
    chrome.storage.local.set({ userRole: newRole });
  };

  /**
   * WebSocket 연결 및 핸드셰이크 수행
   */
  const handleConnect = async () => {
    // console.log('!! WebSocket 연결 시도...');

    try {
      // WebSocket 연결
      await connect();

      // console.log('✅ 연결 성공! 핸드셰이크 전송 중...');

      // 핸드셰이크 메시지 전송
      sendHandshake({
        deviceType: 'chrome-extension',
        browser: 'Chrome',
      });

      // console.log('✅ 핸드셰이크 완료! 콘솔을 확인하세요.');

    } catch (error) {
      console.error('❌ 연결 실패:', error);
    }
  };

  /**
   * 플레이어 제어 메시지 전송
   */
  const sendPlayerControl = async (action: string, seconds?: number) => {
    try {
      const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });

      if (!tab.id) {
        console.error('활성 탭을 찾을 수 없습니다.');
        return;
      }

      // URL에 따라 시간 단위 변환 (유튜브: 초, 넷플릭스: 밀리초)
      let value = seconds;
      if (tab.url?.includes('netflix.com') && seconds !== undefined) {
        value = seconds * 1000; // 넷플릭스는 밀리초 단위
      }

      chrome.tabs.sendMessage(
        tab.id,
        { type: 'PLAYER_CONTROL', action, value },
        (response) => {
          if (chrome.runtime.lastError) {
            // console.error('메시지 전송 오류:', chrome.runtime.lastError);
          } else {
            // console.log('응답:', response);
          }
        }
      );
    } catch (error) {
      // console.error('플레이어 제어 오류:', error);
    }
  };

  // Debug State
  const [debugInfo, setDebugInfo] = useState<{
    isMovable?: boolean;
    activePartyTabId?: number;
    partyId?: number;
    userRole?: string;
  }>({});

  useEffect(() => {
    const fetchDebugInfo = () => {
      chrome.storage.local.get(['isMovable', 'activePartyTabId', 'partyId', 'userRole'], (result) => {
        setDebugInfo(result as any);
      });
    };

    fetchDebugInfo();
    const intervalId = setInterval(fetchDebugInfo, 1000); // Poll every second

    return () => clearInterval(intervalId);
  }, []);

  return (
    <div
      style={{
        backgroundColor: 'black',
        width: '100%',
        minHeight: '300px',
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'center',
        alignItems: 'center',
        overflow: 'hidden',
        padding: '20px',
        color: 'white',
        gap: '10px'
      }}
    >
      <img
        src={GIF}
        alt="Loading..."
        style={{
          width: '100%',
          height: 'auto',
          maxHeight: '200px',
          objectFit: 'contain'
        }}
      />
    </div>
  );
}

export default App;
