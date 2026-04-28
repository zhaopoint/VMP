<template>
  <div class="vuln-detail-page" v-loading="loading">
    <template v-if="vuln">
      <!-- 顶部信息 -->
      <div class="detail-header">
        <div class="header-left">
          <el-button :icon="ArrowLeft" @click="$router.push('/vulns')">返回列表</el-button>
          <div class="title-section">
            <h2>{{ vuln.title }}</h2>
            <div class="title-tags">
              <el-tag :type="severityTagType(vuln.severity)" effect="dark" size="small">
                {{ severityLabel(vuln.severity) }}
              </el-tag>
              <el-tag :type="statusTagType(vuln.status)" size="small">
                {{ statusLabel(vuln.status) }}
              </el-tag>
              <el-tag v-if="vuln.cve_id" size="small" type="info">{{ vuln.cve_id }}</el-tag>
              <el-tag v-if="vuln.source" size="small" type="info">{{ sourceLabel(vuln.source) }}</el-tag>
              <el-tag v-for="tag in vuln.tags" :key="tag" size="small" effect="plain">{{ tag }}</el-tag>
            </div>
          </div>
        </div>
        <div class="header-actions">
          <el-dropdown trigger="click" @command="handleAction">
            <el-button type="primary">状态操作</el-button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item v-for="act in availableActions" :key="act.key" :command="act">
                  {{ act.label }}
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
          <el-button type="danger" plain v-if="userStore.isAdmin" @click="handleDelete">删除</el-button>
        </div>
      </div>

      <!-- 主体内容 -->
      <el-row :gutter="20">
        <!-- 左侧：漏洞信息 -->
        <el-col :span="16">
          <el-card shadow="never">
            <template #header>
              <span class="card-title">漏洞信息</span>
            </template>
            <el-descriptions :column="2" border size="small">
              <el-descriptions-item label="漏洞类型">{{ vuln.vuln_type || '-' }}</el-descriptions-item>
              <el-descriptions-item label="CVSS 评分">
                <span :class="cvssClass(vuln.cvss_score || 0)">{{ vuln.cvss_score?.toFixed(1) || '-' }}</span>
                <span v-if="vuln.cvss_vector" style="color: #909399; margin-left: 8px; font-size: 12px">{{ vuln.cvss_vector }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="CWE">{{ vuln.cwe_id || '-' }}</el-descriptions-item>
              <el-descriptions-item label="业务影响">
                <el-rate v-model="vuln.business_impact" disabled :max="5" size="small" />
              </el-descriptions-item>
              <el-descriptions-item label="来源">{{ sourceLabel(vuln.source) }}</el-descriptions-item>
              <el-descriptions-item label="来源 ID">{{ vuln.source_id || '-' }}</el-descriptions-item>
            </el-descriptions>
          </el-card>

          <el-card shadow="never" style="margin-top: 16px">
            <template #header>
              <span class="card-title">漏洞描述</span>
            </template>
            <div class="content-block" v-if="vuln.description">{{ vuln.description }}</div>
            <el-empty v-else description="暂无描述" :image-size="60" />
          </el-card>

          <el-card shadow="never" style="margin-top: 16px" v-if="vuln.poc">
            <template #header>
              <span class="card-title">验证 PoC</span>
            </template>
            <el-input type="textarea" :model-value="vuln.poc" :rows="6" readonly />
          </el-card>

          <el-card shadow="never" style="margin-top: 16px" v-if="vuln.solution">
            <template #header>
              <span class="card-title">修复建议</span>
            </template>
            <div class="content-block">{{ vuln.solution }}</div>
          </el-card>

          <el-card shadow="never" style="margin-top: 16px" v-if="vuln.references?.length">
            <template #header>
              <span class="card-title">参考链接</span>
            </template>
            <div v-for="(ref, i) in vuln.references" :key="i" style="margin-bottom: 4px">
              <el-link :href="ref" target="_blank" type="primary">{{ ref }}</el-link>
            </div>
          </el-card>
        </el-col>

        <!-- 右侧：资产信息 + 时间 + 操作历史 -->
        <el-col :span="8">
          <el-card shadow="never">
            <template #header>
              <span class="card-title">资产信息</span>
            </template>
            <el-descriptions :column="1" border size="small">
              <el-descriptions-item label="IP">{{ vuln.asset_ip || '-' }}</el-descriptions-item>
              <el-descriptions-item label="域名">{{ vuln.asset_domain || '-' }}</el-descriptions-item>
              <el-descriptions-item label="端口">{{ vuln.asset_port || '-' }}</el-descriptions-item>
              <el-descriptions-item label="路径">{{ vuln.asset_path || '-' }}</el-descriptions-item>
            </el-descriptions>
          </el-card>

          <el-card shadow="never" style="margin-top: 16px">
            <template #header>
              <span class="card-title">人员与时间</span>
            </template>
            <el-descriptions :column="1" border size="small">
              <el-descriptions-item label="报告人">{{ vuln.reporter_id || '-' }}</el-descriptions-item>
              <el-descriptions-item label="责任人">{{ vuln.assignee_id || '-' }}</el-descriptions-item>
              <el-descriptions-item label="发现时间">{{ formatDate(vuln.discovered_at) }}</el-descriptions-item>
              <el-descriptions-item label="上报时间">{{ formatDate(vuln.reported_at) }}</el-descriptions-item>
              <el-descriptions-item label="分配时间">{{ formatDate(vuln.assigned_at) }}</el-descriptions-item>
              <el-descriptions-item label="SLA 截止">
                <span v-if="vuln.deadline" :class="{ 'text-danger': isOverdue(vuln.deadline) }">
                  {{ formatDate(vuln.deadline) }}
                  <el-tag v-if="isOverdue(vuln.deadline)" type="danger" size="small">已超期</el-tag>
                </span>
                <span v-else>-</span>
              </el-descriptions-item>
              <el-descriptions-item label="修复时间">{{ formatDate(vuln.fixed_at) }}</el-descriptions-item>
              <el-descriptions-item label="验证时间">{{ formatDate(vuln.verified_at) }}</el-descriptions-item>
            </el-descriptions>
          </el-card>

          <el-card shadow="never" style="margin-top: 16px">
            <template #header>
              <span class="card-title">操作历史</span>
            </template>
            <el-timeline v-if="auditLogs.length">
              <el-timeline-item
                v-for="log in auditLogs"
                :key="log.id"
                :timestamp="formatDate(log.created_at)"
                placement="top"
                :type="logActionType(log.action)"
              >
                <div class="timeline-item">
                  <div class="timeline-action">{{ actionLabel(log.action) }}</div>
                  <div v-if="log.operator_name || log.operator_id" class="timeline-operator">
                    {{ log.operator_name || log.operator_id }}
                  </div>
                  <div v-if="log.remark" class="timeline-remark">"{{ log.remark }}"</div>
                </div>
              </el-timeline-item>
            </el-timeline>
            <el-empty v-else description="暂无操作记录" :image-size="60" />
          </el-card>
        </el-col>
      </el-row>
    </template>

    <!-- 状态流转弹框 -->
    <el-dialog v-model="transitionVisible" :title="`状态变更 → ${transitionTargetLabel}`" width="480px">
      <el-form>
        <el-form-item label="当前状态">
          <el-tag>{{ statusLabel(vuln?.status || '') }}</el-tag>
          <span style="margin: 0 12px">→</span>
          <el-tag :type="statusTagType(transitionForm.target_status)">{{ transitionTargetLabel }}</el-tag>
        </el-form-item>
        <el-form-item label="备注说明">
          <el-input v-model="transitionForm.remark" type="textarea" :rows="3" placeholder="请输入变更原因..." />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="transitionVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="submitTransition">确认</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowLeft } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getVulnDetail, transitionVuln, deleteVuln } from '@/api/vuln'
import { useUserStore } from '@/store/user'
import type { Vulnerability, AuditLog } from '@/types'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const loading = ref(false)
const submitting = ref(false)
const vuln = ref<Vulnerability | null>(null)
const auditLogs = ref<AuditLog[]>([])

// 状态流转
const transitionVisible = ref(false)
const transitionForm = reactive({ target_status: '', remark: '' })
const transitionTargetLabel = computed(() => statusLabel(transitionForm.target_status))

// 标签映射
const severityLabels: Record<string, string> = { critical: '严重', high: '高危', medium: '中危', low: '低危', info: '信息' }
const statusLabels: Record<string, string> = { open: '待处理', in_progress: '修复中', pending_verify: '待验证', fixed: '已修复', false_positive: '误报', accepted_risk: '接受风险' }
const sourceLabels: Record<string, string> = { xray: '长亭洞态', manual: '手动录入', pentest: '渗透测试' }
const actionLabels: Record<string, string> = {
  create: '创建漏洞',
  update: '更新信息',
  transition: '状态变更',
  assign: '指派责任人',
  delete: '删除漏洞',
  batch_close: '批量关闭',
}

function severityLabel(s: string) { return severityLabels[s] || s }
function statusLabel(s: string) { return statusLabels[s] || s }
function sourceLabel(s: string) { return sourceLabels[s] || s }
function actionLabel(a: string) { return actionLabels[a] || a }
function severityTagType(s: string) { return ({ critical: 'danger', high: 'warning', medium: '', low: 'info', info: 'info' } as any)[s] || '' }
function statusTagType(s: string) { return ({ open: 'warning', in_progress: '', pending_verify: '', fixed: 'success', false_positive: 'info', accepted_risk: 'info' } as any)[s] || '' }
function logActionType(action: string) {
  return ({ create: 'primary', transition: 'warning', delete: 'danger', assign: 'success' } as any)[action] || 'info'
}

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

function isOverdue(deadline: string) {
  return new Date(deadline) < new Date()
}

// 状态流转可用动作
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
  fixed: [{ key: 'reopen', label: '重新打开', target: 'open' }],
  false_positive: [{ key: 'reopen', label: '重新打开', target: 'open' }],
  accepted_risk: [{ key: 'reopen', label: '重新打开', target: 'open' }],
}

