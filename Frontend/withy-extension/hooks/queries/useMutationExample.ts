import { useMutation, useQueryClient, UseMutationOptions } from '@tanstack/react-query';
import { createUser, updateUser, deleteUser, CreateUserDto, User } from '../../api/endpoints/example';
import { userKeys } from './useExampleQuery';

/**
 * 사용자 생성 Mutation Hook
 * 
 * @example
 * ```tsx
 * function CreateUserForm() {
 *   const createUserMutation = useCreateUser();
 *   
 *   const handleSubmit = (data: CreateUserDto) => {
 *     createUserMutation.mutate(data, {
 *       onSuccess: () => {
 *         console.log('User created!');
 *       },
 *       onError: (error) => {
 *         console.error('Failed to create user:', error);
 *       },
 *     });
 *   };
 *   
 *   return (
 *     <form onSubmit={handleSubmit}>
 *       {createUserMutation.isPending && <div>Creating...</div>}
 *       {createUserMutation.isError && <div>Error!</div>}
 *     </form>
 *   );
 * }
 * ```
 */
export function useCreateUser(
    options?: Omit<UseMutationOptions<User, Error, CreateUserDto>, 'mutationFn'>
) {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: createUser,
        onSuccess: (data, variables, context, mutation) => {
            // 사용자 목록 캐시 무효화 (refetch 트리거)
            queryClient.invalidateQueries({ queryKey: userKeys.lists() });

            // 또는 직접 캐시 업데이트 (optimistic update)
            // queryClient.setQueryData(userKeys.lists(), (old: User[] | undefined) => {
            //   return old ? [...old, data] : [data];
            // });

            options?.onSuccess?.(data, variables, context, mutation);
        },
        ...options,
    });
}

/**
 * 사용자 수정 Mutation Hook
 * 
 * @example
 * ```tsx
 * function EditUserForm({ userId }: { userId: string }) {
 *   const updateUserMutation = useUpdateUser();
 *   
 *   const handleUpdate = (data: Partial<User>) => {
 *     updateUserMutation.mutate({ userId, data });
 *   };
 *   
 *   return <form onSubmit={handleUpdate}>...</form>;
 * }
 * ```
 */
export function useUpdateUser(
    options?: Omit<
        UseMutationOptions<User, Error, { userId: string; data: Partial<User> }>,
        'mutationFn'
    >
) {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: ({ userId, data }) => updateUser(userId, data),
        onSuccess: (data, variables, context, mutation) => {
            // 특정 사용자 상세 캐시 무효화
            queryClient.invalidateQueries({
                queryKey: userKeys.detail(variables.userId)
            });

            // 사용자 목록도 무효화
            queryClient.invalidateQueries({ queryKey: userKeys.lists() });

            options?.onSuccess?.(data, variables, context, mutation);
        },
        ...options,
    });
}

/**
 * 사용자 삭제 Mutation Hook
 * 
 * @example
 * ```tsx
 * function DeleteUserButton({ userId }: { userId: string }) {
 *   const deleteUserMutation = useDeleteUser();
 *   
 *   const handleDelete = () => {
 *     if (confirm('정말 삭제하시겠습니까?')) {
 *       deleteUserMutation.mutate(userId);
 *     }
 *   };
 *   
 *   return (
 *     <button onClick={handleDelete} disabled={deleteUserMutation.isPending}>
 *       삭제
 *     </button>
 *   );
 * }
 * ```
 */
export function useDeleteUser(
    options?: Omit<UseMutationOptions<void, Error, string>, 'mutationFn'>
) {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: deleteUser,
        onSuccess: (data, userId, context, mutation) => {
            // 삭제된 사용자의 캐시 제거
            queryClient.removeQueries({ queryKey: userKeys.detail(userId) });

            // 사용자 목록 캐시 무효화
            queryClient.invalidateQueries({ queryKey: userKeys.lists() });

            options?.onSuccess?.(data, userId, context, mutation);
        },
        ...options,
    });
}
