export default defineContentScript({
  matches: ['*://localhost/*', 'https://3.36.95.236.nip.io/*', '*://watchwithwithy.vercel.app/*'],
  main() {
    // console.log('🔗 Widdy Extension Content Script Loaded');

    // 웹사이트로부터의 동기화 메시지 수신
    window.addEventListener('WIDDY_EXTENSION_SYNC', async (event: any) => {
      console.log('📥 [WiddyContent] Received sync event:', event.detail);

      const { token, partyId, userId } = event.detail;

      try {
        // 기존 저장된 데이터 확인 (채팅 기록 삭제 여부 판단)
        const storage = await chrome.storage.local.get(['partyId']);
        const currentPartyId = storage.partyId;

        // 파티가 변경되었거나, 파티 ID가 없는 경우(대기방 루트 등) 채팅 기록 삭제
        if (currentPartyId !== partyId || !partyId) {
          // console.log('🧹 Clearing chat history (Party changed or exited)', { from: currentPartyId, to: partyId });
          await chrome.storage.local.remove('chat_history');
        }

        if (token && partyId && userId) {
          // Chrome Storage에 저장
          await chrome.storage.local.set({
            authToken: token,
            partyId: parseInt(partyId),
            userId: parseInt(userId),
            lastSynced: new Date().toISOString()
          });

          // console.log('✅ Auth data synced to extension storage');

          // 성공 메시지를 웹사이트로 다시 보낼 수도 있음 (선택사항)
          window.dispatchEvent(new CustomEvent('WIDDY_EXTENSION_SYNC_COMPLETE', {
            detail: { success: true }
          }));

        } else {
          // 정보가 불충분하거나 파티를 나간 경우 (예: /waiting-room/ 진입)
          // 선택적으로 파티 정보만 지울 수도 있음
          if (!partyId) {
            // console.log('👋 Party ID missing, clearing extension party state...');
            await chrome.storage.local.remove(['partyId', 'authToken', 'userId']);
          } else {
            // console.warn('⚠️ Missing required data in sync event (Partially synced)');
          }
        }

      } catch (error) {
        // console.error('❌ Failed to handle extension sync:', error);
      }
    });
  },
});
