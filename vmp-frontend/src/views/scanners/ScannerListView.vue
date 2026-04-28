<template>
  <div class="scanner-page">
    <div class="page-header">
      <div class="page-header__left">
        <h2 class="page-title">扫描器管理</h2>
        <p class="page-desc">配置和管理漏洞扫描器，查看同步状态和日志</p>
      </div>
      <div class="page-header__right">
        <el-button type="primary" :icon="Plus" @click="showCreateDialog = true">
          新增扫描器
        </el-button>
      </div>
    </div>

    <!-- 扫描器列表 -->
    <el-table
      :data="scannerList"
      v-loading="loading"
      stripe
      style="width: 100%"
    >
      <el-table-column prop="name" label="名称" min-width="160" />
      <el-table-column prop="scanner_type" label="类型" width="140">
        <template #default="{ row }">
          <el-tag :type="scannerTypeTag(row.scanner_type)" size="small">
            {{ scannerTypeLabel(row.scanner_type) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="base_url" label="API 地址" min-width="200" show-overflow-tooltip />
      <el-table-column label="状态" width="100" align="center">
        <template #default="{ row }">
          <el-tag :type="row.enabled ? 'success' : 'info'" effect="plain" size="small">
            {{ row.enabled ? '已启用' : '已禁用' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="上次同步" width="180" align="center">
        <template #default="{ row }">
          <template v-if="row.last_sync_at">
            <div class="sync-info">
              <el-tag
                :type="syncStatusType(row.last_sync_status)"
                size="small"
                effect="plain"
                class="sync-status-tag"
              >
                {{ syncStatusLabel(row.last_sync_status) }}
              </el-tag>
              <span class="sync-time">{{ formatTime(row.last_sync_at) }}</span>
            </div>
          </template>
          <span v-else class="text-muted">从未同步</span>
        </template>
      </el-table-column>
      <el-table-column prop="remark" label="备注" min-width="150" show-overflow-tooltip />
      <el-table-column label="操作" width="260" fixed="right">
        <template #default="{ row }">
          <el-button size="small" @click="handleTest(row)" :loading="testingId === row.id">
            测试连接
          </el-button>
          <el-button
            size="small"
            type="primary"
            @click="handleSync(row)"
            :loading="syncingId === row.id"
            :disabled="!row.enabled"
          >
            立即同步
          </el-button>
          <el-button size="small" @click="showLogs(row)">日志</el-button>
          <el-dropdown trigger="click" @command="(cmd: string) => handleCommand(cmd, row)">
            <el-button size="small" type="info" circle :icon="MoreFilled" />
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="edit">编辑</el-dropdown-item>
                <el-dropdown-item command="toggle">
                  {{ row.enabled ? '禁用' : '启用' }}
                </el-dropdown-item>
                <el-dropdown-item command="delete" divided>
                  <span style="color: var(--el-color-danger)">删除</span>
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </template>
      </el-table-column>
    </el-table>

    <!-- 新增/编辑扫描器弹框 -->
    <el-dialog
      v-model="showCreateDialog"
      :title="editingScanner ? '编辑扫描器' : '新增扫描器'"
      width="560px"
      destroy-on-close
    >
      <el-form
        ref="formRef"
        :model="formData"
        :rules="formRules"
        label-width="100px"
        label-position="right"
      >
        <el-form-item label="名称" prop="name">
          <el-input v-model="formData.name" placeholder="例如：生产环境 Xray" maxlength="128" />
        </el-form-item>
        <el-form-item label="类型" prop="scanner_type">
          <el-select
            v-model="formData.scanner_type"
            placeholder="选择扫描器类型"
            :disabled="!!editingScanner"
            style="width: 100%"
          >
            <el-option label="长亭洞态 X" value="xray" />
            <el-option label="Nessus (暂不支持)" value="nessus" disabled />
            <el-option label="绿盟 ESS (暂不支持)" value="nsfocus_ess" disabled />
          </el-select>
        </el-form-item>
        <el-form-item label="API 地址" prop="base_url">
          <el-input v-model="formData.base_url" placeholder="https://your-xray.example.com" />
        </el-form-item>
        <el-form-item label="API Token" prop="api_token">
          <el-input
            v-model="formData.api_token"
            placeholder="扫描器 API Token"
            show-password
            type="password"
          />
        </el-form-item>
        <el-form-item label="Webhook 密钥">
          <el-input
            v-model="formData.webhook_secret"
            placeholder="Webhook 签名密钥（可选）"
            show-password
            type="password"
          />
        </el-form-item>
        <el-form-item label="启用">
          <el-switch v-model="formData.enabled" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input
            v-model="formData.remark"
            type="textarea"
            :rows="2"
            placeholder="可选备注"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCreateDialog = false">取消</el-button>
        <el-button type="primary" @click="handleSubmit" :loading="submitting">
          {{ editingScanner ? '保存' : '创建' }}
        </el-button>
      </template>
    </el-dialog>

    <!-- 同步日志弹框 -->
    <el-dialog v-model="showLogsDialog" title="同步日志" width="700px" destroy-on-close>
      <el-table :data="syncLogs" v-loading="logsLoading" stripe size="small" max-height="400">
        <el-table-column label="时间" width="170">
          <template #default="{ row }">
            {{ formatTime(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="方式" width="90" align="center">
          <template #default="{ row }">
            <el-tag :type="row.sync_type === 'webhook' ? 'warning' : 'primary'" size="small" effect="plain">
              {{ row.sync_type === 'webhook' ? 'Webhook' : 'API 拉取' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="80" align="center">
          <template #default="{ row }">
            <el-tag :type="syncStatusType(row.status)" size="small" effect="plain">
              {{ syncStatusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="拉取" width="60" align="center">
          <template #default="{ row }">{{ row.total_fetched }}</template>
        </el-table-column>
        <el-table-column label="新增" width="60" align="center">
          <template #default="{ row }">
            <span style="color: var(--el-color-success)">{{ row.total_created }}</span>
          </template>
        </el-table-column>
        <el-table-column label="去重" width="60" align="center">
          <template #default="{ row }">
            <span style="color: var(--el-color-info)">{{ row.total_duplicate }}</span>
          </template>
        </el-table-column>
        <el-table-column label="失败" width="60" align="center">
          <template #default="{ row }">
            <span :style="{ color: row.total_failed > 0 ? 'var(--el-color-danger)' : '' }">
              {{ row.total_failed }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="耗时" width="70" align="center">
          <template #default="{ row }">
            {{ row.duration_ms ? `${row.duration_ms}ms` : '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="error_message" label="错误" min-width="150" show-overflow-tooltip />
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, MoreFilled } from '@element-plus/icons-vue'
import type { FormInstance, FormRules } from 'element-plus'
import {
  getScannerList,
  createScanner,
  updateScanner,
  deleteScanner,
  testConnection,
  triggerSync,
  getSyncLogs,
} from '@/api/scanner'
import type { ScannerConfig, ScannerCreateParams, SyncLog } from '@/types'

// ── 状态 ──────────────────────────────────────────────
const loading = ref(false)
const scannerList = ref<ScannerConfig[]>([])
const showCreateDialog = ref(false)
const editingScanner = ref<ScannerConfig | null>(null)
const submitting = ref(false)
const testingId = ref<string | null>(null)
const syncingId = ref<string | null>(null)
const showLogsDialog = ref(false)
const syncLogs = ref<SyncLog[]>([])
const logsLoading = ref(false)

const formRef = ref<FormInstance>()
const formData = reactive<ScannerCreateParams>({
  name: '',
  scanner_type: 'xray',
  base_url: '',
  api_token: '',
  webhook_secret: '',
  enabled: true,
  remark: '',
})

const formRules: FormRules = {
  name: [{ required: true, message: '请输入名称', trigger: 'blur' }],
  scanner_type: [{ required: true, message: '请选择类型', trigger: 'change' }],
  base_url: [
    { required: true, message: '请输入 API 地址', trigger: 'blur' },
    { type: 'url', message: '请输入有效的 URL', trigger: 'blur' },
  ],
  api_token: [{ required: true, message: '请输入 API Token', trigger: 'blur' }],
}

// ── 生命周期 ──────────────────────────────────────────
onMounted(() => {
  fetchList()
})

// ── 数据加载 ──────────────────────────────────────────
async function fetchList() {
  loading.value = true
  try {
    const res = await getScannerList()
    scannerList.value = res.data || []
  } catch {
    scannerList.value = []
  } finally {
    loading.value = false
  }
}

// ── 表单提交 ──────────────────────────────────────────
function resetForm() {
  formData.name = ''
  formData.scanner_type = 'xray'
  formData.base_url = ''
  formData.api_token = ''
  formData.webhook_secret = ''
  formData.enabled = true
  formData.remark = ''
  editingScanner.value = null
}

async function handleSubmit() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  submitting.value = true
  try {
    if (editingScanner.value) {
      await updateScanner(editingScanner.value.id, formData)
      ElMessage.success('更新成功')
    } else {
      await createScanner(formData)
      ElMessage.success('创建成功')
    }
    showCreateDialog.value = false
    resetForm()
    await fetchList()
  } catch (e: any) {
    ElMessage.error(e?.message || '操作失败')
  } finally {
    submitting.value = false
  }
}

// ── 操作 ──────────────────────────────────────────────
async function handleTest(scanner: ScannerConfig) {
  testingId.value = scanner.id
  try {
    const res = await testConnection(scanner.id)
    const result = res.data
    if (result.success) {
      ElMessage.success(`连接成功（${result.latency_ms}ms）：${result.message}`)
    } else {
      ElMessage.warning(`连接失败：${result.message}`)
    }
  } catch (e: any) {
    ElMessage.error(e?.message || '测试连接失败')
  } finally {
    testingId.value = null
  }
}

async function handleSync(scanner: ScannerConfig) {
  syncingId.value = scanner.id
  try {
    await ElMessageBox.confirm(
      `确认从「${scanner.name}」同步漏洞？这将拉取该扫描器的最新数据并入库。`,
      '确认同步',
      { type: 'info' },
    )
    const res = await triggerSync(scanner.id)
    const stats = res.data
    ElMessage.success(
      `同步完成：拉取 ${stats.total_fetched} 条，新增 ${stats.total_created} 条，` +
      `去重 ${stats.total_duplicate} 条，失败 ${stats.total_failed} 条（${stats.duration_ms}ms）`,
    )
    await fetchList()
  } catch (e: any) {
    if (e !== 'cancel') {
      ElMessage.error(e?.message || '同步失败')
    }
  } finally {
    syncingId.value = null
  }
}

async function showLogs(scanner: ScannerConfig) {
  showLogsDialog.value = true
  logsLoading.value = true
  try {
    const res = await getSyncLogs(scanner.id, 30)
    syncLogs.value = res.data || []
  } catch {
    syncLogs.value = []
  } finally {
    logsLoading.value = false
  }
}

async function handleCommand(cmd: string, scanner: ScannerConfig) {
  if (cmd === 'edit') {
    editingScanner.value = scanner
    Object.assign(formData, {
      name: scanner.name,
      scanner_type: scanner.scanner_type,
      base_url: scanner.base_url,
      api_token: '', // 安全考虑不回填
      webhook_secret: '',
      enabled: scanner.enabled,
      remark: scanner.remark || '',
    })
    showCreateDialog.value = true
  } else if (cmd === 'toggle') {
    try {
      await updateScanner(scanner.id, { enabled: !scanner.enabled })
      ElMessage.success(scanner.enabled ? '已禁用' : '已启用')
      await fetchList()
    } catch (e: any) {
      ElMessage.error(e?.message || '操作失败')
    }
  } else if (cmd === 'delete') {
    try {
      await ElMessageBox.confirm(
        `确认删除扫描器「${scanner.name}」？此操作不可撤销。`,
        '确认删除',
        { type: 'warning' },
      )
      await deleteScanner(scanner.id)
      ElMessage.success('删除成功')
      await fetchList()
    } catch (e: any) {
      if (e !== 'cancel') {
        ElMessage.error(e?.message || '删除失败')
      }
    }
  }
}

// ── 工具函数 ──────────────────────────────────────────
function scannerTypeLabel(type: string) {
  const map: Record<string, string> = {
    xray: '长亭洞态 X',
    nessus: 'Nessus',
    nsfocus_ess: '绿盟 ESS',
    tenable_sc: 'Tenable SC',
    tenable_io: 'Tenable.io',
  }
  return map[type] || type
}

function scannerTypeTag(type: string) {
  const map: Record<string, string> = {
    xray: '',
    nessus: 'warning',
    nsfocus_ess: 'success',
    tenable_sc: 'info',
    tenable_io: 'info',
  }
  return map[type] || 'info'
}

function syncStatusType(status: string | null) {
  const map: Record<string, string> = {
    success: 'success',
    partial: 'warning',
    failed: 'danger',
  }
  return map[status || ''] || 'info'
}

function syncStatusLabel(status: string | null) {
  const map: Record<string, string> = {
    success: '成功',
    partial: '部分成功',
    failed: '失败',
  }
  return map[status || ''] || '未知'
}

function formatTime(dt: string | null) {
  if (!dt) return '-'
  try {
    const d = new Date(dt)
    return d.toLocaleString('zh-CN', {
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
    })
  } catch {
    return dt
  }
}
</script>

<style scoped>
.scanner-page {
  padding: 0;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 20px;
}

.page-header__left {
  flex: 1;
}

.page-title {
  margin: 0 0 4px 0;
  font-size: 20px;
  font-weight: 600;
}

.page-desc {
  margin: 0;
  color: var(--el-text-color-secondary);
  font-size: 14px;
}

.sync-info {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
}

.sync-status-tag {
  font-size: 11px;
}

.sync-time {
  font-size: 11px;
  color: var(--el-text-color-secondary);
}

.text-muted {
  color: var(--el-text-color-placeholder);
  font-size: 13px;
}
</style>
