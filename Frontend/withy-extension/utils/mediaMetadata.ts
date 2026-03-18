export type Platform = 'youtube' | 'netflix' | 'unknown';

export interface MediaMetadata {
  title?: string;
  contentId?: string;
  finalUrl?: string;
  genres?: string[];
  platform: Platform;
}

export const detectPlatform = (url: string): Platform => {
  if (url.includes('youtube.com') || url.includes('youtu.be')) return 'youtube';
  if (url.includes('netflix.com')) return 'netflix';
  return 'unknown';
};

export const parseYoutube = async (url: string): Promise<MediaMetadata> => {
  // 1. Video ID Extraction
  const regExp = /^.*((youtu.be\/)|(v\/)|(\/u\/\w\/)|(embed\/)|(watch\?))\??v?=?([^#&?]*).*/;
  const match = url.match(regExp);
  const videoId = (match && match[7].length === 11) ? match[7] : null;

  if (!videoId) {
    throw new Error('Invalid YouTube URL');
  }

  // 2. Fetch Page for Title
  const response = await fetch(`https://www.youtube.com/watch?v=${videoId}`, {
    headers: { 'Accept-Language': 'ko-KR' }
  });
  const html = await response.text();
  const parser = new DOMParser();
  const doc = parser.parseFromString(html, 'text/html');

  const ogTitle = doc.querySelector('meta[property="og:title"]')?.getAttribute('content');
  const titleTag = doc.querySelector('title')?.textContent?.replace(' - YouTube', '');
  const contentTitle = ogTitle || titleTag || '';

  return {
    title: contentTitle.trim(),
    contentId: videoId,
    platform: 'youtube'
  };
};

export const parseNetflix = async (watchUrl: string): Promise<MediaMetadata> => {
  // 1. Convert to Title URL
  const titleUrl = watchUrl.replace(/\/watch\/(\d+).*/, '/title/$1');

  // 2. Fetch Page
  const response = await fetch(titleUrl, {
    headers: {
      'Accept-Language': 'ko-KR,ko;q=0.9'
    }
  });
  const html = await response.text();
  const parser = new DOMParser();
  const doc = parser.parseFromString(html, 'text/html');

  // 3. Title Extraction
  const h1 = doc.querySelector('h1')?.textContent?.trim();
  const ogTitle = doc.querySelector('meta[property="og:title"]')?.getAttribute('content')?.split(' | ')[0]?.trim();
  const contentTitle = h1 || ogTitle || 'Untitled';

  // 4. ID Extraction
  const canonicalUrl = doc.querySelector('link[rel="canonical"]')?.getAttribute('href') || response.url;
  const idMatch = canonicalUrl.match(/\/title\/(\d+)/);
  const contentId = idMatch ? idMatch[1] : canonicalUrl.split('/').filter(Boolean).pop()?.split('?')[0];

  // 5. Genres Extraction
  const genres: string[] = [];
  doc.querySelectorAll('meta[property="video:tag"]').forEach((el) => {
    const tag = el.getAttribute('content');
    if (tag) genres.push(tag);
  });

  return {
    title: contentTitle,
    contentId: contentId,
    finalUrl: canonicalUrl,
    genres: genres.length > 0 ? genres : undefined,
    platform: 'netflix'
  };
};
