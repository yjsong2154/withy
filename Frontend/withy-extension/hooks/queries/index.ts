/**
 * Query Hooks Export
 * 
 * 모든 query/mutation hooks를 여기서 export합니다.
 * 사용 시: import { useUsers, useCreateUser } from '@/hooks/queries';
 */

// Example queries
export { useUsers, useUser, userKeys } from './useExampleQuery';

// Example mutations
export {
    useCreateUser,
    useUpdateUser,
    useDeleteUser
} from './useMutationExample';

// 추가 query hooks는 여기에 export
// export { useParty, partyKeys } from './usePartyQuery';
// export { useChat, chatKeys } from './useChatQuery';

// Party queries
export { useParticipants } from './useParticipants';

// Party mutations
export { useUpdateParty } from './usePartyMutation';
