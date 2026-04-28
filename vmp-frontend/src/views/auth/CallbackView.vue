<template>
  <div class="callback-page">
    <el-icon class="loading-icon is-loading"><Loading /></el-icon>
    <p>正在登录中，请稍候...</p>
  </div>
</template>

<script setup lang="ts">
import { onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { Loading } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { feishuLogin } from '@/api/auth'
import { useUserStore } from '@/store/user'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()

onMounted(async () => {
  const code = route.query.code as string
  if (!code) {
    ElMessage.error('登录回调缺少授权码')
    router.replace('/auth/login')
    return
  }

  try {
    const res = await feishuLogin(code)
    const { access_token, refresh_token } = res.data

    userStore.setTokens(access_token, refresh_token)
    await userStore.fetchUserInfo()

    ElMessage.success('登录成功')
    const redirect = (route.query.redirect as string) || '/dashboard'
    router.replace(redirect)
  } catch (err: any) {
    console.error('Login callback error:', err)
    ElMessage.error('登录失败，请重试')
    router.replace('/auth/login')
  }
})
</script>

<style scoped>
.callback-page {
  height: 100vh;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 16px;
  color: #666;
  font-size: 16px;
}

.loading-icon {
  font-size: 32px;
  color: #409eff;
}
</style>
