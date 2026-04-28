<template>
  <div class="vuln-create-page">
    <div class="page-header">
      <el-button :icon="ArrowLeft" @click="$router.push('/vulns')">返回列表</el-button>
      <h2>录入漏洞</h2>
    </div>

    <!-- 模式切换 -->
    <el-card shadow="never" style="margin-bottom: 20px">
      <div style="display: flex; align-items: center; gap: 20px">
        <span style="font-weight: 600">录入模式：</span>
        <el-radio-group v-model="mode" @change="handleModeChange">
          <el-radio-button value="standard">标准录入</el-radio-button>
          <el-radio-button value="quick">快速录入</el-radio-button>
        </el-radio-group>
        <span style="color: #909399; font-size: 13px">
          {{ mode === 'quick' ? '仅填写标题、严重程度和资产 IP，极速入库' : '完整填写所有漏洞信息' }}
        </span>
      </div>
    </el-card>

    <!-- 快速录入模式 -->
    <el-card v-if="mode === 'quick'" shadow="never">
      <el-form :model="quickForm" :rules="quickRules" ref="quickFormRef" label-width="100px" style="max-width: 600px">
        <el-form-item label="漏洞标题" prop="title">
          <el-input v-model="quickForm.title" placeholder="请输入漏洞标题" @blur="handleQuickCheckDuplicate" />
        </el-form-item>
        <el-form-item label="严重程度" prop="severity">
          <el-select v-model="quickForm.severity" style="width: 100%">
            <el-option v-for="item in severityOptions" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="资产 IP">
          <el-input v-model="quickForm.asset_ip" placeholder="可选，受影响资产的 IP 地址" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="submitting" @click="submitQuick">快速入库</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 标准录入模式 -->
    <el-card v-else shadow="never">
      <el-tabs v-model="activeTab">
        <el-tab-pane label="基本信息" name="basic">
          <el-form :model="form" :rules="formRules" ref="formRef" label-width="120px" style="max-width: 800px">
            <el-row :gutter="20">
              <el-col :span="12">
                <el-form-item label="漏洞标题" prop="title">
                  <el-input v-model="form.title" placeholder="请输入漏洞标题" @blur="handleCheckDuplicate" />
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item label="漏洞类型" prop="vuln_type">
                  <el-select v-model="form.vuln_type" filterable allow-create placeholder="输入或选择" style="width: 100%">
                    <el-option v-for="t in vulnTypeOptions" :key="t" :label="t" :value="t" />
                  </el-select>
                </el-form-item>
              </el-col>
            </el-row>
            <el-row :gutter="20">
              <el-col :span="12">
                <el-form-item label="严重程度" prop="severity">
                  <el-select v-model="form.severity" style="width: 100%">
                    <el-option v-for="item in severityOptions" :key="item.value" :label="item.label" :value="item.value" />
                  </el-select>
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item label="CVE 编号">
                  <el-input v-model="form.cve_id" placeholder="如 CVE-2024-0001" />
                </el-form-item>
              </el-col>
            </el-row>
            <el-row :gutter="20">
              <el-col :span="12">
                <el-form-item label="CWE 编号">
                  <el-input v-model="form.cwe_id" placeholder="如 CWE-79" />
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item label="CVSS 评分">
                  <el-input-number v-model="form.cvss_score" :min="0" :max="10" :step="0.1" :precision="1" style="width: 100%" />
                </el-form-item>
              </el-col>
            </el-row>
            <el-row :gutter="20">
              <el-col :span="16">
                <el-form-item label="CVSS 向量">
                  <el-input v-model="form.cvss_vector" placeholder="如 AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H" />
                </el-form-item>
              </el-col>
              <el-col :span="8">
                <el-form-item label="业务影响">
                  <el-rate v-model="form.business_impact" :max="5" show-text :texts="['很低', '低', '中', '高', '极高']" />
                </el-form-item>
              </el-col>
            </el-row>
            <el-form-item label="漏洞描述">
              <el-input v-model="form.description" type="textarea" :rows="4" placeholder="详细描述漏洞信息..." />
            </el-form-item>
          </el-form>
        </el-tab-pane>

        <el-tab-pane label="资产信息" name="asset">
          <el-form :model="form" label-width="120px" style="max-width: 800px">
            <el-row :gutter="20">
              <el-col :span="12">
                <el-form-item label="受影响 IP">
                  <el-input v-model="form.asset_ip" placeholder="如 192.168.1.100" />
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item label="受影响域名">
                  <el-input v-model="form.asset_domain" placeholder="如 api.example.com" />
                </el-form-item>
              </el-col>
            </el-row>
            <el-row :gutter="20">
              <el-col :span="12">
                <el-form-item label="端口">
                  <el-input-number v-model="form.asset_port" :min="1" :max="65535" style="width: 100%" />
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item label="路径">
                  <el-input v-model="form.asset_path" placeholder="如 /api/v1/users" />
                </el-form-item>
              </el-col>
            </el-row>
          </el-form>
        </el-tab-pane>

        <el-tab-pane label="详情与修复" name="detail">
          <el-form :model="form" label-width="120px" style="max-width: 800px">
            <el-form-item label="验证 PoC">
              <el-input v-model="form.poc" type="textarea" :rows="6" placeholder="PoC 验证步骤或代码..." />
            </el-form-item>
            <el-form-item label="修复建议">
              <el-input v-model="form.solution" type="textarea" :rows="4" placeholder="修复方案..." />
            </el-form-item>
            <el-form-item label="参考链接">
              <div v-for="(ref, i) in form.references" :key="i" style="display: flex; gap: 8px; margin-bottom: 8px">
                <el-input v-model="form.references[i]" placeholder="https://..." />
                <el-button :icon="Delete" type="danger" plain circle @click="form.references?.splice(i, 1)" />
              </div>
              <el-button :icon="Plus" type="primary" plain @click="form.references?.push('')">添加链接</el-button>
            </el-form-item>
            <el-form-item label="标签">
              <div style="display: flex; flex-wrap: wrap; gap: 8px; align-items: center">
                <el-tag
                  v-for="(tag, i) in form.tags"
                  :key="tag"
                  closable
                  @close="form.tags?.splice(i, 1)"
                >{{ tag }}</el-tag>
                <el-input
                  v-if="tagInputVisible"
                  ref="tagInputRef"
                  v-model="tagInputValue"
                  size="small"
                  style="width: 100px"
                  @keyup.enter="addTag"
                  @blur="addTag"
                />
                <el-button v-else :icon="Plus" size="small" @click="tagInputVisible = true">添加</el-button>
              </div>
            </el-form-item>
          </el-form>
        </el-tab-pane>
      </el-tabs>

      <!-- 提交按钮 -->
      <div style="display: flex; justify-content: flex-end; gap: 12px; margin-top: 20px; padding-top: 20px; border-top: 1px solid #eee">
        <el-button @click="$router.push('/vulns')">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="submitStandard">提交录入</el-button>
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import { ArrowLeft, Plus, Delete } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import type { FormInstance, FormRules } from 'element-plus'
import { createVuln, createVulnQuick, checkDuplicate } from '@/api/vuln'
import type { Vulnerability } from '@/types'

