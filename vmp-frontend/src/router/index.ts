import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'
import { useUserStore } from '@/store/user'

const routes: RouteRecordRaw[] = [
  // ── 认证 ───────────────────────────────────────────────
  {
    path: '/auth',
    component: () => import('@/views/auth/LoginView.vue'),
    meta: { requiresAuth: false },
    children: [
      {
        path: 'login',
        name: 'Login',
        component: () => import('@/views/auth/LoginView.vue'),
      },
      {
        path: 'callback',
        name: 'AuthCallback',
        component: () => import('@/views/auth/CallbackView.vue'),
      },
    ],
  },

  // ── 主应用 ─────────────────────────────────────────────
  {
    path: '/',
    component: () => import('@/layouts/MainLayout.vue'),
    meta: { requiresAuth: true },
    redirect: '/dashboard',
    children: [
      {
        path: 'dashboard',
        name: 'Dashboard',
        component: () => import('@/views/dashboard/DashboardView.vue'),
        meta: { title: '概览', icon: 'Odometer' },
      },
      {
        path: 'vulns',
        name: 'VulnList',
        component: () => import('@/views/vulns/VulnListView.vue'),
        meta: { title: '漏洞列表', icon: 'Document' },
      },
      // P14: 固定路径 vulns/create 必须在动态路由 vulns/:id 之前注册，
      // 否则 /vulns/create 会被 /:id 参数拦截，导致 create 页面无法访问
      {
        path: 'vulns/create',
        name: 'VulnCreate',
        component: () => import('@/views/vulns/VulnCreateView.vue'),
        meta: { title: '录入漏洞', hidden: true },
      },
      {
        path: 'vulns/:id',
        name: 'VulnDetail',
        component: () => import('@/views/vulns/VulnDetailView.vue'),
        meta: { title: '漏洞详情', hidden: true },
      },
      {
        path: 'assets',
        name: 'AssetList',
        component: () => import('@/views/assets/AssetListView.vue'),
        meta: { title: '资产管理', icon: 'Monitor' },
      },
      {
        path: 'scanners',
        name: 'ScannerList',
        component: () => import('@/views/scanners/ScannerListView.vue'),
        meta: { title: '扫描器管理', icon: 'Connection' },
      },
      {
        path: 'users',
        name: 'UserList',
        component: () => import('@/views/dashboard/DashboardView.vue'), // placeholder
        meta: { title: '用户管理', icon: 'User', roles: ['admin', 'security_director'] },
      },
      {
        path: 'settings',
        name: 'Settings',
        component: () => import('@/views/dashboard/DashboardView.vue'), // placeholder
        meta: { title: '系统设置', icon: 'Setting', roles: ['admin'] },
      },
    ],
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// ── 路由权限守卫 ──────────────────────────────────────────
router.beforeEach(async (to, _from, next) => {
  const userStore = useUserStore()

  // 设置页面标题
  document.title = to.meta.title
    ? `${to.meta.title} - VMP 漏洞管理平台`
    : 'VMP 漏洞管理平台'

  // 不需要认证的页面
  if (to.matched.some((record) => record.meta.requiresAuth === false)) {
    // 已登录用户访问登录页，重定向到首页
    if (userStore.isLoggedIn) {
      return next('/dashboard')
    }
    return next()
  }

  // 需要认证但未登录
  if (!userStore.isLoggedIn) {
    return next({ name: 'Login', query: { redirect: to.fullPath } })
  }

  // 获取用户信息（首次）
  if (!userStore.userInfo) {
    try {
      await userStore.fetchUserInfo()
    } catch {
      userStore.logout()
      return next({ name: 'Login', query: { redirect: to.fullPath } })
    }
  }

  // 角色权限校验
  const requiredRoles = to.meta.roles as string[] | undefined
  if (requiredRoles && !requiredRoles.includes(userStore.userRole)) {
    return next('/dashboard')
  }

  next()
})

export default router
