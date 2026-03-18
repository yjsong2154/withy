import { get, post, put, del } from '../client';

/**
 * API Endpoint 함수들
 * 
 * 각 API 엔드포인트별로 함수를 정의합니다.
 * 이 함수들은 hooks/queries에서 사용됩니다.
 */

// 예시 타입 정의
export interface User {
    id: string;
    name: string;
    email: string;
}

export interface CreateUserDto {
    name: string;
    email: string;
}

/**
 * 사용자 목록 조회
 */
export function getUsers(): Promise<User[]> {
    return get<User[]>('/users');
}

/**
 * 특정 사용자 조회
 */
export function getUser(userId: string): Promise<User> {
    return get<User>(`/users/${userId}`);
}

/**
 * 사용자 생성
 */
export function createUser(data: CreateUserDto): Promise<User> {
    return post<User>('/users', data);
}

/**
 * 사용자 수정
 */
export function updateUser(userId: string, data: Partial<User>): Promise<User> {
    return put<User>(`/users/${userId}`, data);
}

/**
 * 사용자 삭제
 */
export function deleteUser(userId: string): Promise<void> {
    return del<void>(`/users/${userId}`);
}
