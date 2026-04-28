<template>
  <div class="asset-list-page">
    <!-- 工具栏 -->
    <div class="toolbar">
      <div class="toolbar-left">
        <el-input
          v-model="query.keyword"
          placeholder="搜索 IP/域名/主机名..."
          clearable
          style="width: 260px"
          :prefix-icon="Search"
          @keyup.enter="handleSearch"
          @clear="handleSearch"
        />
        <el-select v-model="query.importance" placeholder="重要性" clearable style="width: 120px" @change="handleSearch">
          <el-option v-for="i in 5" :key="i" :label="`${i} 星`" :value="i" />
        </el-select>
        <el-select v-model="query.is_active" placeholder="状态" clearable style="width: 100px" @change="handleSearch">
          <el-option label="活跃" :value="true" />
          <el-option label="停用" :value="false" />
        </el-select>
        <el-button :icon="Search" type="primary" @click="handleSearch">搜索</el-button>
        <el-button :icon="Refresh" @click="handleReset">重置</el-button>
      </div>
      <div class="toolbar-right">
        <el-button type="primary" :icon="Plus" @click="handleCreate">新增资产</el-button>
      </div>
    </div>

    <!-- 数据表格 -->
    <el-table :data="tableData" v-loading="loading" stripe border style="width: 100%">
      <el-table-column prop="ip" label="IP 地址" width="160" show-overflow-tooltip />
      <el-table-column prop="domain" label="域名" min-width="180" show-overflow-tooltip />
      <el-table-column prop="hostname" label="主机名" width="150" show-overflow-tooltip />
      <el-table-column prop="team" label="归属团队" width="140" show-overflow-tooltip />
      <el-table-column prop="owner" label="负责人" width="100" show-overflow-tooltip />
      <el-table-column prop="importance" label="重要性" width="100" align="center">
        <template #default="{ row }">
          <el-rate v-model="row.importance" disabled :max="5" size="small" />
        </template>
      </el-table-column>
      <el-table-column prop="os" label="操作系统" width="120" show-overflow-tooltip />
      <el-table-column prop="vuln_count" label="漏洞数" width="90" align="center">
        <template #default="{ row }">
          <el-tag :type="row.vuln_count > 0 ? 'danger' : 'success'" size="small">
            {{ row.vuln_count }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="is_active" label="状态" width="80" align="center">
        <template #default="{ row }">
          <el-tag :type="row.is_active ? 'success' : 'info'" size="small">
            {{ row.is_active ? '活跃' : '停用' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="160" fixed="right">
        <template #default="{ row }">
          <el-button type="primary" link size="small" @click="handleEdit(row)">编辑</el-button>
          <el-button type="danger" link size="small" @click="handleDelete(row)">删除</el-button>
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

    <!-- 创建/编辑弹框 -->
    <el-dialog v-model="formVisible" :title="editingId ? '编辑资产' : '新增资产'" width="600px" @close="resetForm">
      <el-form :model="form" :rules="formRules" ref="formRef" label-width="100px">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="IP 地址" prop="ip">
              <el-input v-model="form.ip" placeholder="如 192.168.1.100" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="域名" prop="domain">
              <el-input v-model="form.domain" placeholder="如 api.example.com" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="主机名">
              <el-input v-model="form.hostname" placeholder="主机名" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="操作系统">
              <el-input v-model="form.os" placeholder="如 CentOS 7 / Ubuntu 22.04" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="协议">
              <el-input v-model="form.protocol" placeholder="如 HTTPS" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="重要性">
              <el-rate v-model="form.importance" :max="5" show-text :texts="['很低', '低', '中', '高', '极高']" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="归属团队">
              <el-input v-model="form.team" placeholder="如 基础架构组" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="负责人">
              <el-input v-model="form.owner" placeholder="姓名" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="负责人邮箱">
          <el-input v-model="form.owner_email" placeholder="email" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="form.description" type="textarea" :rows="3" placeholder="资产描述..." />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="formVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="submitForm">确认</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { Search, Refresh, Plus } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import type { FormInstance, FormRules } from 'element-plus'
import { getAssetList, createAsset, updateAsset, deleteAsset } from '@/api/asset'
import type { Asset, AssetCreateParams } from '@/types'

const loading = ref(false)
const tableData = ref<Asset[]>([])
const total = ref(0)
const formVisible = ref(false)
const submitting = ref(false)
const editingId = ref<string | null>(null)
const formRef = ref<FormInstance>()

const query = reactive({
  page: 1,
  page_size: 20,
  keyword: '',
  importance: undefined as number | undefined,
  is_active: undefined as boolean | undefined,
})

const form = reactive<AssetCreateParams>({
  ip: '',
  domain: '',
  hostname: '',
  os: '',
  protocol: '',
  importance: 3,
  team: '',
  owner: '',
  owner_email: '',
  description: '',
})

const formRules: FormRules = {}

async function fetchData() {
  loading.value = true
  try {
    const res = await getAssetList(query)
    tableData.value = res.data.items || []
    total.value = res.data.total || 0
  } catch (e: any) {
    console.error('获取资产列表失败', e)
  } finally {
    loading.value = false
  }
}

function handleSearch() {
  query.page = 1
  fetchData()
}

function handleReset() {
  query.keyword = ''
  query.importance = undefined
  query.is_active = undefined
  query.page = 1
  fetchData()
}

function handleCreate() {
  editingId.value = null
  resetForm()
  formVisible.value = true
}

function handleEdit(row: Asset) {
  editingId.value = row.id
  Object.assign(form, {
    ip: row.ip || '',
    domain: row.domain || '',
    hostname: row.hostname || '',
    os: row.os || '',
    protocol: row.protocol || '',
    importance: row.importance,
    team: row.team || '',
    owner: row.owner || '',
    owner_email: row.owner_email || '',
    description: row.description || '',
  })
  formVisible.value = true
}

function resetForm() {
  Object.assign(form, {
    ip: '', domain: '', hostname: '', os: '', protocol: '',
    importance: 3, team: '', owner: '', owner_email: '', description: '',
  })
}

async function submitForm() {
  submitting.value = true
  try {
    if (editingId.value) {
      await updateAsset(editingId.value, form)
      ElMessage.success('资产更新成功')
    } else {
      await createAsset(form)
      ElMessage.success('资产创建成功')
    }
    formVisible.value = false
    fetchData()
  } catch (e: any) {
    ElMessage.error(e.message || '操作失败')
  } finally {
    submitting.value = false
  }
}

async function handleDelete(row: Asset) {
  try {
    await ElMessageBox.confirm(
      `确认删除资产 "${row.ip || row.domain || row.hostname}"？关联的漏洞不会被删除。`,
      '确认删除',
      { type: 'warning' },
    )
    await deleteAsset(row.id)
    ElMessage.success('资产已删除')
    fetchData()
  } catch {
    // 用户取消
  }
}

onMounted(fetchData)
</script>

<style scoped>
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
}

.pagination-wrapper {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}
</style>
