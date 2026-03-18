/**
 * useChat Hook
 * 
 * 채팅 메시지 송수신을 위한 React Hook
 * 백그라운드 WebSocket을 통해 메시지를 송수신합니다.
 */

import { useState, useEffect, useCallback } from 'react';
import { wsBridge } from '@/lib/messaging/WebSocketBridge';
import type { ChatMessageResponse } from '@/types/websocket/chat';

export interface UseChatReturn {
    /** 채팅 메시지 목록 */
    messages: ChatMessageResponse[];
    /** 메시지 전송 함수 */
    sendMessage: (content: string) => Promise<void>;
    /** 에러 메시지 */
    error: string | null;
    /** 에러 초기화 */
    clearError: () => void;
    /** 메시지 목록 초기화 */
    clearMessages: () => void;
    /** 채팅 기록 영구 삭제 */
    clearChatHistory: () => Promise<void>;
}

/**
 * 채팅 메시지 송수신 Hook
 */
interface UseChatOptions {
    /**
     * 채팅 메시지 수신 여부
     * @default true
     */
    subscribe?: boolean;
}

/**
 * 채팅 메시지 송수신 Hook
 */
export const useChat = ({ subscribe = true }: UseChatOptions = {}): UseChatReturn => {
    const [messages, setMessages] = useState<ChatMessageResponse[]>([]);
    const [error, setError] = useState<string | null>(null);

    useEffect(() => {
        // 1. 저장된 채팅 기록 로드
        chrome.storage.local.get(['chat_history'], (result) => {
            const history = result.chat_history as ChatMessageResponse[] | undefined;
            if (history) {
                // console.log('📂 저장된 채팅 기록 로드:', history.length);
                setMessages(history);
            }
        });

        // subscribe가 false이면 리스너를 등록하지 않음
        if (!subscribe) return;

        // 2. 실시간 채팅 메시지 수신 리스너 등록
        const unsubscribe = wsBridge.onChatReceived((message) => {
            // console.log('📨 useChat: 메시지 수신', message.payload);
            setMessages((prev) => {
                const existingIndex = prev.findIndex(m => m.id === message.payload.id);
                if (existingIndex !== -1) {
                    // 기존 메시지 업데이트
                    const newMessages = [...prev];
                    newMessages[existingIndex] = message.payload;
                    return newMessages;
                }
                // 새 메시지 추가
                return [...prev, message.payload];
            });
        });

        return () => {
            unsubscribe();
        };
    }, [subscribe]);

    const sendMessage = useCallback(async (content: string) => {
        try {
            const success = await wsBridge.sendChatMessage(content, 'CHAT');
            if (!success) throw new Error('메시지 전송 실패');
            setError(null);
        } catch (error) {
            // console.error('❌ useChat: 메시지 전송 실패', error);
            setError(error instanceof Error ? error.message : '메시지 전송 실패');
        }
    }, []);

    const clearError = useCallback(() => setError(null), []);

    const clearMessages = useCallback(() => setMessages([]), []);

    const clearChatHistory = useCallback(async () => {
        try {
            const success = await wsBridge.sendClearChatRequest();
            if (success) {
                setMessages([]); // 로컬 상태도 초기화
            }
        } catch (error) {
            // console.error('❌ 채팅 기록 삭제 실패:', error);
        }
    }, []);

    return {
        messages,
        sendMessage,
        error,
        clearError,
        clearMessages,
        clearChatHistory,
    };
};
