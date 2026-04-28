import axios, { type AxiosInstance, type AxiosRequestConfig, type AxiosResponse } from 'axios'
import { ElMessage } from 'element-plus'
import type { ApiResponse } from '@/types'

const request: AxiosInstance = axios.create({
  baseURL: '/api/v1',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// ── 请求拦截器：自动注入 Token ─────────────────────────────
request.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('access_token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  },
)

// ── 响应拦截器：统一错误处理 + Token 刷新 ──────────────────
let isRefreshing = false
let pendingRequests: Array<(token: string) => void> = []

request.interceptors.response.use(
  (response: AxiosResponse<ApiResponse>) => {
    const { code, message } = response.data

    // 业务级错误
    if (code && code !== 'SUCCESS') {
      ElMessage.error(message || '请求失败')
      return Promise.reject(new Error(message))
    }

    return response
  },
  async (error) => {
    const originalRequest = error.config

    // 401 → 尝试刷新 Token
    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true

      if (isRefreshing) {
        // 正在刷新中，排队等待
        return new Promise((resolve) => {
          pendingRequests.push((newToken: string) => {
            originalRequest.headers.Authorization = `Bearer ${newToken}`
            resolve(request(originalRequest))
          })
        })
      }

      isRefreshing = true
      const refreshToken = localStorage.getItem('refresh_token')

      if (!refreshToken) {
        // 没有 refresh token，跳转登录
        clearAuthAndRedirect()
        return Promise.reject(error)
      }

      try {
        const resp = await axios.post('/api/v1/auth/refresh', {
          refresh_token: refreshToken,
        })
        const { access_token, refresh_token: newRefreshToken } = resp.data.data

        localStorage.setItem('access_token', access_token)
        localStorage.setItem('refresh_token', newRefreshToken)

        // 重发排队的请求
        pendingRequests.forEach((cb) => cb(access_token))
        pendingRequests = []

        originalRequest.headers.Authorization = `Bearer ${access_token}`
        return request(originalRequest)
      } catch {
        clearAuthAndRedirect()
        return Promise.reject(error)
      } finally {
        isRefreshing = false
      }
    }

    // 其他错误
    const msg = error.response?.data?.message || error.message || '网络错误'
    ElMessage.error(msg)
    return Promise.reject(error)
  },
)

function clearAuthAndRedirect() {
  localStorage.removeItem('access_token')
  localStorage.removeItem('refresh_token')
  window.location.href = '/auth/login'
}

export default request

/** GET 请求快捷方式 */
export function get<T = any>(url: string, params?: any, config?: AxiosRequestConfig) {
  return request.get<ApiResponse<T>>(url, { params, ...config }).then((r) => r.data)
}

/** POST 请求快捷方式 */
export function post<T = any>(url: string, data?: any, config?: AxiosRequestConfig) {
  return request.post<ApiResponse<T>>(url, data, config).then((r) => r.data)
}

/** PUT 请求快捷方式 */
export function put<T = any>(url: string, data?: any, config?: AxiosRequestConfig) {
  return request.put<ApiResponse<T>>(url, data, config).then((r) => r.data)
}

/** PATCH 请求快捷方式 */
export function patch<T = any>(url: string, data?: any, config?: AxiosRequestConfig) {
  return request.patch<ApiResponse<T>>(url, data, config).then((r) => r.data)
}

/** DELETE 请求快捷方式 */
export function del<T = any>(url: string, config?: AxiosRequestConfig) {
  return request.delete<ApiResponse<T>>(url, config).then((r) => r.data)
}
