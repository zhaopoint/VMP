<template>
  <div class="dashboard" v-loading="loading">
    <!-- ── 概览数字卡片 ──────────────────────────────── -->
    <el-row :gutter="20" class="stat-cards">
      <el-col :span="6" v-for="stat in statCards" :key="stat.label">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-icon" :style="{ background: stat.color }">
            <el-icon :size="24"><component :is="stat.icon" /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ stat.value }}</div>
            <div class="stat-label">{{ stat.label }}</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- ── 图表区域：趋势 + 等级分布 ─────────────────── -->
    <el-row :gutter="20" style="margin-top: 20px;">
      <el-col :span="16">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header">
              <span>漏洞趋势（近 30 天）</span>
              <el-radio-group v-model="trendDays" size="small" @change="fetchTrend">
                <el-radio-button :value="7">7天</el-radio-button>
                <el-radio-button :value="30">30天</el-radio-button>
                <el-radio-button :value="90">90天</el-radio-button>
              </el-radio-group>
            </div>
          </template>
          <div ref="trendChartRef" class="chart-container"></div>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card shadow="hover">
          <template #header>
            <span>漏洞等级分布</span>
          </template>
          <div ref="severityChartRef" class="chart-container"></div>
        </el-card>
      </el-col>
    </el-row>

    <!-- ── 来源分布 + Top 未修复 ────────────────────── -->
    <el-row :gutter="20" style="margin-top: 20px;">
      <el-col :span="8">
        <el-card shadow="hover">
          <template #header>
            <span>漏洞来源分布</span>
          </template>
          <div ref="sourceChartRef" class="chart-container"></div>
        </el-card>
      </el-col>
      <el-col :span="16">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header">
              <span>Top 未修复漏洞</span>
              <el-tag type="danger" size="small" v-if="topUnfixed">
                共 {{ topUnfixed.total }} 个未修复
              </el-tag>
            </div>
          </template>
          <el-table
            :data="topUnfixed?.items || []"
            stripe
            style="width: 100%"
            :max-height="340"
            size="small"
          >
            <el-table-column label="漏洞标题" min-width="240" show-overflow-tooltip>
              <template #default="{ row }">
                <router-link
                  :to="`/vulns/${row.id}`"
                  class="vuln-link"
                >{{ row.title }}</router-link>
              </template>
            </el-table-column>
            <el-table-column label="等级" width="90" align="center">
              <template #default="{ row }">
                <el-tag :type="severityTagType(row.severity)" size="small" effect="dark">
                  {{ severityLabel(row.severity) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="类型" prop="vuln_type" width="100" show-overflow-tooltip />
            <el-table-column label="资产" min-width="150" show-overflow-tooltip>
              <template #default="{ row }">
                {{ row.asset_ip || row.asset_domain || '-' }}
              </template>
            </el-table-column>
            <el-table-column label="状态" width="100" align="center">
              <template #default="{ row }">
                <el-tag size="small" :type="statusTagType(row.status)">
                  {{ statusLabel(row.status) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="已开放" width="90" align="center">
              <template #default="{ row }">
                <span :class="{ 'text-danger': row.days_open >= 7 }">
                  {{ row.days_open }} 天
                </span>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onBeforeUnmount, nextTick } from 'vue'
import * as echarts from 'echarts'
import type { ECharts } from 'echarts'
import { getOverview, getTrend, getBySeverity, getBySource, getTopUnfixed } from '@/api/stats'
import type {
  OverviewStats,
  TrendStats,
  SeverityStats,
  SourceStats,
  TopUnfixedStats,
} from '@/types'

// ── 数据 ──
const loading = ref(true)
const overview = ref<OverviewStats | null>(null)
const trendData = ref<TrendStats | null>(null)
const severityData = ref<SeverityStats | null>(null)
const sourceData = ref<SourceStats | null>(null)
const topUnfixed = ref<TopUnfixedStats | null>(null)
const trendDays = ref(30)

// ── 图表引用 ──
const trendChartRef = ref<HTMLElement>()
const severityChartRef = ref<HTMLElement>()
const sourceChartRef = ref<HTMLElement>()
let trendChart: ECharts | null = null
let severityChart: ECharts | null = null
let sourceChart: ECharts | null = null

// ── 等级颜色映射 ──
const SEVERITY_COLORS: Record<string, string> = {
  critical: '#F56C6C',
  high: '#E6A23C',
  medium: '#409EFF',
  low: '#67C23A',
  info: '#909399',
}

const SEVERITY_LABELS: Record<string, string> = {
  critical: '严重',
  high: '高危',
  medium: '中危',
  low: '低危',
  info: '信息',
}

const STATUS_LABELS: Record<string, string> = {
  open: '待处理',
  in_progress: '修复中',
  pending_verify: '待验证',
  fixed: '已修复',
  false_positive: '误报',
  accepted_risk: '已接受',
}

// ── 计算属性：概览卡片 ──
const statCards = computed(() => {
  if (!overview.value) {
    return [
      { label: '今日新增', value: '--', icon: 'Warning', color: '#e6a23c' },
      { label: '待修复', value: '--', icon: 'CircleCheck', color: '#f56c6c' },
      { label: '修复率', value: '--', icon: 'TrendCharts', color: '#67c23a' },
      { label: 'SLA 达标率', value: '--', icon: 'Timer', color: '#409eff' },
    ]
  }
  const o = overview.value
  return [
    { label: '今日新增', value: o.today_new, icon: 'Warning', color: '#e6a23c' },
    { label: '待修复', value: o.open_total, icon: 'CircleCheck', color: '#f56c6c' },
    { label: '修复率', value: `${o.fix_rate}%`, icon: 'TrendCharts', color: '#67c23a' },
    { label: 'SLA 达标率', value: `${o.sla_compliance_rate}%`, icon: 'Timer', color: '#409eff' },
  ]
})

// ── 辅助函数 ──
function severityTagType(sev: string) {
  const map: Record<string, string> = { critical: 'danger', high: 'warning', medium: '', low: 'success', info: 'info' }
  return map[sev] || 'info'
}
function severityLabel(sev: string) {
  return SEVERITY_LABELS[sev] || sev
}
function statusTagType(status: string) {
  const map: Record<string, string> = { open: 'danger', in_progress: 'warning', pending_verify: '', fixed: 'success', false_positive: 'info', accepted_risk: 'info' }
  return map[status] || 'info'
}
function statusLabel(status: string) {
  return STATUS_LABELS[status] || status
}

// ── ECharts 初始化 ──
function initCharts() {
  if (trendChartRef.value) {
    trendChart = echarts.init(trendChartRef.value)
  }
  if (severityChartRef.value) {
    severityChart = echarts.init(severityChartRef.value)
  }
  if (sourceChartRef.value) {
    sourceChart = echarts.init(sourceChartRef.value)
  }
}

function handleResize() {
  trendChart?.resize()
  severityChart?.resize()
  sourceChart?.resize()
}

// ── 渲染趋势图 ──
function renderTrend() {
  if (!trendChart || !trendData.value) return
  const dates = trendData.value.points.map(p => p.date)
  trendChart.setOption({
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'cross' },
    },
    legend: {
      data: ['新增', '修复'],
      top: 0,
    },
    grid: {
      left: 50, right: 20, top: 40, bottom: 30,
    },
    xAxis: {
      type: 'category',
      data: dates,
      axisLabel: {
        formatter: (val: string) => val.slice(5), // MM-DD
        fontSize: 11,
      },
    },
    yAxis: {
      type: 'value',
      minInterval: 1,
      axisLabel: { fontSize: 11 },
    },
    series: [
      {
        name: '新增',
        type: 'line',
        data: trendData.value.points.map(p => p.new_count),
        smooth: true,
        itemStyle: { color: '#E6A23C' },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(230,162,60,0.25)' },
            { offset: 1, color: 'rgba(230,162,60,0.02)' },
          ]),
        },
        symbol: 'circle',
        symbolSize: 4,
      },
      {
        name: '修复',
        type: 'line',
        data: trendData.value.points.map(p => p.fixed_count),
        smooth: true,
        itemStyle: { color: '#67C23A' },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(103,194,58,0.25)' },
            { offset: 1, color: 'rgba(103,194,58,0.02)' },
          ]),
        },
        symbol: 'circle',
        symbolSize: 4,
      },
    ],
  })
}