const availableActions = computed(() => {
  if (!vuln.value) return []
  return STATUS_ACTIONS[vuln.value.status] || []
})

// 加载数据
async function fetchDetail() {
  const id = route.params.id as string
  if (!id) return
  loading.value = true
  try {
    const res = await getVulnDetail(id)
    vuln.value = res.data
    // 从 audit_logs 关系中获取（API 已通过 selectin 加载）
    auditLogs.value = (vuln.value as any).audit_logs || []
  } catch (e: any) {
    ElMessage.error(e.message || '加载失败')
    router.push('/vulns')
  } finally {
    loading.value = false
  }
}

function handleAction(action: { key: string; label: string; target: string }) {
  transitionForm.target_status = action.target
  transitionForm.remark = ''
  transitionVisible.value = true
}

async function submitTransition() {
  if (!vuln.value) return
  submitting.value = true
  try {
    const res = await transitionVuln(vuln.value.id, {
      target_status: transitionForm.target_status,
      remark: transitionForm.remark,
    })
    vuln.value = res.data
    auditLogs.value = (res.data as any).audit_logs || []
    transitionVisible.value = false
    ElMessage.success('状态变更成功')
  } catch (e: any) {
    ElMessage.error(e.message || '操作失败')
  } finally {
    submitting.value = false
  }
}

