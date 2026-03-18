import React from 'react';
import { AlertTriangle } from 'lucide-react';

interface WarningMessageProps {
    /** 스포일러 포함 여부 */
    isSpoiler: boolean;
    /** 비속어 포함 여부 */
    isProfanity: boolean;
}

/**
 * WarningMessage Component
 * 
 * 스포일러 또는 비속어가 포함된 메시지에 대한 경고를 표시합니다.
 * 옅은 회색 배경으로 부드럽게 경고를 전달합니다.
 */
const WarningMessage = ({ isSpoiler, isProfanity }: WarningMessageProps) => {
    if (!isSpoiler && !isProfanity) {
        return null;
    }

    return (
        <div className="mt-1 flex items-center gap-1.5 text-xs text-gray-400">
            <AlertTriangle size={12} className="flex-shrink-0" />
            <span className="leading-tight">
                {isSpoiler && isProfanity && '스포일러 및 부적절한 언어가 포함되어 있습니다'}
                {isSpoiler && !isProfanity && '스포일러가 포함되어 있습니다'}
                {!isSpoiler && isProfanity && '부적절한 언어가 포함되어 있습니다'}
            </span>
        </div>
    );
};

export default WarningMessage;
