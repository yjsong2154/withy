import { useState, useEffect } from 'react';
import { getParticipants } from '@/api/endpoints/party';

/**
 * Hook to synchronize the user's role (Host vs User) based on the party participant list.
 * 
 * @param partyId - Determine the role for this party
 * @param userId - The current user's ID
 * @returns Object containing sync status and loading state
 */
export const useRoleSync = (partyId: number | null, userId: number | null) => {
  const [isSynced, setIsSynced] = useState(false);
  const [isLoading, setIsLoading] = useState(false);

  useEffect(() => {
    // Only proceed if we have valid IDs
    if (!partyId || !userId) {
      setIsSynced(false);
      return;
    }

    const syncRole = async () => {
      setIsLoading(true);
      try {
        // Fetch all participants to find the current user's role
        const response = await getParticipants(partyId);
        const myStats = response.data.find(p => p.userId === userId);

        // Determine role: If API says 'HOST', believe it. 
        // Default to 'USER' if not found or not host.
        const role = myStats?.role === 'HOST' ? 'Host' : 'USER';

        // Persist to local storage so other components (like ActionButtons) can read it synchronously
        await chrome.storage.local.set({ userRole: role });

        // console.log(`✅ [useRoleSync] Role synced: ${role} (Party: ${partyId}, User: ${userId})`);
        setIsSynced(true);
      } catch (e) {
        // console.error("❌ [useRoleSync] Failed to sync role:", e);
        // Even on failure, we might want to mark as synced to prevent blocking UI forever,
        // or handle error state explicitly. For now, we leave isSynced as false 
        // or set it to true to allow fallback to default role? 
        // Let's keep it false if critical, or true if we accept 'USER' as default.
        // Assuming 'USER' default is safe:
        await chrome.storage.local.set({ userRole: 'USER' });
        setIsSynced(true);
      } finally {
        setIsLoading(false);
      }
    };

    syncRole();
  }, [partyId, userId]);

  return { isSynced, isLoading };
};