const router = useRouter()

// ── 模式切换 ──────────────────────────────────────────────
const mode = ref<'standard' | 'quick'>('standard')
const activeTab = ref('basic')
const submitting = ref(false)

function handleModeChange() {
  if (mode.value === 'quick') {
    // 切到快速模式
  } else {
    activeTab.value = 'basic'
  }
}

// ── 选项 ─────────────────────────────────────────────────
const severityOptions = [
  { value: 'critical', label: '严重' },
  { value: 'high', label: '高危' },
  { value: 'medium', label: '中危' },
  { value: 'low', label: '低危' },
  { value: 'info', label: '信息' },
]

const vulnTypeOptions = [
  'SQL注入', 'XSS', 'CSRF', 'SSRF', 'RCE', '文件上传', '文件包含',
  '命令注入', 'XXE', '越权', '信息泄露', '逻辑漏洞', '反序列化',
  '目录遍历', '弱口令', '配置错误', '中间件漏洞', '其他',
]

// ── 快速表单 ──────────────────────────────────────────────
const quickFormRef = ref<FormInstance>()
const quickForm = reactive({
  title: '',
  severity: 'medium',
  asset_ip: '',
})

const quickRules: FormRules = {
  title: [{ required: true, message: '请输入漏洞标题', trigger: 'blur' }],
}