// ── 渲染等级分布饼图 ──
function renderSeverity() {
  if (!severityChart || !severityData.value) return
  const data = severityData.value.distribution
    .filter(b => b.total > 0)
    .map(b => ({
      name: SEVERITY_LABELS[b.severity] || b.severity,
      value: b.total,
      itemStyle: { color: SEVERITY_COLORS[b.severity] || '#909399' },
    }))

  severityChart.setOption({
    tooltip: {
      trigger: 'item',
      formatter: '{b}: {c} ({d}%)',
    },
    legend: {
      orient: 'vertical',
      right: 10,
      top: 'center',
      textStyle: { fontSize: 12 },
    },
    series: [
      {
        type: 'pie',
        radius: ['40%', '70%'],
        center: ['40%', '50%'],
        avoidLabelOverlap: false,
        label: { show: false },
        emphasis: {
          label: { show: true, fontSize: 14, fontWeight: 'bold' },
        },
        data,
      },
    ],
  })
}

// ── 渲染来源分布柱状图 ──
function renderSource() {
  if (!sourceChart || !sourceData.value) return
  const dist = sourceData.value.distribution
  const sources = dist.map(b => {
    const labelMap: Record<string, string> = {
      xray: '洞态 X',
      manual: '手动录入',
      pentest: '渗透测试',
    }
    return labelMap[b.source] || b.source
  })
  const totals = dist.map(b => b.total)
  const opens = dist.map(b => b.open_count)

  sourceChart.setOption({
    tooltip: { trigger: 'axis' },
    legend: {
      data: ['总数', '未修复'],
      top: 0,
    },
    grid: {
      left: 60, right: 20, top: 40, bottom: 30,
    },
    xAxis: {
      type: 'category',
      data: sources,
      axisLabel: { fontSize: 12 },
    },
    yAxis: {
      type: 'value',
      minInterval: 1,
    },
    series: [
      {
        name: '总数',
        type: 'bar',
        data: totals,
        itemStyle: { color: '#409EFF', borderRadius: [4, 4, 0, 0] },
        barMaxWidth: 40,
      },
      {
        name: '未修复',
        type: 'bar',
        data: opens,
        itemStyle: { color: '#F56C6C', borderRadius: [4, 4, 0, 0] },
        barMaxWidth: 40,
      },
    ],
  })
}

