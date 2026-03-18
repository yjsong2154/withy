import React, { useEffect, useState } from 'react';
import { AlertTriangle } from 'lucide-react';

/**
 * PageBlocker Component
 * 
 * This component is responsible for blocking user interactions with the underlying web page
 * when the user is in 'USER' (participant) mode.
 * 
 * Features:
 * 1. Checks 'userRole' from chrome.storage.local.
 * 2. If role is 'USER', renders a full-screen transparent overlay.
 * 3. Intercepts clicks and context menu events.
 * 4. Shows a temporary warning modal when interaction is attempted.
 */
export const PageBlocker = () => {
    const [isUser, setIsUser] = useState(false);
    const [showWarning, setShowWarning] = useState(false);

    useEffect(() => {
        // Initial check of the user role
        chrome.storage.local.get(['userRole'], (result) => {
            setIsUser(result.userRole === 'USER');
        });

        // Listen for real-time role changes from the popup or other parts of the extension
        const handleStorageChange = (changes: { [key: string]: chrome.storage.StorageChange }) => {
            if (changes.userRole) {
                setIsUser(changes.userRole.newValue === 'USER');
            }
        };

        chrome.storage.onChanged.addListener(handleStorageChange);
        return () => chrome.storage.onChanged.removeListener(handleStorageChange);
    }, []);

    /**
     * Handles clicks on the blocking overlay.
     * Prevents the event from reaching the page and shows a warning.
     */
    const handleBlockerClick = (e: React.MouseEvent) => {
        e.stopPropagation();
        e.preventDefault();

        setShowWarning(true);
        // Auto-hide the warning after 3 seconds
        setTimeout(() => setShowWarning(false), 3000);
    };

    // If not in USER mode, render nothing (allow full interaction)
    if (!isUser) return null;

    return (
        <>
            {/* 
                Blocking Overlay
                - Fixed position covering the entire viewport.
                - High z-index to ensure it sits on top of page content.
                - Transparent background to keep content visible.
            */}
            <div
                className="fixed inset-0 z-[2147483640]"
                onClick={handleBlockerClick}
                onContextMenu={handleBlockerClick} // Block right-click as well
                style={{ pointerEvents: 'auto' }}
            />

            {/* Warning Modal Displayed on Interaction Attempt */}
            {showWarning && (
                <div className="fixed top-1/2 left-1/2 transform -translate-x-1/2 -translate-y-1/2 z-[2147483642] bg-white/90 backdrop-blur-sm shadow-xl rounded-xl p-6 border border-red-100 flex flex-col items-center gap-3 animate-in fade-in zoom-in duration-200">
                    <div className="p-3 bg-red-100 rounded-full">
                        <AlertTriangle className="w-8 h-8 text-red-500" />
                    </div>
                    <div className="text-center">
                        <h3 className="text-lg font-bold text-gray-900">조작 불가</h3>
                        <p className="text-sm text-gray-600">참여자 모드에서는 화면을 조작할 수 없습니다.</p>
                    </div>
                </div>
            )}
        </>
    );
};
