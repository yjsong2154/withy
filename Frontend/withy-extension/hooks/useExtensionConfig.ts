import { useState, useEffect } from 'react';
import { getStoredConfig, ExtensionConfig } from '@/utils/storage';

interface UseExtensionConfigResult extends ExtensionConfig {
  isLoading: boolean;
  reloadConfig: () => Promise<void>;
}

/**
 * 확장 프로그램 설정(토큰, 파티ID, 유저ID)을 로드하는 Hook
 */
export const useExtensionConfig = (): UseExtensionConfigResult => {
  const [config, setConfig] = useState<ExtensionConfig>({
    authToken: null,
    partyId: null,
    userId: null
  });
  const [isLoading, setIsLoading] = useState(true);

  const loadConfig = async () => {
    setIsLoading(true);
    const data = await getStoredConfig();
    setConfig(data);
    setIsLoading(false);
  };

  useEffect(() => {
    loadConfig();

    // 스토리지 변경 감지 (선택 사항)
    const handleStorageChange = (changes: { [key: string]: chrome.storage.StorageChange }) => {
      if (changes.authToken || changes.partyId || changes.userId) {
        loadConfig();
      }
    };

    chrome.storage.onChanged.addListener(handleStorageChange);
    return () => {
      chrome.storage.onChanged.removeListener(handleStorageChange);
    };
  }, []);

  return {
    ...config,
    isLoading,
    reloadConfig: loadConfig
  };
};