async function submitQuick() {
  const valid = await quickFormRef.value?.validate().catch(() => false)
  if (!valid) return

  submitting.value = true
  try {
    await createVulnQuick({
      title: quickForm.title,
      severity: quickForm.severity,
      asset_ip: quickForm.asset_ip || undefined,
    })
    ElMessage.success('漏洞录入成功')
    router.push('/vulns')
  } catch (e: any) {
    ElMessage.error(e.message || '录入失败')
  } finally {
    submitting.value = false
  }
}

async function handleQuickCheckDuplicate() {
  if (!quickForm.title) return
  try {
    const res = await checkDuplicate({
      title: quickForm.title,
      asset_ip: quickForm.asset_ip || undefined,
    })
    if (res.data.duplicate) {
      ElMessageBox.confirm(
        `发现重复漏洞："${res.data.existing?.title}"（状态：${res.data.existing?.status}），是否继续录入？`,
        '重复检测',
        { type: 'warning', confirmButtonText: '继续录入', cancelButtonText: '取消' },
      ).catch(() => {})
    }
  } catch {
    // 静默处理
  }
}

// ── 标准表单 ──────────────────────────────────────────────
const formRef = ref<FormInstance>()
const form = reactive({
  title: '',
  vuln_type: '',
  severity: 'medium',
  cve_id: '',
  cwe_id: '',
  cvss_score: undefined as number | undefined,
  cvss_vector: '',
  business_impact: 3,
  description: '',
  asset_ip: '',
  asset_domain: '',
  asset_port: undefined as number | undefined,
  asset_path: '',
  poc: '',
  solution: '',
  references: [''] as string[],
  tags: [] as string[],
  source: 'manual',
})

const formRules: FormRules = {
  title: [{ required: true, message: '请输入漏洞标题', trigger: 'blur' }],
  severity: [{ required: true, message: '请选择严重程度', trigger: 'change' }],
}

// 标签输入
const tagInputVisible = ref(false)
const tagInputValue = ref('')
const tagInputRef = ref<any>()

function addTag() {
  const val = tagInputValue.value.trim()
  if (val && !form.tags?.includes(val)) {
    form.tags?.push(val)
  }
  tagInputVisible.value = false
  tagInputValue.value = ''
}

async function handleCheckDuplicate() {
  if (!form.title) return
  try {
    const res = await checkDuplicate({
      title: form.title,
      asset_ip: form.asset_ip || undefined,
      vuln_type: form.vuln_type || undefined,
      asset_path: form.asset_path || undefined,
    })
    if (res.data.duplicate) {
      ElMessageBox.confirm(
        `发现重复漏洞："${res.data.existing?.title}"（状态：${res.data.existing?.status}），是否继续录入？`,
        '重复检测',
        { type: 'warning', confirmButtonText: '继续录入', cancelButtonText: '取消' },
      ).catch(() => {})
    }
  } catch {
    // 静默处理
  }
}

async function submitStandard() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  submitting.value = true
  try {
    // 清理空 references
    const cleanRefs = form.references.filter((r) => r.trim())
    await createVuln({
      ...form,
      references: cleanRefs.length ? cleanRefs : undefined,
      tags: form.tags.length ? form.tags : undefined,
      asset_port: form.asset_port,
      cvss_score: form.cvss_score,
    })
    ElMessage.success('漏洞录入成功')
    router.push('/vulns')
  } catch (e: any) {
    ElMessage.error(e.message || '录入失败')
  } finally {
    submitting.value = false
  }
}
</script>

<style scoped>
.page-header {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 20px;
}

.page-header h2 {
  margin: 0;
  font-size: 20px;
}
</style>
