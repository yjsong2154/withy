import React from 'react';
import { X } from 'lucide-react';

import { deleteParty } from '@/api/endpoints/party';

interface ChatHeaderProps {
    onClose: () => void;
    showCloseButton?: boolean;
    partyId: number;
    isHost: boolean;
}

const ChatHeader = ({ onClose, showCloseButton = true, partyId, isHost }: ChatHeaderProps) => {

    const handleLeaveParty = async () => {
        if (isHost) {
            if (confirm('정말 파티를 종료하시겠습니까? (방장 권한으로 파티가 삭제됩니다)')) {
                try {
                    await deleteParty(partyId);
                    // API 호출 성공 후 메시지 전송 (백그라운드에서 탭 닫기 등 처리)
                    chrome.runtime.sendMessage({ type: 'LEAVE_PARTY' });
                } catch (error) {
                    console.error('Failed to delete party:', error);
                    alert('파티 종료 중 오류가 발생했습니다.');
                }
            }
        } else {
            if (confirm('정말 파티를 나가시겠습니까?')) {
                chrome.runtime.sendMessage({ type: 'LEAVE_PARTY' });
            }
        }
    };

    return (
        <div className="flex items-center justify-between px-4 py-3 bg-[#050505] border-b border-gray-800">
            <div className="flex items-center gap-2">
                <div className="text-red-600">
                    <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5z" /></svg>
                </div>
                <h3 className="font-bold text-[16px] text-red-600 tracking-wide">라이브 채팅</h3>

                {/* 파티 나가기/종료 버튼 */}
                <button
                    onClick={handleLeaveParty}
                    className="ml-3 px-2 py-1 text-xs font-bold text-white bg-red-600 hover:bg-red-700 rounded transition-colors"
                >
                    {isHost ? '파티 종료' : '파티 나가기'}
                </button>
            </div>

            <div className="flex items-center gap-3">
                {/* Kept header close button for UX */}
                {showCloseButton && (
                    <button
                        onClick={onClose}
                        className="p-1 hover:bg-white/10 rounded-full transition-colors text-red-600"
                    >
                        <X size={18} />
                    </button>
                )}
            </div>
        </div>
    );
};

export default ChatHeader;
