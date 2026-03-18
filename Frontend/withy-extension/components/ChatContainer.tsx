import React, { useState, useEffect } from 'react';
import '@/assets/netflix.css';
import ActionButtons from './chat/ActionButtons';
import MessageList from './chat/MessageList';
import ChatInput from './chat/ChatInput';
import ChatHeader from './chat/ChatHeader';
import InviteModal from './modals/InviteModal';
import ParticipantsModal from './modals/ParticipantsModal';
import SettingsModal from './modals/SettingsModal';
import UserProfileModal from './modals/UserProfileModal';
import { useChat, useAutoConnect } from '@/hooks/websocket';
import { useParticipants } from '@/hooks/queries/useParticipants';
import { useExtensionConfig } from '@/hooks/useExtensionConfig';
import { useRoleSync } from '@/hooks/useRoleSync';

import type { ParticipantRole } from '@/types/party';

interface ChatContainerProps {
    partyId: number;
    className?: string;
    showActionButtons?: boolean;
    showCloseButton?: boolean;
    onClose?: () => void;
}

/**
 * ChatContainer Component
 * 
 * A reusable container for the chat interface that can be used in different contexts.
 * Manages chat state (messages, modals) and renders the core chat UI.
 * Can be customized via props for different use cases (overlay, inline panel, etc.)
 */
