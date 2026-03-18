import React, { useRef, useEffect } from 'react';
import { getStoredToken } from '@/utils/storage';
import { getAvatarColor } from '@/utils/avatar';
import { Crown, MoreVertical, Languages, Flag, Trash2, UserMinus, Shield, Ban } from 'lucide-react';
import type { ChatMessageResponse } from '@/types/websocket/chat';
import type { ParticipantRole } from '@/types/party';
import WarningMessage from './WarningMessage';
import { deleteMessage, translateMessage } from '@/api/chat';
import { blockUser } from '@/api/endpoints/user';
import { useQueryClient } from '@tanstack/react-query';
import { usePartyManagement } from '@/hooks/queries/usePartyManagement';
import { useMyProfile } from '@/hooks/queries/useUserProfile';
import { useChat } from '@/hooks/websocket/useChat';

interface MessageItemProps {
    message: ChatMessageResponse;
    /** 현재 사용자 ID (메시지가 본인 것인지 확인용) */
    currentUserId?: number;
    /** 호스트 여부 (메시지 작성자가 호스트인지) */
    isHost: boolean;
    /** 현재 사용자의 Role */
    currentRole?: ParticipantRole;
    /** 메시지 작성자의 Role */
    targetRole?: ParticipantRole;
    isOpen: boolean;
    onToggleMenu: () => void;
    onCloseMenu: () => void;
    onUserClick: (userId: number) => void;
    onReport?: (chatId: number, nickname: string) => void;
}

