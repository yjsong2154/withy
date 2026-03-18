import React from 'react';
import { X } from 'lucide-react';

interface ModalProps {
    title: string;
    onClose: () => void;
    children: React.ReactNode;
}

const Modal = ({ title, onClose, children }: ModalProps) => (
    <div className="absolute inset-0 bg-white/95 z-20 flex flex-col animate-in fade-in duration-200">
        <div className="flex items-center justify-between p-4 border-b border-gray-200">
            <h3 className="font-bold text-lg text-gray-800">{title}</h3>
            <button onClick={onClose} className="p-1 hover:bg-gray-100 rounded-full transition-colors text-gray-500">
                <X size={20} />
            </button>
        </div>
        <div className="flex-1 p-4 overflow-y-auto">
            {children}
        </div>
    </div>
);

export default Modal;