const ChatContainer = ({
    partyId,
    className = '',
    showActionButtons = true,
    showCloseButton = true,
    onClose
}: ChatContainerProps) => {
    // State for tracking which modal is currently open
    const [activeModal, setActiveModal] = useState<'invite' | 'participants' | 'settings' | null>(null);
    const [selectedUserId, setSelectedUserId] = useState<number | null>(null);
    const [isReconnecting, setIsReconnecting] = useState(false);

    // Toast notification state
    const [toastMessage, setToastMessage] = useState<string | null>(null);

    // WebSocket 자동 연결 (부모 컴포넌트에서 이미 연결했을 수 있으므로 여기서는 상태만 확인)
    const { isConnected, connectionError, reconnect } = useAutoConnect({ enabled: false });

    // WebSocket 채팅 훅
    const { messages, sendMessage, error: chatError, clearMessages } = useChat();

    // 확장 프로그램 설정 (유저 ID) 로드
    const { userId: configUserId, isLoading: isConfigLoading } = useExtensionConfig();
    const currentUserId = configUserId || 0; // 로딩 중이거나 없을 때 0

    const hostUserId = undefined; // 추후 파티 정보에서 가져오기

    // 권한 동기화 (Host vs User)
    // extensionConfig가 로드되고 valid한 userId가 있을 때 동기화 시작
    const { isSynced: isRoleSynced } = useRoleSync(partyId, currentUserId);

    // 파티 참여자 정보 조회
    const { data: participantsData } = useParticipants(partyId, {
        refetchInterval: 5000,
        enabled: !!partyId && partyId > 0
    });

    // 로컬 스토리지에서 역할 확인 (테스트/개발용)
    const [storedRole, setStoredRole] = useState<string | null>(null);

    useEffect(() => {
        chrome.storage.local.get(['userRole'], (result) => {
            if (result.userRole && typeof result.userRole === 'string') {
                setStoredRole(result.userRole);
            }
        });

        // 스토리지 변경 감지 (옵션)
        const handleStorageChange = (changes: { [key: string]: chrome.storage.StorageChange }) => {
            if (changes.userRole && changes.userRole.newValue) {
                setStoredRole(changes.userRole.newValue as string);
            }
        };
        chrome.storage.onChanged.addListener(handleStorageChange);
        return () => chrome.storage.onChanged.removeListener(handleStorageChange);
    }, []);

    // 현재 사용자의 Role 확인 (로컬 스토리지 우선)
    const currentParticipant = participantsData?.data?.find((p) => p.userId === currentUserId);
    const apiRole = currentParticipant?.role;

    // storedRole이 'Host'이면 'HOST'로, 아니면 API 값 또는 'GUEST'
    const currentRole: ParticipantRole = storedRole === 'Host' ? 'HOST' : (apiRole || 'GUEST');

    // 특정 유저의 Role을 찾는 함수
    const getParticipantRole = (userId: number) => {
        const participant = participantsData?.data?.find((p) => p.userId === userId);
        return participant?.role || 'GUEST';
    };

    const handleSendMessage = (text: string) => {
        sendMessage(text);
    };

    const handleClose = () => {
        if (onClose) {
            onClose();
        }
    };

    /**
     * 재연결 핸들러
     * 소켓을 재연결하고 채팅 메시지를 초기화합니다.
     */
    const handleReconnect = async () => {
        setIsReconnecting(true);
        try {
            // 채팅 메시지 초기화
            clearMessages();

            // WebSocket 재연결
            await reconnect();

            // console.log('✅ 재연결 성공');
        } catch (error) {
            console.error('❌ 재연결 실패:', error);
        } finally {
            setIsReconnecting(false);
        }
    }
    /**
     * 신고 기능 핸들러
     * 토스트 메시지를 보여줍니다.
     */
    const handleReport = (nickname: string) => {
        setToastMessage(`${nickname}님이 신고되었습니다.`);
        setTimeout(() => {
            setToastMessage(null);
        }, 3000);
    };

    return (
        <>
            {/* Main Chat Container */}
            <div className={`w-full h-full flex flex-col bg-[#050505] overflow-hidden font-sans text-gray-200 ${className}`}>
                {showActionButtons && <ActionButtons partyId={partyId} onOpenModal={setActiveModal} />}

                <ChatHeader
                    onClose={handleClose}
                    showCloseButton={showCloseButton}
                    partyId={partyId}
                    isHost={currentRole === 'HOST'}
                />

                {/* 연결 실패 시 재연결 UI */}
                {(connectionError || chatError) && (
                    <div className="mx-3 mt-2 p-3 bg-red-50 border border-red-200 rounded-lg">
                        <div className="flex items-start gap-2">
                            <div className="flex-1">
                                <p className="text-xs font-semibold text-red-700 mb-1">
                                    ⚠️ 연결 오류
                                </p>
                                <p className="text-xs text-red-600">
                                    {connectionError || chatError}
                                </p>
                            </div>
                            <button
                                onClick={handleReconnect}
                                disabled={isReconnecting}
                                className="px-3 py-1.5 text-xs font-semibold text-white bg-red-600 hover:bg-red-700 disabled:bg-red-400 rounded-md transition-colors flex items-center gap-1.5"
                            >
                                {isReconnecting ? (
                                    <>
                                        <svg className="animate-spin h-3 w-3" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                                            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                                            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                                        </svg>
                                        재연결 중...
                                    </>
                                ) : (
                                    <>
                                        🔄 재연결
                                    </>
                                )}
                            </button>
                        </div>
                    </div>
                )}

                <MessageList
                    messages={messages}
                    currentUserId={currentUserId}
                    hostUserId={hostUserId}
                    currentRole={currentRole}
                    getParticipantRole={getParticipantRole}
                    onUserClick={setSelectedUserId}
                />

                <ChatInput onSendMessage={handleSendMessage} />
            </div>

            {/* Global Modal Backdrop */}
            {(activeModal || selectedUserId !== null) && (
                <div className="fixed inset-0 z-[9999999999] bg-black/60 flex items-center justify-center animate-in fade-in duration-200">
                    {activeModal === 'invite' && <InviteModal partyId={partyId} onClose={() => setActiveModal(null)} />}
                    {activeModal === 'participants' && <ParticipantsModal partyId={partyId} onClose={() => setActiveModal(null)} />}
                    {activeModal === 'settings' && <SettingsModal partyId={partyId} onClose={() => setActiveModal(null)} />}
                    {selectedUserId !== null && <UserProfileModal userId={selectedUserId} onClose={() => setSelectedUserId(null)} />}
                </div>
            )}
        </>
    );
};

export default ChatContainer;