const MessageItem = ({ message, currentUserId, isHost, currentRole = 'GUEST', targetRole = 'GUEST', isOpen, onToggleMenu, onCloseMenu, onUserClick, onReport }: MessageItemProps) => {
    const menuRef = useRef<HTMLDivElement>(null);
    const buttonRef = useRef<HTMLButtonElement>(null);
    const [menuPosition, setMenuPosition] = React.useState<'up' | 'down'>('down');
    const [translatedText, setTranslatedText] = React.useState<string | null>(null);
    const [isTranslating, setIsTranslating] = React.useState(false);
    const [isRevealed, setIsRevealed] = React.useState(false);
    const queryClient = useQueryClient();

    const { data: myProfile } = useMyProfile();

    // Hooks for promotion
    const { changeRole, banUser } = usePartyManagement(message.partyId);
    // MessageItem은 메시지 전송만 필요하므로 수신은 하지 않음
    const { sendMessage } = useChat({ subscribe: false });

    // 서버에서 제공하는 닉네임 사용 (없으면 '알 수 없음')
    const userName = message.nickname || '알 수 없음';

    // 본인 메시지 여부 확인
    const isMe = currentUserId !== undefined && message.userId === currentUserId;

    // ISO 8601 시간을 로컬 시간으로 변환
    // ISO 8601 시간을 로컬 시간으로 변환
    const formatTime = (isoString?: string | null) => {
        if (!isoString) return '';
        // 서버에서 Z 없이 오는 경우 UTC로 처리하기 위해 Z 추가
        const dateString = isoString.endsWith('Z') ? isoString : `${isoString}Z`;
        const date = new Date(dateString);

        const hours = date.getHours();
        const minutes = date.getMinutes().toString().padStart(2, '0');
        const period = hours >= 12 ? '오후' : '오전';
        const displayHours = hours % 12 || 12;
        return `${period} ${displayHours}:${minutes}`;
    };

    const handleBlock = async () => {
        try {
            await blockUser(message.userId);
            // console.log("차단되었습니다");
            await queryClient.invalidateQueries({ queryKey: ['blockedUsers'] });
            onCloseMenu();
        } catch (error) {
            console.error("차단 실패:", error);
        }
    };

    const handleTranslate = async () => {
        /* console.log('[MessageItem] handleTranslate clicked', {
            chatId: message.id,
            partyId: message.partyId,
            content: message.content
        }); */
        setIsTranslating(true);
        try {
            const targetLang = myProfile?.data?.preferredLanguage || "ko";
            const response = await translateMessage({
                chatId: message.id,
                partyId: message.partyId,
                content: message.content,
                targetLang // 사용자 선호 언어 또는 기본값 한국어
            });
            // console.log('[MessageItem] Translation success:', response.data.translatedContent);
            setTranslatedText(response.data.translatedContent);
            onCloseMenu();
        } catch (error) {
            console.error("번역 실패:", error);
            alert("번역에 실패했습니다.");
        } finally {
            setIsTranslating(false);
        }
    };

    const handlePromote = () => {
        changeRole(
            { targetUserId: message.userId, newRole: 'MANAGER' },
            {
                onSuccess: () => {
                    // 시스템 메시지처럼 닉네임으로 알림 전송
                    sendMessage(`${userName}님이 매니저로 승급했습니다.`);
                    onCloseMenu();
                },
                onError: (error) => {
                    console.error("매니저 승급 실패:", error);
                    alert("매니저 승급에 실패했습니다.");
                }
            }
        );
    };

    const handleBan = () => {
        if (!window.confirm(`${userName}님을 강제 퇴장시키겠습니까?`)) return;

        banUser(message.userId, {
            onSuccess: () => {
                sendMessage(`${userName}님이 강제 퇴장되었습니다.`);
                onCloseMenu();
            },
            onError: (error) => {
                console.error("강제 퇴장 실패:", error);
                alert("강제 퇴장 처리에 실패했습니다.");
            }
        });
    };

    // Close menu when clicking outside
    useEffect(() => {
        const handleClickOutside = (event: MouseEvent) => {
            if (menuRef.current && !menuRef.current.contains(event.target as Node)) {
                onCloseMenu();
            }
        };

        if (isOpen) {
            document.addEventListener('mousedown', handleClickOutside);
        }
        return () => {
            document.removeEventListener('mousedown', handleClickOutside);
        };
    }, [isOpen, onCloseMenu]);

    // 메뉴 위치 결정 로직
    useEffect(() => {
        if (isOpen && buttonRef.current) {
            const rect = buttonRef.current.getBoundingClientRect();

            // 기본값: 화면 바닥 기준
            let spaceBelow = window.innerHeight - rect.bottom;

            // 채팅 리스트 컨테이너(스크롤 영역) 찾기
            // MessageList.tsx에서 'flex-1 overflow-y-auto' 클래스를 가진 div가 컨테이너임
            // 혹은 closest로 특정 클래스를 찾음
            const container = buttonRef.current.closest('.overflow-y-auto');

            if (container) {
                const containerRect = container.getBoundingClientRect();
                // 버튼 바닥과 컨테이너 바닥 사이의 공간 계산
                spaceBelow = containerRect.bottom - rect.bottom;
            }

            const MENU_HEIGHT = 220; // 대략적인 메뉴 높이

            // 아래 공간이 부족하면 위로 열리게 설정
            if (spaceBelow < MENU_HEIGHT) {
                setMenuPosition('up');
            } else {
                setMenuPosition('down');
            }
        }
    }, [isOpen]);



    // ... existing code ...

    // 배경색 클래스(bg-red-500 등)를 텍스트 색상 클래스(text-red-500 등)로 변환
    const nameColorClass = getAvatarColor(userName).replace('bg-', 'text-');

    return (
        <div className="group relative flex gap-3 p-2 rounded-xl hover:bg-white/5 transition-colors">
            {/* Content */}
            <div className="flex-1 min-w-0">
                {/* Header */}
                <div
                    className={`flex items-center gap-2 mb-0.5 w-fit transition-transform duration-200 ${!isMe ? 'cursor-pointer hover:scale-105' : ''}`}
                    onClick={() => !isMe && onUserClick(message.userId)}
                >
                    <span className={`text-[15px] font-bold ${nameColorClass}`}>{userName}</span>
                    {/* 호스트 아이콘: isHost prop 또는 targetRole로 확인 */}
                    {(isHost || targetRole === 'HOST') && <Crown size={14} className="text-yellow-400 fill-yellow-400" />}
                    {targetRole === 'MANAGER' && <Shield size={14} className="text-blue-500 fill-blue-500" />}
                    <span className="text-xs text-gray-500 no-underline">{formatTime(message.createdAt)}</span>
                </div>

                {/* Message Text */}
                <p
                    onClick={() => message.isSpoiler && !isRevealed && setIsRevealed(true)}
                    className={`text-[15px] leading-relaxed break-words pr-8 ${message.isDeleted ? 'text-gray-600 italic' : 'text-gray-200 font-normal'} ${message.isSpoiler && !isRevealed ? 'blur-md cursor-pointer select-none' : ''}`}
                >
                    {message.isDeleted ? '(삭제된 메시지입니다)' : (translatedText || message.content)}
                </p>

                {/* Warning Message */}
                <WarningMessage isSpoiler={message.isSpoiler} isProfanity={message.isProfanity} />
            </div>

            {/* More Button & Menu */}
            <div className="absolute top-2 right-2">
                {!isMe && (
                    <button
                        ref={buttonRef}
                        onClick={(e) => {
                            e.stopPropagation();
                            onToggleMenu();
                        }}
                        className={`p-1 rounded-md text-gray-400 hover:text-gray-600 hover:bg-gray-200 transition-all ${isOpen ? 'opacity-100 bg-gray-200 text-gray-600' : 'opacity-0 group-hover:opacity-100'}`}
                    >
                        <MoreVertical size={16} />
                    </button>
                )}

                {/* Context Menu */}
                {isOpen && (
                    <div
                        ref={menuRef}
                        className={`absolute right-0 w-40 bg-[#050505] border border-gray-800 rounded-xl shadow-xl z-50 overflow-hidden animate-in fade-in zoom-in-95 duration-100 ${menuPosition === 'up'
                            ? 'bottom-8 origin-bottom-right'
                            : 'top-8 origin-top-right'
                            }`}
                    >
                        {!translatedText && (
                            <button
                                onMouseDown={handleTranslate}
                                disabled={isTranslating}
                                className="w-full text-left px-4 py-2.5 text-sm text-gray-200 hover:bg-white/10 flex items-center gap-2 transition-colors disabled:opacity-50"
                            >
                                <Languages size={14} className="text-gray-400" />
                                <span>{isTranslating ? '번역 중...' : '번역하기'}</span>
                            </button>
                        )}
                        {/* 신고하기 & 차단하기: 본인 메시지가 아닐 때만 노출 */}
                        {!isMe && (
                            <>
                                <button
                                    onMouseDown={(e) => {
                                        e.preventDefault();
                                        e.stopPropagation();
                                        onReport?.(message.id, userName);
                                    }}
                                    className="w-full text-left px-4 py-2.5 text-sm text-orange-400 hover:bg-orange-500/10 flex items-center gap-2 transition-colors"
                                >
                                    <Flag size={14} />
                                    <span>신고하기</span>
                                </button>
                                <button
                                    className="w-full text-left px-4 py-2.5 text-sm text-red-400 hover:bg-red-500/10 flex items-center gap-2 transition-colors"
                                    onMouseDown={handleBlock}
                                >
                                    <Ban size={14} />
                                    <span>차단하기</span>
                                </button>
                            </>
                        )}

                        <div className="h-px bg-red-600/20 mx-2"></div>

                        {/* 매니저로 승격: 호스트만 보임 & 상대방이 호스트/매니저가 아닐 때 & 본인이 아닐 때 */}
                        {currentRole === 'HOST' && targetRole !== 'HOST' && targetRole !== 'MANAGER' && !isMe && (
                            <button
                                onMouseDown={handlePromote}
                                className="w-full text-left px-4 py-2.5 text-sm text-blue-400 hover:bg-blue-500/10 flex items-center gap-2 font-medium transition-colors"
                            >
                                <Shield size={14} />
                                <span className="text-blue-400">매니저로 승격</span>
                            </button>
                        )}

                        {/* 메시지 삭제: 호스트이거나 매니저일때 & 삭제되지 않은 메시지일 때 */}
                        {(currentRole === 'HOST' || currentRole === 'MANAGER') && !message.isDeleted && (
                            <button
                                onMouseDown={async () => {
                                    // console.log('[DELETE DEBUG] Start', {
                                    //     messageId: message.id,
                                    //     currentRole,
                                    //     messageUserId: message.userId,
                                    //     isHost
                                    // });

                                    const token = await getStoredToken();
                                    if (token) {
                                        try {
                                            // console.log('[DELETE DEBUG] Calling API with token');
                                            await deleteMessage(message.id, token);
                                            // console.log('[DELETE DEBUG] Success');
                                        } catch (error: any) {
                                            console.error('[DELETE DEBUG] Error:', {
                                                status: error?.response?.status,
                                                data: error?.response?.data,
                                                message: error?.message,
                                                fullError: error
                                            });
                                        }
                                    } else {
                                        console.error('[DELETE DEBUG] No token found');
                                    }
                                }}
                                className="w-full text-left px-4 py-2.5 text-sm text-red-500 hover:bg-red-500/10 flex items-center gap-2 transition-colors"
                            >
                                <Trash2 size={14} />
                                <span className="text-red-500">메시지 삭제</span>
                            </button>
                        )}

                        {/* 강제 퇴장: 호스트, 매니저만 보임 & 본인 아님 */}
                        {(currentRole === 'HOST' || currentRole === 'MANAGER') && !isMe && (
                            <button
                                onMouseDown={handleBan}
                                className="w-full text-left px-4 py-2.5 text-sm text-red-400 hover:bg-red-500/10 flex items-center gap-2 font-medium transition-colors"
                            >
                                <UserMinus size={14} />
                                <span className="text-red-400">강제 퇴장</span>
                            </button>
                        )}
                    </div>
                )}
            </div>
        </div >
    );
};

export default MessageItem;
