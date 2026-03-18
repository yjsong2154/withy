import React from 'react';

interface AlertModalProps {
    isOpen: boolean;
    message: string;
    onClose: () => void;
}

const AlertModal = ({ isOpen, message, onClose }: AlertModalProps) => {
    if (!isOpen) return null;

    return (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm animate-in fade-in duration-200">
            <div className="bg-black w-[300px] border border-white rounded-2xl p-6 shadow-2xl flex flex-col items-center text-center animate-in zoom-in-95 duration-200">
                <p className="text-white text-lg font-medium mb-6 whitespace-pre-wrap break-words">
                    {message}
                </p>
                <button
                    onClick={onClose}
                    className="px-6 py-2 bg-red-600 text-white font-bold rounded-full hover:bg-red-700 transition-colors"
                >
                    확인
                </button>
            </div>
        </div>
    );
};

export default AlertModal;
