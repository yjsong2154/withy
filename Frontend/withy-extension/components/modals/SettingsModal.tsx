import React, { useState } from 'react';
import { X } from 'lucide-react';
import { updateParty, getPartyDetail } from '@/api/endpoints/party';
import type { UpdatePartyRequest, Platform } from '@/types/party';

interface SettingsModalProps {
    partyId: number;
    onClose: () => void;
    onSuccess?: () => void;
}

const SettingsModal = ({ partyId: propPartyId, onClose, onSuccess }: SettingsModalProps) => {
    const partyId = propPartyId;
    const [formData, setFormData] = useState({
        title: '',
        isPrivate: false,
        maxParticipants: 2,
        password: '',
        contentId: '',
        contentTitle: '',
        platform: 'OTT' as Platform,
        externalId: ''
    });

    const [isLoading, setIsLoading] = useState(false);
    const [error, setError] = useState<string | null>(null);

    const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
        const { name, value, type } = e.target;
        const val = type === 'checkbox' ? (e.target as HTMLInputElement).checked : value;

        setFormData(prev => ({
            ...prev,
            [name]: type === 'number' ? Number(val) : val
        }));
    };

    /**
     * 파티 상세 정보 불러오기
     */
    React.useEffect(() => {
        const fetchPartyDetail = async () => {
            try {
                // 초기 로딩 시에는 isLoading을 true로 설정하지 않음 (모달이 깜빡거릴 수 있음)
                // 또는 로딩 스켈레톤을 보여주려면 true로 설정
                const response = await getPartyDetail(partyId);
                const { title, maxParticipants, isPrivate, contentId, contentTitle, platform, externalId } = response.data;

                setFormData(prev => ({
                    ...prev,
                    title,
                    maxParticipants,
                    isPrivate,
                    contentId: String(contentId),
                    contentTitle,
                    platform,
                    externalId: externalId || ''
                }));
            } catch (err) {
                console.error('Failed to fetch party detail:', err);
                setError('파티 정보를 불러오는데 실패했습니다.');
            }
        };

        fetchPartyDetail();
    }, [partyId]);

    const handleSubmit = async () => {
        try {
            setIsLoading(true);
            setError(null);

            // 비밀방이 아닌 경우 비밀번호 제거
            const requestData: UpdatePartyRequest = {
                title: formData.title,
                maxParticipants: formData.maxParticipants,
                isPrivate: formData.isPrivate,
                ...(formData.isPrivate && formData.password && { password: formData.password }),
                contentId: formData.externalId,
                contentTitle: formData.contentTitle,
                platform: formData.platform
            };

            await updateParty(partyId, requestData);

            // 성공 시 콜백 실행 및 모달 닫기
            onSuccess?.();
            onClose();
        } catch (err) {
            setError(err instanceof Error ? err.message : '파티 정보 수정에 실패했습니다.');
        } finally {
            setIsLoading(false);
        }
    };

    return (
        <div className="bg-[#050505] w-[500px] rounded-2xl shadow-2xl overflow-hidden animate-in zoom-in-95 duration-200 border border-gray-800">
            {/* Header */}
            <div className="flex items-center justify-between p-5 border-b border-gray-800">
                <h3 className="font-bold text-xl text-red-600">파티 정보 수정</h3>
                <button onClick={onClose} className="p-1 hover:bg-white/10 rounded-full transition-colors text-gray-400 hover:text-white">
                    <X size={24} />
                </button>
            </div>

            {/* Form Content */}
            <div className="p-6 space-y-6 max-h-[600px] overflow-y-auto custom-scrollbar">

                {/* Error Message */}
                {error && (
                    <div className="bg-red-900/10 border border-red-900/20 text-red-500 px-4 py-3 rounded-xl text-sm">
                        {error}
                    </div>
                )}

                {/* Party Title */}
                <div className="space-y-3">
                    <label className="text-sm font-bold text-gray-300 block mb-2">파티 제목</label>
                    <input
                        type="text"
                        name="title"
                        value={formData.title}
                        onChange={handleChange}
                        className="w-full bg-[#121212] border border-gray-700 rounded-xl px-4 py-3 text-sm text-gray-200 focus:outline-none focus:border-red-600/50 transition-colors placeholder-gray-600"
                    />
                </div>

                {/* Max Participants */}
                <div className="space-y-3">
                    <label className="text-sm font-bold text-gray-300 block mb-2">최대 인원 수</label>
                    <input
                        type="number"
                        name="maxParticipants"
                        value={formData.maxParticipants}
                        onChange={handleChange}
                        min={2}
                        max={100}
                        className="w-full bg-[#121212] border border-gray-700 rounded-xl px-4 py-3 text-sm text-gray-200 focus:outline-none focus:border-red-600/50 transition-colors placeholder-gray-600"
                    />
                    <p className="text-xs text-gray-500">2명 ~ 100명까지 설정 가능</p>
                </div>

                {/* Private Party Toggle */}
                <div className="flex items-center justify-between py-2">
                    <div>
                        <p className="text-sm font-bold text-gray-300">비공개 파티</p>
                        <p className="text-xs text-gray-500 mt-0.5">비밀번호가 필요한 파티로 설정합니다</p>
                    </div>
                    {/* Simple Toggle Switch */}
                    <label className="relative inline-flex items-center cursor-pointer">
                        <input type="checkbox" name="isPrivate" checked={formData.isPrivate} onChange={handleChange} className="sr-only peer" />
                        <div className="w-11 h-6 bg-gray-700 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-red-600"></div>
                    </label>
                </div>

                {/* Password (only shown when private) */}
                {formData.isPrivate && (
                    <div className="space-y-2">
                        <label className="text-sm font-bold text-gray-300">비밀번호 *</label>
                        <input
                            type="password"
                            name="password"
                            value={formData.password}
                            onChange={handleChange}
                            placeholder="비밀번호를 입력하세요"
                            className="w-full bg-[#121212] border border-gray-700 rounded-xl px-4 py-3 text-sm text-gray-200 focus:outline-none focus:border-red-600/50 transition-colors placeholder-gray-600"
                        />
                    </div>
                )}

            </div>

            {/* Footer Buttons */}
            <div className="p-5 border-t border-gray-800 flex gap-3">
                <button
                    onClick={onClose}
                    disabled={isLoading}
                    className="flex-1 py-3.5 bg-gray-800 text-gray-300 font-bold rounded-xl hover:bg-gray-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                >
                    취소
                </button>
                <button
                    onClick={handleSubmit}
                    disabled={isLoading}
                    className="flex-1 py-3.5 bg-red-600 text-black font-bold rounded-xl hover:bg-yellow-400 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                >
                    {isLoading ? '저장 중...' : '저장'}
                </button>
            </div>
        </div>
    );
};

export default SettingsModal;
