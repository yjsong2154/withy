import { useState, useCallback } from 'react';

interface ReportToastState {
    isVisible: boolean;
    nickname: string;
}

export const useReportToast = () => {
    const [toastState, setToastState] = useState<ReportToastState>({
        isVisible: false,
        nickname: ''
    });

    const showReportToast = useCallback((nickname: string) => {
        setToastState({
            isVisible: true,
            nickname
        });
    }, []);

    const hideReportToast = useCallback(() => {
        setToastState({
            isVisible: false,
            nickname: ''
        });
    }, []);

    return {
        isReportToastVisible: toastState.isVisible,
        reportedNickname: toastState.nickname,
        showReportToast,
        hideReportToast
    };
};
