import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { UserInfo } from '@/types'
import { getCurrentUser } from '@/api/auth'

export const useUserStore = defineStore('user', () => {
  // ── State ─────────────────────────────────────────────
  const token = ref<string>(localStorage.getItem('access_token') || '')
  const refreshTokenValue = ref<string>(localStorage.getItem('refresh_token') || '')
  const userInfo = ref<UserInfo | null>(null)

  // ── Getters ───────────────────────────────────────────
  const isLoggedIn = computed(() => !!token.value)
  const userName = computed(() => userInfo.value?.name || '')
  const userRole = computed(() => userInfo.value?.role || 'read_only')
  const avatarUrl = computed(() => userInfo.value?.avatar_url || '')

  const isAdmin = computed(() =>
    ['admin', 'security_director'].includes(userRole.value),
  )

  // ── Actions ───────────────────────────────────────────
  function setTokens(accessToken: string, newRefreshToken: string) {
    token.value = accessToken
    refreshTokenValue.value = newRefreshToken
    localStorage.setItem('access_token', accessToken)
    localStorage.setItem('refresh_token', newRefreshToken)
  }

  async function fetchUserInfo() {
    try {
      const res = await getCurrentUser()
      userInfo.value = res.data
    } catch {
      userInfo.value = null
    }
  }

  function logout() {
    token.value = ''
    refreshTokenValue.value = ''
    userInfo.value = null
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
  }

  return {
    token,
    userInfo,
    isLoggedIn,
    userName,
    userRole,
    avatarUrl,
    isAdmin,
    setTokens,
    fetchUserInfo,
    logout,
  }
})
