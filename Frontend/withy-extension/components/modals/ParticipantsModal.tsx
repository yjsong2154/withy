import React, { useEffect } from 'react';
import { Crown, Shield, X, Loader2, AlertCircle } from 'lucide-react';
import { getAvatarColor } from '@/utils/avatar';
import { useParticipants } from '@/hooks/queries/useParticipants';

interface ParticipantsModalProps {
    onClose: () => void;
    partyId: number;
}

const ParticipantsModal = ({ onClose, partyId }: ParticipantsModalProps) => {
    // useParticipants 훅 사용
    const { data, isLoading, error } = useParticipants(partyId);

    // API 응답 콘솔에 출력
    useEffect(() => {
        // console.log('=== useParticipants API 호출 결과 ===');
        // console.log('로딩 상태:', isLoading);
        // console.log('에러:', error);
        // console.log('데이터:', data);
        if (data?.data) {
            // console.log('참여자 목록:', data.data);
        }
    }, [data, isLoading, error]);

    // 역할에 따른 한글 표시
    const getRoleText = (role: string) => {
        switch (role) {
            case 'HOST':
                return '파티장';
            case 'MANAGER':
                return '매니저';
            case 'GUEST':
            default:
                return '참여자';
        }
    };

    // 로딩 상태
    if (isLoading) {
        return (
            <div className="bg-[#050505] w-[400px] rounded-2xl shadow-2xl overflow-hidden animate-in zoom-in-95 duration-200 border border-gray-800">
                <div className="flex items-center justify-between p-5 border-b border-gray-800">
                    <h3 className="font-bold text-xl text-red-600">참여자 목록</h3>
                    <button onClick={onClose} className="p-1 hover:bg-white/10 rounded-full transition-colors text-gray-400 hover:text-white">
                        <X size={24} />
                    </button>
                </div>
                <div className="flex flex-col items-center justify-center py-20">
                    <Loader2 size={48} className="text-red-600 animate-spin mb-4" />
                    <p className="text-gray-400 font-medium">참여자 목록을 불러오는 중...</p>
                </div>
            </div>
        );
    }

    // 에러 상태
    if (error) {
        return (
            <div className="bg-[#050505] w-[400px] rounded-2xl shadow-2xl overflow-hidden animate-in zoom-in-95 duration-200 border border-gray-800">
                <div className="flex items-center justify-between p-5 border-b border-gray-800">
                    <h3 className="font-bold text-xl text-red-600">참여자 목록</h3>
                    <button onClick={onClose} className="p-1 hover:bg-white/10 rounded-full transition-colors text-gray-400 hover:text-white">
                        <X size={24} />
                    </button>
                </div>
                <div className="flex flex-col items-center justify-center py-16 px-6">
                    <div className="w-16 h-16 bg-red-900/20 rounded-full flex items-center justify-center mb-4">
                        <AlertCircle size={32} className="text-red-500" />
                    </div>
                    <h4 className="font-bold text-lg text-gray-200 mb-2">오류가 발생했습니다</h4>
                    <p className="text-sm text-gray-500 text-center mb-1">
                        참여자 목록을 불러오는 중 문제가 발생했습니다.
                    </p>
                    <p className="text-xs text-red-400 bg-red-900/10 px-3 py-2 rounded-lg mt-3 max-w-full break-words border border-red-900/20">
                        {error.message || '알 수 없는 오류'}
                    </p>
                </div>
                <div className="p-5 border-t border-gray-800">
                    <button
                        onClick={onClose}
                        className="w-full py-3.5 bg-gray-800 text-gray-300 font-bold rounded-xl hover:bg-gray-700 transition-colors"
                    >
                        닫기
                    </button>
                </div>
            </div>
        );
    }

    const participants = data?.data?.filter(p => p.status !== 'BANNED') || [];

    return (
        <div className="bg-[#050505] w-[400px] rounded-2xl shadow-2xl overflow-hidden animate-in zoom-in-95 duration-200 border border-gray-800">
            {/* Header */}
            <div className="flex items-center justify-between p-5 border-b border-gray-800">
                <h3 className="font-bold text-xl text-red-600">참여자 목록</h3>
                <button onClick={onClose} className="p-1 hover:bg-white/10 rounded-full transition-colors text-gray-400 hover:text-white">
                    <X size={24} />
                </button>
            </div>

            {/* Count */}
            <div className="px-5 py-3 bg-[#0a0a0a] border-b border-gray-800">
                <p className="text-xs text-gray-400">총 {participants.length}명 참여 중</p>
            </div>

            {/* List */}
            <div className="max-h-[400px] overflow-y-auto px-2 custom-scrollbar">
                {participants.length === 0 ? (
                    <div className="flex flex-col items-center justify-center py-12">
                        <p className="text-gray-600 text-sm">참여자가 없습니다</p>
                    </div>
                ) : (
                    participants.map((participant) => {
                        const avatarColor = getAvatarColor(participant.userId.toString());
                        const roleText = getRoleText(participant.role);
                        const displayNickname = participant.nickname || '알 수 없음';

                        return (
                            <div key={participant.userId} className="flex items-center justify-between p-3 hover:bg-white/5 rounded-xl transition-colors mx-2 group">
                                <div className="flex items-center gap-3">
                                    <div className={`relative w-12 h-12 rounded-full ${avatarColor} flex items-center justify-center ring-2 ring-transparent group-hover:ring-gray-700 transition-all`}>
                                        {/* 프로필 이미지가 있으면 표시, 없으면 이니셜 */}
                                        {participant.profileImage ? (
                                            <img
                                                src={participant.profileImage}
                                                alt={displayNickname}
                                                className="w-full h-full rounded-full object-cover"
                                            />
                                        ) : (
                                            <span className="text-white font-bold text-lg">
                                                {displayNickname[0]}
                                            </span>
                                        )}

                                        {/* Online Status Dot - status가 JOINED일 때만 표시 */}
                                        {participant.status === 'JOINED' && (
                                            <span className="absolute bottom-0 right-0 w-3.5 h-3.5 bg-green-500 border-2 border-[#050505] rounded-full"></span>
                                        )}
                                    </div>
                                    <div className="flex flex-col">
                                        <div className="flex items-center gap-1.5">
                                            <span className="font-bold text-gray-200 text-[15px]">{displayNickname}</span>
                                            {participant.role === 'HOST' && <Crown size={14} className="text-yellow-500 fill-yellow-500" />}
                                            {participant.role === 'MANAGER' && <Shield size={14} className="text-blue-500 fill-blue-500" />}
                                        </div>
                                        <p className="text-xs text-gray-500 mt-0.5">{roleText}</p>
                                    </div>
                                </div>
                            </div>
                        );
                    })
                )}
            </div>

            {/* Footer Button */}
            <div className="p-5 border-t border-gray-800">
                <button
                    onClick={onClose}
                    className="w-full py-3.5 bg-gray-800 text-gray-300 font-bold rounded-xl hover:bg-gray-700 transition-colors"
                >
                    닫기
                </button>
            </div>
        </div>
    );
};

export default ParticipantsModal;
