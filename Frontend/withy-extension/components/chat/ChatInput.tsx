import React, { useState, useRef, useEffect } from 'react';
import { Send } from 'lucide-react';

interface ChatInputProps {
    onSendMessage: (text: string) => void;
}

const ChatInput = ({ onSendMessage }: ChatInputProps) => {
    const [inputText, setInputText] = useState('');
    const inputRef = useRef<HTMLInputElement>(null);

    useEffect(() => {
        const handleFocusCapture = (e: FocusEvent) => {
            const isNetflix = window.location.hostname.includes('netflix.com');
            if (!isNetflix) return;

            // 내 input이 활성화된 상태에서 다른 요소가 포커스를 가져가려 할 때
            if (inputRef.current && document.activeElement === inputRef.current && e.target !== inputRef.current) {
                console.log('[ChatInput] Focus steal attempt detected from:', e.target);
                e.stopPropagation();
                inputRef.current.focus();
                console.log('[ChatInput] Focus reclaimed via capture');
            }
        };

        // Capture phase에서 이벤트를 가로채서 처리
        document.addEventListener('focus', handleFocusCapture, true);
        return () => {
            document.removeEventListener('focus', handleFocusCapture, true);
        };
    }, []);

    useEffect(() => {
        const observer = new MutationObserver((mutations) => {
            mutations.forEach((mutation) => {
                if (mutation.attributeName === 'class') {
                    const target = mutation.target as HTMLElement;
                    const isIdle = target.classList.contains('idle-user');

                    // Idle 상태가 되었을 때 내 input이 포커스를 잃었다면 재탈환
                    if (isIdle) {
                        console.log('[ChatInput] Netflix Idle state detected via MutationObserver');
                        if (inputRef.current && document.activeElement !== inputRef.current) {
                            console.log('[ChatInput] Focus lost in Idle state. Reclaiming focus...');
                            inputRef.current.focus();
                        }
                    }
                }
            });
        });

        const playerView = document.querySelector('.watch-video--player-view');
        if (playerView) {
            observer.observe(playerView, { attributes: true, attributeFilter: ['class'] });
        }

        return () => {
            observer.disconnect();
        };
    }, []);

    // [Main World Communication] Listen for signals from netflix-player.content.ts
    useEffect(() => {
        const handleMainWorldMessage = (event: MessageEvent) => {
            if (event.source !== window) return;

            const message = event.data;
            if (!message || !message.type) return;

            if (message.type === 'WIDDY_NETFLIX_IDLE_STATE') {
                const { isIdle } = message.payload;
                console.log('[ChatInput] 📩 Main World Idle Signal:', isIdle);

                if (isIdle) {
                    // Idle state entered, check if we need to reclaim focus
                    if (inputRef.current && document.activeElement !== inputRef.current) {
                        console.log('[ChatInput] Focus lost -> Reclaiming via Main World Signal');
                        inputRef.current.focus();
                    }
                }
            }

            if (message.type === 'WIDDY_NETFLIX_FOCUS_CHANGED') {
                const { tagName, className, id, dataUia } = message.payload;
                // console.log('[ChatInput] 📩 Main World Focus Signal:', message.payload);

                // 넷플릭스 플레이어가 포커스를 가져갔는지 확인
                // data-uia="player" 또는 클래스에 inactive/passive 포함
                const isPlayer = dataUia === 'player' ||
                    (className && (className.includes('inactive') || className.includes('passive')));

                if (isPlayer) {
                    console.log('[ChatInput] Focus stolen by Player (Main World) -> Reclaiming...');
                    // 사용자가 의도적으로 플레이어를 클릭했을 수도 있지만, 
                    // 채팅을 입력 중이었다면 포커스를 유지하고 싶을 가능성이 높음
                    // 여기서는 일단 무조건 복구 시도 (또는 inputText가 있을 때만?)
                    // 사용자 경험상 입력창이 열려있으면 입력창 우선이 맞음
                    if (inputRef.current) {
                        inputRef.current.focus();
                    }
                }
            }
        };

        window.addEventListener('message', handleMainWorldMessage);
        return () => window.removeEventListener('message', handleMainWorldMessage);
    }, []);

    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        if (!inputText.trim()) return;
        onSendMessage(inputText);
        setInputText('');
        // 메시지 전송 후 포커스 유지
        setTimeout(() => {
            inputRef.current?.focus();
        }, 0);
    };

    // Prevent YouTube keyboard shortcuts from triggering while typing
    const handleKeyDown = (e: React.KeyboardEvent) => {
        e.stopPropagation();
    };

    const handleKeyUp = (e: React.KeyboardEvent) => {
        e.stopPropagation();
    };

    const handleBlur = (e: React.FocusEvent<HTMLInputElement>) => {
        // Netflix Idle 상태로 인한 포커스 유실 방지
        const isNetflix = window.location.hostname.includes('netflix.com');
        if (isNetflix && inputText.length > 0) {
            // 포커스가 body로 이동했거나(시스템 회수), video로 이동했는지 확인
            // e.relatedTarget이 null이면 body로 이동한 경우가 많음
            const target = e.relatedTarget as HTMLElement;
            const lostToBodyOrVideo = !target || target === document.body || target.tagName === 'VIDEO';

            if (lostToBodyOrVideo) {
                // console.log('[ChatInput] Netflix Idle focus loss detected, reclaiming focus...');
                setTimeout(() => {
                    // 여전히 body나 video에 포커스가 있다면 복구
                    const active = document.activeElement as HTMLElement;
                    if (!active || active === document.body || active.tagName === 'VIDEO') {
                        inputRef.current?.focus();
                    }
                }, 50);
            }
        }
    };

    return (
        <div className="p-4 bg-[#050505] border-t border-gray-800">
            <form onSubmit={handleSubmit} className="flex items-center gap-2">
                <div className="flex-1">
                    <input
                        ref={inputRef}
                        type="text"
                        value={inputText}
                        onChange={(e) => setInputText(e.target.value)}
                        onKeyDown={handleKeyDown}
                        onKeyUp={handleKeyUp}
                        onBlur={handleBlur}
                        placeholder="메시지 입력..."
                        className="w-full pl-4 pr-4 py-3 bg-[#1F1F1F] border border-gray-700 rounded-xl text-[15px] focus:outline-none focus:border-[#CC0000] focus:bg-[#252525] transition-all placeholder-gray-500 text-gray-200"
                    />
                </div>
                <button
                    type="submit"
                    disabled={!inputText.trim()}
                    className="flex-shrink-0 flex items-center gap-1.5 px-5 py-3 bg-[#CC0000] text-white rounded-xl hover:bg-[#aa0000] transition-all shadow-sm active:scale-95 disabled:opacity-50 disabled:bg-[#333] disabled:text-gray-500 disabled:active:scale-100"
                >
                    <Send size={18} />
                </button>
            </form>
        </div>
    );
};

export default ChatInput;
