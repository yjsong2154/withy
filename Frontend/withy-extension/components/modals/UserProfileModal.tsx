import React from 'react';
import { X, UserPlus, Ban, Lightbulb } from 'lucide-react';
import { useQueryClient } from '@tanstack/react-query';
import { useUserProfile } from '@/hooks/queries/useUserProfile';
import { useFriendRequest } from '@/hooks/queries/useFriendRequest';
import { blockUser } from '@/api/endpoints/user';
import AlertModal from './AlertModal';

interface UserProfileModalProps {
    userId: number;
    onClose: () => void;
}

const UserProfileModal = ({ userId, onClose }: UserProfileModalProps) => {
    const { data: userProfileData, isLoading, error } = useUserProfile(userId);
    const { mutate: requestFriend } = useFriendRequest();
    const queryClient = useQueryClient();

    const [alertState, setAlertState] = React.useState<{ isOpen: boolean; message: string }>({
        isOpen: false,
        message: '',
    });

    const showAlert = (message: string) => {
        setAlertState({ isOpen: true, message });
    };

    const closeAlert = () => {
        setAlertState({ ...alertState, isOpen: false });
    };

    const user = userProfileData?.data;

    // Loading State
    if (isLoading) {
        return (
            <div className="bg-white w-[340px] rounded-3xl shadow-2xl overflow-hidden relative p-8 flex items-center justify-center min-h-[400px]">
                <div className="flex flex-col items-center">
                    <div className="w-8 h-8 border-4 border-blue-500 border-t-transparent rounded-full animate-spin mb-4"></div>
                    <p className="text-gray-500">프로필 불러오는 중...</p>
                </div>
            </div>
        );
    }

    // Error State
    if (error || !user) {
        console.error('User Profile API Error:', error);
        return (
            <div className="bg-white w-[340px] rounded-3xl shadow-2xl overflow-hidden relative p-8 flex items-center justify-center min-h-[400px]">
                <div className="flex flex-col items-center text-center">
                    <p className="text-red-500 mb-2 font-bold">프로필 로드 실패</p>
                    <p className="text-gray-500 text-sm mb-4 max-w-[250px] break-words">
                        {error instanceof Error ? error.message : '알 수 없는 오류가 발생했습니다.'}
                    </p>
                    <button onClick={onClose} className="px-4 py-2 bg-gray-100 rounded-full text-gray-600 hover:bg-gray-200 transaction-colors">
                        닫기
                    </button>
                </div>
            </div>
        );
    }

    const displayName = user.nickname || "알 수 없음";
    const statusText = user.status === 'ONLINE' ? '활동 중' : (user.status === 'OFFLINE' ? '오프라인' : "알 수 없음");
    const profileImage = user.profileImageUrl;

    const handleBlock = async () => {
        try {
            await blockUser(userId);
            // console.log("차단되었습니다");
            await queryClient.invalidateQueries({ queryKey: ['blockedUsers'] });
            onClose();
        } catch (error) {
            console.error("차단 실패:", error);
        }
    };

    return (
        <div className="bg-black w-[340px] rounded-3xl shadow-2xl overflow-hidden animate-in zoom-in-95 duration-200 relative">
            {/* Header Gradient */}
            <div className="h-28 bg-gradient-to-r from-red-900 to-red-600 relative">
                <button onClick={onClose} className="absolute top-4 right-4 p-1 bg-white/20 hover:bg-white/30 rounded-full text-white transition-colors">
                    <X size={20} />
                </button>
            </div>

            {/* Avatar (Overlapping) */}
            <div className="absolute top-14 left-1/2 -translate-x-1/2">
                <div className="w-24 h-24 rounded-full border-4 border-white overflow-hidden bg-gray-200 shadow-md flex items-center justify-center">
                    {profileImage ? (
                        <img src={profileImage} alt={displayName} className="w-full h-full object-cover" />
                    ) : (
                        <span className="text-3xl font-bold text-gray-400">{displayName[0]}</span>
                    )}
                </div>
            </div>

            {/* Content */}
            <div className="pt-14 pb-6 px-6 text-center">
                <h2 className="text-2xl font-bold text-white">{displayName}</h2>
                <p className={`text-sm mt-1 ${user.status === 'ONLINE' ? 'text-white font-medium' : 'text-gray-400'}`}>{statusText}</p>

                {/* Actions */}
                <div className="space-y-3 mt-8">
                    <button
                        onClick={() => {
                            requestFriend({ receiverId: userId }, {
                                onSuccess: () => {
                                    showAlert('친구 신청을 보냈습니다.');
                                    // onClose(); // 알림 확인 후 닫는게 자연스러울 수 있음
                                },
                                onError: (error) => {
                                    console.error('친구 신청 실패:', error);
                                    showAlert('친구 신청 실패:\n' + error.message);
                                }
                            });
                        }}
                        className="w-full py-3 bg-gradient-to-r from-red-900 to-red-600 text-white font-bold rounded-full hover:scale-[1.02] transition-all flex items-center justify-center gap-2">
                        <UserPlus size={18} /> 친구 요청
                    </button>
                    <button
                        onClick={handleBlock}
                        className="w-full py-3 bg-black border border-red-500 text-red-500 font-bold rounded-full hover:bg-gray-900 transition-all flex items-center justify-center gap-2"
                    >
                        <Ban size={18} /> 사용자 차단
                    </button>
                </div>

                {/* Footer Tip */}
                <div className="mt-6 bg-yellow-50 rounded-xl p-4 text-left flex gap-3 border border-yellow-100">
                    <Lightbulb className="text-amber-500 flex-shrink-0" size={16} />
                    <p className="text-xs text-stone-600 leading-relaxed">
                        <span className="font-bold text-amber-600">팁:</span> 부적절한 행동을 하는 사용자는 신고하거나 차단할 수 있습니다.
                    </p>
                </div>
            </div>
            {/* Alert Modal */}
            {/* createPortal을 사용하면 더 좋겠지만, 여기선 간단히 렌더링 */}
            <AlertModal
                isOpen={alertState.isOpen}
                message={alertState.message}
                onClose={() => {
                    closeAlert();
                    if (alertState.message === '친구 신청을 보냈습니다.') {
                        onClose(); // 성공 시 모달도 닫기
                    }
                }}
            />
        </div>
    );
};

export default UserProfileModal;
