import React, { useState, useEffect } from 'react';
import { Search, Send, X } from 'lucide-react';
import { getAvatarColor } from '@/utils/avatar';
import { useFriends } from '@/hooks/queries/useFriends';
import { useInviteFriend } from '@/hooks/queries/usePartyInvitation';

interface Friend {
    id: number;
    name: string;
    profileImageUrl: string | null;
    avatarColor: string;
    status: string;
    isInvited: boolean;
}

interface InviteModalProps {
    partyId: number;
    onClose: () => void;
}

const InviteModal = ({ partyId, onClose }: InviteModalProps) => {
    const { data: friendsData } = useFriends();
    const { mutate: inviteFriend, isPending: isInviting } = useInviteFriend();
    const [friends, setFriends] = useState<Friend[]>([]);
    const [searchTerm, setSearchTerm] = useState('');

    useEffect(() => {
        if (friendsData?.data) {
            const onlineFriends = friendsData.data
                .filter(f => f.status === 'ONLINE')
                .map(f => ({
                    id: f.userId,
                    name: f.nickname,
                    profileImageUrl: f.profileImageUrl,
                    avatarColor: getAvatarColor(f.nickname),
                    status: '온라인',
                    isInvited: false
                }));
            setFriends(onlineFriends);
        }
    }, [friendsData]);

    const handleInvite = (friendId: number) => {
        inviteFriend(
            { partyId, targetUserId: friendId },
            {
                onSuccess: () => {
                    setFriends(prev => prev.map(f =>
                        f.id === friendId ? { ...f, isInvited: true } : f
                    ));
                    // Optional: Show toast or success message
                    // console.log(`Friend ${friendId} invited successfully`);
                },
                onError: (error) => {
                    console.error('Failed to invite friend:', error);
                    // Optional: Show error toast
                }
            }
        );
    };

    const filteredFriends = friends.filter(f =>
        f.name.includes(searchTerm)
    );

    return (
        <div className="bg-[#050505] w-[400px] rounded-2xl shadow-2xl overflow-hidden animate-in zoom-in-95 duration-200 border border-gray-800">
            {/* Header */}
            <div className="flex items-center justify-between p-5 border-b border-gray-800">
                <h3 className="font-bold text-xl text-red-600">친구 초대</h3>
                <button onClick={onClose} className="p-1 hover:bg-white/10 rounded-full transition-colors text-gray-400 hover:text-white">
                    <X size={24} />
                </button>
            </div>

            {/* Search  */}
            <div className="p-5 pb-2">
                <div className="relative">
                    <Search className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-500" size={18} />
                    <input
                        type="text"
                        placeholder="친구 검색..."
                        value={searchTerm}
                        onChange={(e) => setSearchTerm(e.target.value)}
                        className="w-full bg-[#121212] border border-gray-700 rounded-xl pl-11 pr-4 py-3 text-sm text-gray-200 placeholder-gray-600 focus:outline-none focus:border-red-600/50 transition-colors"
                    />
                </div>
                <p className="text-xs text-gray-500 mt-3 ml-1">접속 중인 친구 {filteredFriends.length}명</p>
            </div>

            {/* Friend List */}
            <div className="max-h-[400px] overflow-y-auto px-2 custom-scrollbar [&::-webkit-scrollbar]:w-1.5 [&::-webkit-scrollbar-track]:bg-transparent [&::-webkit-scrollbar-thumb]:bg-gray-800 [&::-webkit-scrollbar-thumb]:rounded-full hover:[&::-webkit-scrollbar-thumb]:bg-gray-700">
                {filteredFriends.map((friend) => (
                    <div key={friend.id} className="flex items-center justify-between p-3 hover:bg-white/5 rounded-xl transition-colors mx-2 group">
                        <div className="flex items-center gap-3">
                            {friend.profileImageUrl ? (
                                <img
                                    src={friend.profileImageUrl}
                                    alt={friend.name}
                                    className="w-12 h-12 rounded-full object-cover ring-2 ring-transparent group-hover:ring-gray-700 transition-all"
                                />
                            ) : (
                                <div className={`relative w-12 h-12 rounded-full ${friend.avatarColor} flex items-center justify-center ring-2 ring-transparent group-hover:ring-gray-700 transition-all`}>
                                    <span className="text-white font-bold text-lg">{friend.name[0]}</span>
                                </div>
                            )}
                            <p className="absolute bottom-1 right-10 w-3.5 h-3.5 bg-green-500 border-2 border-[#050505] rounded-full z-10 translate-x-3 translate-y-1"></p>
                            <div>
                                <p className="font-bold text-gray-200 text-[15px]">{friend.name}</p>
                                <p className="text-xs text-gray-500 mt-0.5">{friend.status}</p>
                            </div>
                        </div>

                        <button
                            onClick={() => handleInvite(friend.id)}
                            disabled={friend.isInvited || isInviting}
                            className={`px-4 py-2 rounded-lg text-xs font-bold transition-all flex items-center gap-1.5 ${friend.isInvited
                                ? 'bg-gray-800 text-gray-400 cursor-not-allowed'
                                : 'bg-red-600 text-white hover:bg-red-500 shadow-lg shadow-red-600/20'
                                }`}
                        >
                            {friend.isInvited ? (
                                <>초대 완료</>
                            ) : (
                                <>
                                    <Send size={12} /> 초대
                                </>
                            )}
                        </button>
                    </div>
                ))}
                {filteredFriends.length === 0 && (
                    <div className="py-10 text-center text-gray-600 text-sm">
                        검색 결과가 없습니다.
                    </div>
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

export default InviteModal;
