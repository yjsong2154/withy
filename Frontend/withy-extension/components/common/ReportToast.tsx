import React, { useEffect } from 'react';
import { CheckCircle } from 'lucide-react';

interface ReportToastProps {
    nickname: string;
    onClose: () => void;
    duration?: number; // 밀리초 단위, 기본값 3000ms (3초)
}

const ReportToast = ({ nickname, onClose, duration = 3000 }: ReportToastProps) => {
    useEffect(() => {
        const timer = setTimeout(() => {
            onClose();
        }, duration);

        return () => clearTimeout(timer);
    }, [duration, onClose]);

    return (
        <div className="fixed bottom-6 right-6 z-[9999] animate-in slide-in-from-bottom-5 fade-in duration-300">
            <div className="bg-white rounded-xl shadow-2xl border border-gray-100 overflow-hidden min-w-[280px] max-w-[400px]">
                <div className="flex items-center gap-3 px-5 py-4">
                    <div className="flex-shrink-0">
                        <CheckCircle className="text-green-500" size={24} />
                    </div>
                    <div className="flex-1">
                        <p className="text-gray-800 font-medium text-sm">
                            <span className="font-bold text-gray-900">{nickname}</span>이 신고되었습니다
                        </p>
                    </div>
                </div>
                {/* Progress bar */}
                <div className="h-1 bg-gray-100 relative overflow-hidden">
                    <div
                        className="h-full bg-gradient-to-r from-green-400 to-green-500 absolute top-0 left-0 animate-shrink"
                        style={{
                            animation: `shrink ${duration}ms linear forwards`
                        }}
                    />
                </div>
            </div>

            <style>{`
                @keyframes shrink {
                    from {
                        width: 100%;
                    }
                    to {
                        width: 0%;
                    }
                }
                
                @keyframes slide-in-from-bottom-5 {
                    from {
                        transform: translateY(20px);
                    }
                    to {
                        transform: translateY(0);
                    }
                }
                
                @keyframes fade-in {
                    from {
                        opacity: 0;
                    }
                    to {
                        opacity: 1;
                    }
                }
                
                .animate-in {
                    animation-fill-mode: both;
                }
                
                .slide-in-from-bottom-5 {
                    animation-name: slide-in-from-bottom-5;
                }
                
                .fade-in {
                    animation-name: fade-in;
                }
                
                .duration-300 {
                    animation-duration: 300ms;
                }
                
                .animate-shrink {
                    animation-name: shrink;
                }
            `}</style>
        </div>
    );
};

export default ReportToast;
