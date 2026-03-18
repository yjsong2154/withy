import React from 'react';
import { UserPlus, Users, Settings } from 'lucide-react';
import { getPartyDetail } from '../../api/endpoints/party';

import { useParticipants } from '@/hooks/queries/useParticipants';

interface ActionButtonsProps {
    partyId: number;
    onOpenModal: (modal: 'invite' | 'participants' | 'settings') => void;
}

const ActionButtons = ({ partyId, onOpenModal }: ActionButtonsProps) => {
    const [isHost, setIsHost] = React.useState(false);
    const { data: participantsData } = useParticipants(partyId);

    React.useEffect(() => {
        // 초기 로드
        chrome.storage.local.get(['userRole'], (result) => {
            if (result.userRole === 'Host') {
                setIsHost(true);
            } else {
                setIsHost(false);
            }
        });

        // 변경 감지
        const handleStorageChange = (changes: { [key: string]: chrome.storage.StorageChange }) => {
            if (changes.userRole) {
                if (changes.userRole.newValue === 'Host') {
                    setIsHost(true);
                } else {
                    setIsHost(false);
                }
            }
        };

        chrome.storage.onChanged.addListener(handleStorageChange);
        return () => chrome.storage.onChanged.removeListener(handleStorageChange);
    }, []);

    const participantCount = participantsData?.data?.filter(p => p.status !== 'BANNED').length || 0;

    return (
        <div className="flex gap-2 p-3 bg-[#050505] border-b border-gray-800 overflow-x-auto scrollbar-hide">
            <button
                onClick={() => onOpenModal('invite')}
                className="flex items-center gap-2 px-3 py-1.5 bg-[#CC0000] border border-transparent rounded text-white hover:bg-[#aa0000] transition-colors text-xs font-bold whitespace-nowrap"
            >
                <UserPlus size={14} className="text-white" /> 초대하기
            </button>
            <button
                onClick={() => onOpenModal('participants')}
                className="flex items-center gap-2 px-3 py-1.5 bg-[#CC0000] border border-transparent rounded text-white hover:bg-[#aa0000] transition-colors text-xs font-bold whitespace-nowrap"
            >
                <Users size={14} className="text-white" /> 참여자 {participantCount}명
            </button>
            {/* 
                Conditionally render "Party Settings" button.
                Only visible if the user is a 'Host'.
            */}
            {isHost && (
                <button
                    onClick={() => onOpenModal('settings')}
                    className="flex items-center gap-2 px-3 py-1.5 bg-[#CC0000] border border-transparent rounded text-white hover:bg-[#aa0000] transition-colors text-xs font-bold whitespace-nowrap"
                >
                    <Settings size={14} className="text-white" /> 파티 설정
                </button>
            )}
        </div>
    );
};

export default ActionButtons;
