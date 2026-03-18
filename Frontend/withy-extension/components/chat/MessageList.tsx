import React, { useState, useEffect, useRef, useMemo } from 'react';
import MessageItem from './MessageItem';
import type { ChatMessageResponse } from '@/types/websocket/chat';
import type { ParticipantRole } from '@/types/party';
import { useReportToast } from '@/hooks/useReportToast';
import ReportToast from '@/components/common/ReportToast';
import { useReportUser } from '@/hooks/queries/useReportUser';
import { useBlockedUsers } from '@/hooks/queries/useBlockedUsers';

interface MessageListProps {
    messages: ChatMessageResponse[];
    /** 현재 사용자 ID */
    currentUserId?: number;
    /** 호스트 사용자 ID */
    hostUserId?: number;
    /** 현재 사용자 Role */
    currentRole?: ParticipantRole;
    /** 특정 유저의 Role을 찾는 함수 */
    getParticipantRole?: (userId: number) => ParticipantRole;
    onUserClick: (userId: number) => void;
}

const MessageList = ({ messages, currentUserId, hostUserId, currentRole, getParticipantRole, onUserClick }: MessageListProps) => {
    const [activeMenuId, setActiveMenuId] = useState<number | null>(null);
    const messageListRef = useRef<HTMLDivElement>(null);
    const {
        isReportToastVisible,
        reportedNickname,
        showReportToast,
        hideReportToast
    } = useReportToast();
    const reportUserMutation = useReportUser();
    const { data: blockedUsers = [] } = useBlockedUsers();

    // 차단된 유저 ID Set 생성 (빠른 조회를 위해)
    const blockedUserIds = useMemo(() => {
        return new Set(blockedUsers.map(user => user.id));
    }, [blockedUsers]);

    // 차단된 유저의 메시지 필터링
    const filteredMessages = useMemo(() => {
        return messages.filter(msg => !blockedUserIds.has(msg.userId));
    }, [messages, blockedUserIds]);

    // Auto-scroll to bottom when new messages are added
    useEffect(() => {
        if (messageListRef.current) {
            messageListRef.current.scrollTop = messageListRef.current.scrollHeight;
        }
    }, [messages]);

    // Prevent scroll events from propagating to the YouTube page
    const handleWheel = (e: React.WheelEvent) => {
        e.stopPropagation();
    };

    // 신고 핸들러
    const handleReport = (chatId: number, nickname: string) => {
        // 신고 API 호출
        reportUserMutation.mutate(
            { chatId, reason: "신고하기" },
            {
                onSuccess: () => {
                    // 신고 성공 시 토스트 표시
                    showReportToast(nickname);
                    // 메뉴 닫기
                    setActiveMenuId(null);
                },
                onError: (error) => {
                    console.error('신고 실패:', error);
                    // 에러 발생 시도 메뉴 닫기
                    setActiveMenuId(null);
                }
            }
        );
    };

    return (
        <div
            ref={messageListRef}
            className="flex-1 overflow-y-auto p-2 space-y-1 bg-[#050505] custom-scrollbar"
            onWheel={handleWheel}
        >
            {filteredMessages.length === 0 ? (
                <div className="flex items-center justify-center h-full text-gray-400 text-sm">
                    {messages.length > 0 ? '차단된 메시지만 있습니다.' : '메시지가 없습니다. 첫 메시지를 보내보세요!'}
                </div>
            ) : (
                filteredMessages.map((msg) => (
                    <MessageItem
                        key={msg.id}
                        message={msg}
                        currentUserId={currentUserId}
                        isHost={hostUserId !== undefined && msg.userId === hostUserId}
                        currentRole={currentRole}
                        targetRole={getParticipantRole ? getParticipantRole(msg.userId) : 'GUEST'}
                        isOpen={activeMenuId === msg.id}
                        onToggleMenu={() => setActiveMenuId(activeMenuId === msg.id ? null : msg.id)}
                        onCloseMenu={() => setActiveMenuId(null)}
                        onUserClick={onUserClick}
                        onReport={handleReport}
                    />
                ))
            )}

            {/* 신고 토스트 */}
            {isReportToastVisible && (
                <ReportToast
                    nickname={reportedNickname}
                    onClose={hideReportToast}
                />
            )}
        </div>
    );
};

export default MessageList;
