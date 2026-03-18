import React from 'react';
import ChatContainer from './ChatContainer';
import { QueryProvider } from './QueryProvider';
import { useAutoConnect } from '@/hooks/websocket';
import { useExtensionEventHandler } from '@/hooks/useExtensionEventHandler';
import { useExtensionConfig } from '@/hooks/useExtensionConfig';
import { useVideoBridge } from '@/hooks/useVideoBridge';

/**
 * YouTubeChatPanel Component
 * 
 * A chat panel designed to integrate into YouTube's native layout.
 * Uses ChatContainer for the core chat functionality and applies YouTube-specific styling.
 * Appears in the #secondary column as an inline element.
 * Automatically connects to WebSocket on mount.
 */
// Inner component that uses hooks requiring QueryClient
const YouTubeChatPanelContent = () => {
    // console.log('YouTubeChatPanel content rendered');


    // 확장 프로그램 설정에서 partyId 가져오기
    const { partyId: configPartyId, isLoading } = useExtensionConfig();
    const partyId = configPartyId || 0;

    // 익스텐션 이벤트(강퇴, 뮤트, 상태변경) 처리기 활성화
    useExtensionEventHandler(partyId);

    // 비디오 제어 로직 활성화 (Role 기반)
    useVideoBridge(partyId, 'youtube');

    // 자동 WebSocket 연결
    const { isConnected, connectionError, reconnect } = useAutoConnect({
        enabled: true,
        handshakeData: {
            deviceType: 'chrome-extension',
            browser: 'Chrome'
        }
    });

    return (
        <div className="w-full h-[600px] bg-white rounded-xl overflow-hidden shadow-lg border border-gray-200 mb-4">
            <ChatContainer
                partyId={partyId}
                className="rounded-xl"
                showActionButtons={true}
                showCloseButton={false}
            />
        </div>
    );
};

// Wrapper component providing the QueryClient context
const YouTubeChatPanel = () => {
    return (
        <QueryProvider>
            <YouTubeChatPanelContent />
        </QueryProvider>
    );
};

export default YouTubeChatPanel;

