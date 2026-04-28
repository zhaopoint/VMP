import { post, get } from '@/utils/request'
import type { TokenData, UserInfo } from '@/types'

/** 飞书登录 */
export function feishuLogin(code: string) {
  return post<TokenData>('/auth/feishu-login', { code })
}

/** 刷新 Token */
export function refreshToken(refreshToken: string) {
  return post<TokenData>('/auth/refresh', { refresh_token: refreshToken })
}

/** 获取当前用户信息 */
export function getCurrentUser() {
  return get<UserInfo>('/auth/me')
}

/** 获取用户列表 */
export function listUsers() {
  return get<UserInfo[]>('/auth/users')
}
