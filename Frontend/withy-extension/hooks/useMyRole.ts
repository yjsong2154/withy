import { useParticipants } from './queries/useParticipants';
import { ParticipantRole } from '@/types/party';
import { useMemo, useState, useEffect } from 'react';

export const useMyRole = (partyId: number) => {
    const [currentUserId, setCurrentUserId] = useState<number | null>(null);

    useEffect(() => {
        chrome.storage.local.get(['userId'], (result) => {
            if (result.userId) {
                // console.log('[useMyRole] Loaded userId from storage:', result.userId);
                setCurrentUserId(Number(result.userId));
            } else {
                // console.warn('[useMyRole] userID not found in storage');
            }
        });
    }, []);

    const { data: participantsData } = useParticipants(partyId);

    const myRole = useMemo<ParticipantRole>(() => {
        if (!participantsData?.data || !currentUserId) return 'GUEST';

        const me = participantsData.data.find(p => p.userId === currentUserId);
        return me?.role || 'GUEST';
    }, [participantsData, currentUserId]);

    const isHost = myRole === 'HOST';

    return { myRole, isHost, currentUserId };
};
