import React, { useState } from 'react';
import '@/assets/netflix.css';
import ChatContainer from './ChatContainer';
import { QueryProvider } from './QueryProvider';
import { useAutoConnect } from '@/hooks/websocket';
import { useVideoBridge } from '@/hooks/useVideoBridge';

import { useExtensionEventHandler } from '@/hooks/useExtensionEventHandler';
import { useExtensionConfig } from '@/hooks/useExtensionConfig';

interface NetflixOverlayProps {
    isNetflix?: boolean;
    onToggle?: (isExpanded: boolean) => void;
    redirectMode?: 'NAVIGATE' | 'NEW_TAB';
}

/**
 * NetflixOverlay Component
 * 
 * The main container for the chat interface that floats over the video.
 * Features:
 * - Toggleable visibility (Chat icon / Full window).
 * - Uses ChatContainer for the core chat functionality.
 * - Handles overlay-specific styling and positioning.
 * - Automatically connects to WebSocket on mount.
 */
// Inner component that uses hooks
const NetflixOverlayContent = ({ isNetflix = false, onToggle, redirectMode = 'NAVIGATE' }: NetflixOverlayProps) => {
    // State for expanding/collapsing the chat window
    const [isExpanded, setIsExpanded] = useState(true);

    // 확장 프로그램 설정에서 partyId 가져오기
    const { partyId: configPartyId, isLoading } = useExtensionConfig();
    const partyId = configPartyId || 0;

    // 익스텐션 이벤트(강퇴, 뮤트, 상태변경) 처리기 활성화
    useExtensionEventHandler(partyId);

    // 비디오 제어 로직 활성화 (Role 기반)
    useVideoBridge(partyId, 'netflix', redirectMode);

    // 자동 WebSocket 연결
    const { isConnected, connectionError, reconnect } = useAutoConnect({
        enabled: !!partyId && partyId > 0,
        handshakeData: {
            deviceType: 'chrome-extension',
            browser: 'Chrome'
        }
    });

    // Handle layout adjustment when expanded state changes
    React.useEffect(() => {
        if (onToggle) {
            onToggle(isExpanded);
        }
    }, [isExpanded, onToggle]);

    const handleClose = () => {
        setIsExpanded(false);
    };

    if (!isExpanded) {
        return (
            <button
                onClick={() => setIsExpanded(true)}
                className={`fixed z-[2147483647] p-4 bg-black hover:scale-105 text-red-600 shadow-2xl transition-all duration-300 border border-gray-200 group ${isNetflix
                    ? 'top-1/2 right-0 -translate-y-1/2 rounded-l-xl rounded-r-none border-r-0 pl-3 pr-4'
                    : 'bottom-10 right-10 rounded-full'
                    }`}
            >
                {/* <div className="absolute -top-1 -right-1 w-3 h-3 bg-red-500 rounded-full border-2 border-white"></div> */}
                <span className={`text-2xl group-hover:block hidden absolute bg-gray-800 text-white text-xs px-2 py-1 rounded whitespace-nowrap ${isNetflix ? 'right-16 top-1/2 -translate-y-1/2' : 'right-16 top-1/2 -translate-y-1/2'}`}>채팅 열기</span>
                {isNetflix ? '◀' : '💬'}
            </button>
        );
    }

    const containerStyle = isNetflix
        ? "fixed top-0 right-0 z-[2147483647] h-full w-[380px] p-0 shadow-2xl transition-all duration-300 border-l border-gray-200/20"
        : "fixed bottom-10 right-10 z-[2147483647] w-[380px] h-[600px] rounded-2xl p-[3px] shadow-2xl transition-all duration-300 animate-shimmer";

    const gradientStyle = isNetflix
        ? { background: '#141414' } // Netflix dark theme match
        : { background: 'linear-gradient(90deg, #FFD700, #FFFFFF, #FFD700, #FFFFFF, #FFD700)', backgroundSize: '200% 100%' };

    return (
        <div className={containerStyle} style={gradientStyle}>
            <ChatContainer
                partyId={partyId}
                className={isNetflix ? 'rounded-none' : 'rounded-xl'}
                showActionButtons={true}
                onClose={handleClose}
            />
        </div>
    );
};

// Wrapper component providing the QueryClient context
const NetflixOverlay = (props: NetflixOverlayProps) => {
    return (
        <QueryProvider>
            <NetflixOverlayContent {...props} />
        </QueryProvider>
    );
};

export default NetflixOverlay;