// ── 数据加载 ──
async function fetchAll() {
  loading.value = true
  try {
    const [overviewRes, trendRes, severityRes, sourceRes, topRes] = await Promise.all([
      getOverview(),
      getTrend(trendDays.value),
      getBySeverity(),
      getBySource(),
      getTopUnfixed(10),
    ])
    overview.value = overviewRes.data
    trendData.value = trendRes.data
    severityData.value = severityRes.data
    sourceData.value = sourceRes.data
    topUnfixed.value = topRes.data

    await nextTick()
    renderTrend()
    renderSeverity()
    renderSource()
  } catch (e) {
    console.error('Dashboard 数据加载失败:', e)
  } finally {
    loading.value = false
  }
}

async function fetchTrend() {
  try {
    const res = await getTrend(trendDays.value)
    trendData.value = res.data
    await nextTick()
    renderTrend()
  } catch (e) {
    console.error('趋势数据加载失败:', e)
  }
}

// ── 生命周期 ──
onMounted(() => {
  initCharts()
  fetchAll()
  window.addEventListener('resize', handleResize)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  trendChart?.dispose()
  severityChart?.dispose()
  sourceChart?.dispose()
})
</script>

<style scoped>
.stat-card {
  display: flex;
  align-items: center;
  gap: 16px;
}

.stat-icon {
  width: 56px;
  height: 56px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  flex-shrink: 0;
}

.stat-info {
  flex: 1;
  min-width: 0;
}

.stat-value {
  font-size: 28px;
  font-weight: 600;
  color: #333;
  line-height: 1.2;
}

.stat-label {
  font-size: 14px;
  color: #999;
  margin-top: 4px;
}

.chart-container {
  height: 300px;
  width: 100%;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.vuln-link {
  color: #409eff;
  text-decoration: none;
}
.vuln-link:hover {
  text-decoration: underline;
}

.text-danger {
  color: #f56c6c;
  font-weight: 600;
}
</style>
