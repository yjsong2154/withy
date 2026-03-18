/**
 * Storage Utility
 * 
 * Chrome Extension Storage 접근을 위한 유틸리티 함수들입니다.
 * 환경 변수 대신 스토리지에서 값을 가져올 때 사용합니다.
 */

export interface ExtensionConfig {
  authToken: string | null;
  partyId: number | null;
  userId: number | null;
}

/**
 * 스토리지에서 인증 토큰을 가져옵니다.
 */
export const getStoredToken = async (): Promise<string | null> => {
  try {
    const result = await chrome.storage.local.get(['authToken']);
    return (result.authToken as string) || null;
  } catch (error) {
    // console.error('Failed to get auth token from storage:', error);
    return null;
  }
};

/**
 * 스토리지에서 파티 ID를 가져옵니다.
 */
export const getStoredPartyId = async (): Promise<number | null> => {
  try {
    const result = await chrome.storage.local.get(['partyId']);
    return result.partyId ? Number(result.partyId) : null;
  } catch (error) {
    // console.error('Failed to get party ID from storage:', error);
    return null;
  }
};

/**
 * 스토리지에서 유저 ID를 가져옵니다.
 */
export const getStoredUserId = async (): Promise<number | null> => {
  try {
    const result = await chrome.storage.local.get(['userId']);
    return result.userId ? Number(result.userId) : null;
  } catch (error) {
    // console.error('Failed to get user ID from storage:', error);
    return null;
  }
};

/**
 * 모든 설정값을 한 번에 가져옵니다.
 */
export const getStoredConfig = async (): Promise<ExtensionConfig> => {
  try {
    const result = await chrome.storage.local.get(['authToken', 'partyId', 'userId']);
    return {
      authToken: (result.authToken as string) || null,
      partyId: result.partyId ? Number(result.partyId) : null,
      userId: result.userId ? Number(result.userId) : null
    };
  } catch (error) {
    // console.error('Failed to get config from storage:', error);
    return { authToken: null, partyId: null, userId: null };
  }
};

/**
 * 유효한 세션(토큰, 파티 ID, 유저 ID)이 있는지 확인합니다.
 */
export const hasValidSession = async (): Promise<boolean> => {
  const config = await getStoredConfig();
  return !!(config.authToken && config.partyId && config.userId);
};