async function handleDelete() {
  if (!vuln.value) return
  try {
    await ElMessageBox.confirm('确认删除该漏洞？此操作不可撤销。', '确认删除', {
      type: 'warning',
      confirmButtonText: '确认删除',
      cancelButtonText: '取消',
    })
    await deleteVuln(vuln.value.id)
    ElMessage.success('漏洞已删除')
    router.push('/vulns')
  } catch {
    // 用户取消
  }
}

onMounted(fetchDetail)
watch(() => route.params.id, fetchDetail)
</script>

<style scoped>
.detail-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 20px;
}

.header-left {
  display: flex;
  align-items: flex-start;
  gap: 16px;
}

.title-section h2 {
  margin: 0 0 8px 0;
  font-size: 20px;
  color: #303133;
}

.title-tags {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}

.header-actions {
  display: flex;
  gap: 8px;
}

.card-title {
  font-weight: 600;
  font-size: 15px;
}

.content-block {
  font-size: 14px;
  line-height: 1.8;
  color: #606266;
  white-space: pre-wrap;
}

.cvss-critical { color: #f56c6c; font-weight: 700; }
.cvss-high { color: #e6a23c; font-weight: 600; }
.cvss-medium { color: #409eff; }
.cvss-low { color: #67c23a; }

.text-danger { color: #f56c6c; font-weight: 600; }

.timeline-item {
  font-size: 13px;
}
.timeline-action {
  font-weight: 600;
  color: #303133;
}
.timeline-operator {
  color: #909399;
  margin-top: 2px;
}
.timeline-remark {
  color: #606266;
  margin-top: 4px;
  font-style: italic;
}
</style>
