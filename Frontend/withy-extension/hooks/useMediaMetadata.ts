import { useState, useCallback } from 'react';
import { MediaMetadata, Platform, detectPlatform, parseYoutube, parseNetflix } from '../utils/mediaMetadata';



interface UseMediaMetadataResult {
  metadata: MediaMetadata | null;
  loading: boolean;
  error: string | null;
  fetchMetadata: (url: string) => Promise<void>;
  reset: () => void;
}

export function useMediaMetadata(): UseMediaMetadataResult {
  const [metadata, setMetadata] = useState<MediaMetadata | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const reset = useCallback(() => {
    setMetadata(null);
    setLoading(false);
    setError(null);
  }, []);

  const fetchMetadata = useCallback(async (url: string) => {
    if (!url) return;

    setLoading(true);
    setError(null);

    const platform = detectPlatform(url);

    try {
      if (platform === 'youtube') {
        const result = await parseYoutube(url);
        setMetadata(result);
      } else if (platform === 'netflix') {
        const result = await parseNetflix(url);
        setMetadata(result);
      } else {
        setError('Unsupported platform');
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An unknown error occurred');
    } finally {
      setLoading(false);
    }
  }, []);

  return { metadata, loading, error, fetchMetadata, reset };
}
