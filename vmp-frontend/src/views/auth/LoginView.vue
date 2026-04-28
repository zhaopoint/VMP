<template>
  <div class="login-page">
    <div class="login-card">
      <div class="login-header">
        <img src="/favicon.svg" alt="VMP" class="login-logo" />
        <h1>VMP 漏洞管理平台</h1>
        <p class="login-subtitle">企业漏洞全生命周期管理</p>
      </div>

      <el-divider />

      <div class="login-body">
        <p class="login-tip">请使用飞书扫码登录</p>
        <el-button
          type="primary"
          size="large"
          :loading="loading"
          @click="handleFeishuLogin"
          class="login-btn"
        >
          <el-icon><Connection /></el-icon>
          飞书账号登录
        </el-button>

        <div class="login-features">
          <div class="feature-item">
            <el-icon color="#409eff"><Check /></el-icon>
            <span>漏洞统一管理</span>
          </div>
          <div class="feature-item">
            <el-icon color="#67c23a"><Check /></el-icon>
            <span>自动扫描器接入</span>
          </div>
          <div class="feature-item">
            <el-icon color="#e6a23c"><Check /></el-icon>
            <span>飞书通知推送</span>
          </div>
          <div class="feature-item">
            <el-icon color="#f56c6c"><Check /></el-icon>
            <span>SLA 跟踪预警</span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { Connection, Check } from '@element-plus/icons-vue'
import { useUserStore } from '@/store/user'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()
const loading = ref(false)

const FEISHU_AUTH_URL = import.meta.env.VITE_FEISHU_AUTH_URL || ''

function handleFeishuLogin() {
  if (FEISHU_AUTH_URL) {
    // 生产环境：跳转飞书 OAuth
    window.location.href = FEISHU_AUTH_URL
  } else {
    // 开发环境：直接跳到回调页模拟
    loading.value = true
    const redirect = (route.query.redirect as string) || '/dashboard'
    router.push({
      name: 'AuthCallback',
      query: {
        redirect,
        // 开发模式下模拟一个 code
        code: 'dev_mock_code_' + Date.now(),
      },
    })
  }
}
</script>

<style scoped>
.login-page {
  height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.login-card {
  width: 420px;
  background: #fff;
  border-radius: 12px;
  padding: 48px 40px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
}

.login-header {
  text-align: center;
}

.login-logo {
  width: 56px;
  height: 56px;
  margin-bottom: 16px;
}

.login-header h1 {
  margin: 0;
  font-size: 24px;
  color: #333;
}

.login-subtitle {
  margin-top: 8px;
  color: #999;
  font-size: 14px;
}

.login-body {
  text-align: center;
}

.login-tip {
  color: #666;
  font-size: 14px;
  margin-bottom: 24px;
}

.login-btn {
  width: 100%;
  height: 48px;
  font-size: 16px;
}

.login-features {
  margin-top: 32px;
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}

.feature-item {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  color: #666;
}
</style>
