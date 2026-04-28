<template>
  <div class="vuln-list-page">
    <!-- 搜索与操作栏 -->
    <div class="toolbar">
      <div class="toolbar-left">
        <el-input
          v-model="query.keyword"
          placeholder="搜索标题/CVE/类型..."
          clearable
          style="width: 260px"
          :prefix-icon="Search"
          @keyup.enter="handleSearch"
          @clear="handleSearch"
        />
        <el-select v-model="query.status" placeholder="状态" clearable style="width: 130px" @change="handleSearch">
          <el-option v-for="item in statusOptions" :key="item.value" :label="item.label" :value="item.value" />
        </el-select>
        <el-select v-model="query.severity" placeholder="严重程度" clearable style="width: 130px" @change="handleSearch">
          <el-option v-for="item in severityOptions" :key="item.value" :label="item.label" :value="item.value" />
        </el-select>
        <el-select v-model="query.source" placeholder="来源" clearable style="width: 120px" @change="handleSearch">
          <el-option label="手动录入" value="manual" />
          <el-option label="长亭洞态" value="xray" />
          <el-option label="渗透测试" value="pentest" />
        </el-select>
        <el-button :icon="Search" type="primary" @click="handleSearch">搜索</el-button>
        <el-button :icon="Refresh" @click="handleReset">重置</el-button>
      </div>
      <div class="toolbar-right">
        <template v-if="selectedIds.length > 0">
          <el-button type="warning" :icon="User" @click="handleBatchAssign">批量指派 ({{ selectedIds.length }})</el-button>
          <el-button type="danger" :icon="CircleClose" @click="handleBatchClose">批量关闭 ({{ selectedIds.length }})</el-button>
        </template>
        <el-button type="primary" :icon="Plus" @click="$router.push('/vulns/create')">录入漏洞</el-button>
        <el-dropdown trigger="click" @command="handleExport">
          <el-button :icon="Download">导出</el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="current">导出当前页</el-dropdown-item>
              <el-dropdown-item command="all">导出全部</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </div>

    <!-- 统计卡片 -->
    <div class="stat-cards">
      <div class="stat-card" v-for="item in statCards" :key="item.key" :style="{ borderTopColor: item.color }">
        <div class="stat-value" :style="{ color: item.color }">{{ item.value }}</div>
        <div class="stat-label">{{ item.label }}</div>
      </div>
    </div>

    <!-- 数据表格 -->
    <el-table
      :data="tableData"
      v-loading="loading"
      stripe
      border
      style="width: 100%"
      @selection-change="handleSelectionChange"
      @sort-change="handleSortChange"
    >
      <el-table-column type="selection" width="50" fixed />
      <el-table-column prop="title" label="漏洞标题" min-width="240" fixed show-overflow-tooltip>
        <template #default="{ row }">
          <router-link :to="`/vulns/${row.id}`" class="vuln-title-link">
            {{ row.title }}
          </router-link>
          <el-tag v-if="row.cve_id" size="small" type="info" style="margin-left: 8px">{{ row.cve_id }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="severity" label="等级" width="100" align="center">
        <template #default="{ row }">
          <el-tag :type="severityTagType(row.severity)" effect="dark" size="small">
            {{ severityLabel(row.severity) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="status" label="状态" width="110" align="center">
        <template #default="{ row }">
          <el-tag :type="statusTagType(row.status)" size="small">
            {{ statusLabel(row.status) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="asset_ip" label="资产 IP" width="150" show-overflow-tooltip />
      <el-table-column prop="vuln_type" label="类型" width="110" show-overflow-tooltip />
      <el-table-column prop="source" label="来源" width="100" align="center">
        <template #default="{ row }">
          {{ sourceLabel(row.source) }}
        </template>
      </el-table-column>
      <el-table-column prop="cvss_score" label="CVSS" width="80" align="center" sortable="custom">
        <template #default="{ row }">
          <span v-if="row.cvss_score" :class="cvssClass(row.cvss_score)">{{ row.cvss_score.toFixed(1) }}</span>
          <span v-else class="text-muted">-</span>
        </template>
      </el-table-column>
      <el-table-column prop="assignee_id" label="责任人" width="100" align="center" />
      <el-table-column prop="discovered_at" label="发现时间" width="170" sortable="custom">
        <template #default="{ row }">
          {{ formatDate(row.discovered_at) }}
        </template>
      </el-table-column>
      <el-table-column label="操作" width="140" fixed="right">
        <template #default="{ row }">
          <el-button type="primary" link size="small" @click="$router.push(`/vulns/${row.id}`)">
            详情
          </el-button>
          <el-dropdown trigger="click" @command="(cmd: string) => handleRowAction(cmd, row)">
            <el-button type="primary" link size="small">更多</el-button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item v-for="act in getAvailableActions(row.status)" :key="act.key" :command="act.key">
                  {{ act.label }}
                </el-dropdown-item>
                <el-dropdown-item command="assign" divided>指派</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </template>
      </el-table-column>
    </el-table>

    <!-- 分页 -->
    <div class="pagination-wrapper">
      <el-pagination
        v-model:current-page="query.page"
        v-model:page-size="query.page_size"
        :total="total"
        :page-sizes="[20, 50, 100]"
        layout="total, sizes, prev, pager, next, jumper"
        background
        @size-change="fetchData"
        @current-change="fetchData"
      />
    </div>

    <!-- 状态流转弹框 -->
    <el-dialog v-model="transitionVisible" :title="`状态变更 → ${transitionTargetLabel}`" width="480px">
      <el-form>
        <el-form-item label="当前状态">
          <el-tag>{{ statusLabel(currentVuln?.status || '') }}</el-tag>
          <span style="margin: 0 12px">→</span>
          <el-tag :type="statusTagType(transitionForm.target_status)">{{ transitionTargetLabel }}</el-tag>
        </el-form-item>
        <el-form-item label="备注说明">
          <el-input v-model="transitionForm.remark" type="textarea" :rows="3" placeholder="请输入变更原因..." />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="transitionVisible = false">取消</el-button>
        <el-button type="primary" :loading="transitionLoading" @click="submitTransition">确认</el-button>
      </template>
    </el-dialog>

    <!-- 批量指派弹框 -->
    <el-dialog v-model="assignVisible" title="批量指派" width="480px">
      <el-form>
        <el-form-item label="已选漏洞">
          <el-tag>共 {{ selectedIds.length }} 个</el-tag>
        </el-form-item>
        <el-form-item label="指派给" required>
          <el-input v-model="assignForm.assignee_id" placeholder="输入修复人飞书 ID" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="assignVisible = false">取消</el-button>
        <el-button type="primary" :loading="batchLoading" @click="submitBatchAssign">确认指派</el-button>
      </template>
    </el-dialog>

    <!-- 批量关闭弹框 -->
    <el-dialog v-model="closeVisible" title="批量关闭" width="480px">
      <el-form>
        <el-form-item label="已选漏洞">
          <el-tag>共 {{ selectedIds.length }} 个</el-tag>
        </el-form-item>
        <el-form-item label="关闭方式">
          <el-radio-group v-model="closeForm.close_as">
            <el-radio value="fixed">标记修复</el-radio>
            <el-radio value="false_positive">标记误报</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="关闭原因" required>
          <el-input v-model="closeForm.reason" type="textarea" :rows="3" placeholder="请输入关闭原因..." />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="closeVisible = false">取消</el-button>
        <el-button type="danger" :loading="batchLoading" @click="submitBatchClose">确认关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { Search, Refresh, Plus, Download, User, CircleClose } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getVulnList, transitionVuln, batchAssignVulns, batchCloseVulns } from '@/api/vuln'
import type { Vulnerability, VulnQueryParams } from '@/types'

// ── 数据状态 ──────────────────────────────────────────────
const loading = ref(false)
const tableData = ref<Vulnerability[]>([])
const total = ref(0)
const selectedIds = ref<string[]>([])
const selectedRows = ref<Vulnerability[]>([])

const query = reactive<VulnQueryParams>({
  page: 1,
  page_size: 20,
  keyword: '',
  status: '',
  severity: '',
  source: '',
  sort_by: 'created_at',
  sort_order: 'desc',
})

// ── 统计卡片 ──────────────────────────────────────────────
const statCards = computed(() => [
  { key: 'total', label: '全部漏洞', value: total.value, color: '#409eff' },
  { key: 'open', label: '待处理', value: countByStatus('open'), color: '#e6a23c' },
  { key: 'critical', label: '严重', value: countBySeverity('critical'), color: '#f56c6c' },
  { key: 'fixed', label: '已修复', value: countByStatus('fixed'), color: '#67c23a' },
])

function countByStatus(status: string) {
  return tableData.value.filter((v) => v.status === status).length
}
function countBySeverity(severity: string) {
  return tableData.value.filter((v) => v.severity === severity).length
}

// ── 选项 ─────────────────────────────────────────────────
const statusOptions = [
  { value: 'open', label: '待处理' },
  { value: 'in_progress', label: '修复中' },
  { value: 'pending_verify', label: '待验证' },
  { value: 'fixed', label: '已修复' },
  { value: 'false_positive', label: '误报' },
  { value: 'accepted_risk', label: '接受风险' },
]

const severityOptions = [
  { value: 'critical', label: '严重' },
  { value: 'high', label: '高危' },
  { value: 'medium', label: '中危' },
  { value: 'low', label: '低危' },
  { value: 'info', label: '信息' },
]

// ── 标签映射 ──────────────────────────────────────────────
const severityLabels: Record<string, string> = { critical: '严重', high: '高危', medium: '中危', low: '低危', info: '信息' }
const statusLabels: Record<string, string> = { open: '待处理', in_progress: '修复中', pending_verify: '待验证', fixed: '已修复', false_positive: '误报', accepted_risk: '接受风险' }
const sourceLabels: Record<string, string> = { xray: '长亭洞态', manual: '手动录入', pentest: '渗透测试' }

function severityLabel(s: string) { return severityLabels[s] || s }
function statusLabel(s: string) { return statusLabels[s] || s }
function sourceLabel(s: string) { return sourceLabels[s] || s }
function severityTagType(s: string) { return ({ critical: 'danger', high: 'warning', medium: '', low: 'info', info: 'info' } as any)[s] || '' }
function statusTagType(s: string) { return ({ open: 'warning', in_progress: '', pending_verify: '', fixed: 'success', false_positive: 'info', accepted_risk: 'info' } as any)[s] || '' }

function cvssClass(score: number) {
  if (score >= 9) return 'cvss-critical'
  if (score >= 7) return 'cvss-high'
  if (score >= 4) return 'cvss-medium'
  return 'cvss-low'
}

function formatDate(dateStr: string | null) {
  if (!dateStr) return '-'
  return new Date(dateStr).toLocaleString('zh-CN', { year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' })
}

// ── 状态流转 ──────────────────────────────────────────────
const transitionVisible = ref(false)
const transitionLoading = ref(false)
const currentVuln = ref<Vulnerability | null>(null)
const transitionForm = reactive({ target_status: '', remark: '' })

const transitionTargetLabel = computed(() => statusLabel(transitionForm.target_status))

const STATUS_ACTIONS: Record<string, Array<{ key: string; label: string; target: string }>> = {
  open: [
    { key: 'start_fix', label: '开始修复', target: 'in_progress' },
    { key: 'mark_fp', label: '标记误报', target: 'false_positive' },
    { key: 'accept_risk', label: '接受风险', target: 'accepted_risk' },
  ],
  in_progress: [
    { key: 'submit_verify', label: '提交验证', target: 'pending_verify' },
    { key: 'reopen', label: '重新打开', target: 'open' },
    { key: 'mark_fp', label: '标记误报', target: 'false_positive' },
  ],
  pending_verify: [
    { key: 'verify_pass', label: '验证通过', target: 'fixed' },
    { key: 'verify_fail', label: '验证失败', target: 'in_progress' },
  ],
  fixed: [
    { key: 'reopen', label: '重新打开', target: 'open' },
  ],
  false_positive: [
    { key: 'reopen', label: '重新打开', target: 'open' },
  ],
  accepted_risk: [
    { key: 'reopen', label: '重新打开', target: 'open' },
  ],
}

function getAvailableActions(status: string) {
  return STATUS_ACTIONS[status] || []
}

// ── 批量操作 ──────────────────────────────────────────────
const assignVisible = ref(false)
const closeVisible = ref(false)
const batchLoading = ref(false)
const assignForm = reactive({ assignee_id: '' })
const closeForm = reactive({ close_as: 'fixed', reason: '' })

// ── 数据加载 ──────────────────────────────────────────────
async function fetchData() {
  loading.value = true
  try {
    const res = await getVulnList(query)
    tableData.value = res.data.items || []
    total.value = res.data.total || 0
  } catch (e: any) {
    console.error('获取漏洞列表失败', e)
  } finally {
    loading.value = false
  }
}

function handleSearch() {
  query.page = 1
  fetchData()
}

function handleReset() {
  Object.assign(query, {
    keyword: '',
    status: '',
    severity: '',
    source: '',
    page: 1,
    sort_by: 'created_at',
    sort_order: 'desc',
  })
  fetchData()
}

function handleSortChange({ prop, order }: any) {
  query.sort_by = prop || 'created_at'
  query.sort_order = order === 'ascending' ? 'asc' : 'desc'
  fetchData()
}

function handleSelectionChange(rows: Vulnerability[]) {
  selectedRows.value = rows
  selectedIds.value = rows.map((r) => r.id)
}

// ── 操作处理 ──────────────────────────────────────────────
async function handleRowAction(cmd: string, row: Vulnerability) {
  if (cmd === 'assign') {
    selectedIds.value = [row.id]
    assignForm.assignee_id = ''
    assignVisible.value = true
    return
  }

  const action = getAvailableActions(row.status)?.find((a) => a.key === cmd)
  if (!action) return

  currentVuln.value = row
  transitionForm.target_status = action.target
  transitionForm.remark = ''
  transitionVisible.value = true
}

async function submitTransition() {
  if (!currentVuln.value) return
  transitionLoading.value = true
  try {
    await transitionVuln(currentVuln.value.id, {
      target_status: transitionForm.target_status,
      remark: transitionForm.remark,
    })
    ElMessage.success('状态变更成功')
    transitionVisible.value = false
    fetchData()
  } catch (e: any) {
    ElMessage.error(e.message || '操作失败')
  } finally {
    transitionLoading.value = false
  }
}

function handleBatchAssign() {
  assignForm.assignee_id = ''
  assignVisible.value = true
}

async function submitBatchAssign() {
  if (!assignForm.assignee_id) {
    ElMessage.warning('请输入修复人 ID')
    return
  }
  batchLoading.value = true
  try {
    const res = await batchAssignVulns({
      vuln_ids: selectedIds.value,
      assignee_id: assignForm.assignee_id,
    })
    ElMessage.success(`成功指派 ${res.data.success_count} 个漏洞`)
    if (res.data.fail_count > 0) {
      ElMessage.warning(`${res.data.fail_count} 个漏洞指派失败`)
    }
    assignVisible.value = false
    selectedIds.value = []
    fetchData()
  } catch (e: any) {
    ElMessage.error(e.message || '批量指派失败')
  } finally {
    batchLoading.value = false
  }
}

function handleBatchClose() {
  closeForm.reason = ''
  closeForm.close_as = 'fixed'
  closeVisible.value = true
}

async function submitBatchClose() {
  if (!closeForm.reason) {
    ElMessage.warning('请输入关闭原因')
    return
  }
  batchLoading.value = true
  try {
    const res = await batchCloseVulns({
      vuln_ids: selectedIds.value,
      reason: closeForm.reason,
      close_as: closeForm.close_as,
    })
    ElMessage.success(`成功关闭 ${res.data.success_count} 个漏洞`)
    closeVisible.value = false
    selectedIds.value = []
    fetchData()
  } catch (e: any) {
    ElMessage.error(e.message || '批量关闭失败')
  } finally {
    batchLoading.value = false
  }
}

function handleExport(_cmd: string) {
  // Sprint 2 暂不实现导出功能
  ElMessage.info('导出功能将在后续版本实现')
}

// ── 初始化 ────────────────────────────────────────────────
onMounted(() => {
  fetchData()
})
</script>

<style scoped>
.vuln-list-page {
  padding: 0;
}

.toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  flex-wrap: wrap;
  gap: 12px;
}

.toolbar-left, .toolbar-right {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.stat-cards {
  display: flex;
  gap: 16px;
  margin-bottom: 16px;
}

.stat-card {
  flex: 1;
  background: #fff;
  border-radius: 8px;
  padding: 16px 20px;
  border-top: 3px solid;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.06);
}

.stat-value {
  font-size: 28px;
  font-weight: 700;
  line-height: 1.2;
}

.stat-label {
  font-size: 13px;
  color: #909399;
  margin-top: 4px;
}

.vuln-title-link {
  color: #409eff;
  text-decoration: none;
  font-weight: 500;
}
.vuln-title-link:hover {
  text-decoration: underline;
}

.cvss-critical { color: #f56c6c; font-weight: 700; }
.cvss-high { color: #e6a23c; font-weight: 600; }
.cvss-medium { color: #409eff; }
.cvss-low { color: #67c23a; }

.text-muted { color: #c0c4cc; }

.pagination-wrapper {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}
</style>
