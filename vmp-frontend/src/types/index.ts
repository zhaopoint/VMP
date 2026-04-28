/** API 统一响应结构 */
export interface ApiResponse<T = any> {
  code: string
  message: string
  data: T
}

/** 分页响应 */
export interface PageResponse<T = any> {
  items: T[]
  total: number
  page: number
  page_size: number
  pages: number
}

/** Token 响应 */
export interface TokenData {
  access_token: string
  refresh_token: string
  token_type: string
  expires_in: number
}

/** 用户信息 */
export interface UserInfo {
  id: string
  name: string
  role: 'admin' | 'security_expert' | 'security_director' | 'biz_owner' | 'read_only'
  avatar_url: string | null
  email: string | null
  mobile: string | null
  department: string | null
  is_active: boolean
  last_login_at: string | null
  created_at: string | null
}

/** 漏洞信息 */
export interface Vulnerability {
  id: string
  source: string
  source_id: string
  fingerprint: string
  title: string
  description: string
  vuln_type: string
  cve_id: string | null
  cwe_id: string | null
  cvss_score: number | null
  cvss_vector: string
  business_impact: number
  priority: 'critical' | 'high' | 'medium' | 'low' | 'info'
  asset_id: string | null
  asset_ip: string | null
  asset_domain: string | null
  asset_port: number | null
  asset_path: string | null
  status: 'open' | 'in_progress' | 'pending_verify' | 'fixed' | 'false_positive' | 'accepted_risk'
  severity: 'critical' | 'high' | 'medium' | 'low' | 'info'
  assignee_id: string | null
  reporter_id: string | null
  poc: string | null
  solution: string | null
  references: string[] | null
  tags: string[] | null
  discovered_at: string | null
  reported_at: string | null
  assigned_at: string | null
  deadline: string | null
  fixed_at: string | null
  verified_at: string | null
  feishu_ticket_id: string | null
  feishu_doc_url: string | null
  created_at: string | null
  updated_at: string | null
}

/** 漏洞创建请求 */
export interface VulnCreateParams {
  title: string
  description?: string
  vuln_type?: string
  cve_id?: string
  cwe_id?: string
  cvss_score?: number
  cvss_vector?: string
  severity?: string
  priority?: string
  business_impact?: number
  asset_ip?: string
  asset_domain?: string
  asset_port?: number
  asset_path?: string
  poc?: string
  solution?: string
  references?: string[]
  tags?: string[]
  source?: string
  discovered_at?: string
}

/** 漏洞快速创建请求 */
export interface VulnQuickCreateParams {
  title: string
  severity?: string
  asset_ip?: string
}

/** 漏洞状态流转请求 */
export interface VulnTransitionParams {
  target_status: string
  remark?: string
}

/** 漏洞批量操作请求 */
export interface VulnBatchAssignParams {
  vuln_ids: string[]
  assignee_id: string
}

export interface VulnBatchCloseParams {
  vuln_ids: string[]
  reason: string
  close_as?: string
}

/** 资产信息 */
export interface Asset {
  id: string
  ip: string | null
  domain: string | null
  hostname: string | null
  port_list: number[] | null
  os: string | null
  protocol: string | null
  team: string | null
  owner: string | null
  owner_email: string | null
  importance: number
  tags: string[] | null
  description: string | null
  is_active: boolean
  vuln_count: number
  created_at: string | null
  updated_at: string | null
}

/** 资产创建/更新请求 */
export interface AssetCreateParams {
  ip?: string
  domain?: string
  hostname?: string
  port_list?: number[]
  os?: string
  protocol?: string
  team?: string
  owner?: string
  owner_email?: string
  importance?: number
  tags?: string[]
  description?: string
}

/** 审计日志 */
export interface AuditLog {
  id: string
  vuln_id: string | null
  action: string
  old_value: Record<string, any> | null
  new_value: Record<string, any> | null
  operator_id: string | null
  operator_name: string | null
  remark: string | null
  created_at: string | null
}

/** 重复检测结果 */
export interface DuplicateCheckResult {
  duplicate: boolean
  existing: Vulnerability | null
}

/** 批量操作结果 */
export interface BulkResult {
  success_count: number
  fail_count: number
  failed_ids: string[]
  errors: string[]
}

/** 漏洞列表查询参数 */
export interface VulnQueryParams {
  page?: number
  page_size?: number
  keyword?: string
  status?: string
  severity?: string
  priority?: string
  source?: string
  vuln_type?: string
  asset_ip?: string
  asset_domain?: string
  assignee_id?: string
  reporter_id?: string
  tag?: string
  has_cve?: boolean
  has_poc?: boolean
  discovered_start?: string
  discovered_end?: string
  sort_by?: string
  sort_order?: string
}

// ── 扫描器 ──────────────────────────────────────────────

/** 扫描器配置 */
export interface ScannerConfig {
  id: string
  name: string
  scanner_type: string
  base_url: string
  enabled: boolean
  last_sync_at: string | null
  last_sync_status: string | null
  remark: string | null
  created_at: string | null
  updated_at: string | null
}

/** 扫描器详情（含同步日志） */
export interface ScannerDetail extends ScannerConfig {
  recent_sync_logs: SyncLog[] | null
}

/** 扫描器创建请求 */
export interface ScannerCreateParams {
  name: string
  scanner_type: string
  base_url: string
  api_token: string
  webhook_secret?: string
  enabled?: boolean
  extra_config?: Record<string, any>
  remark?: string
}

/** 扫描器更新请求 */
export interface ScannerUpdateParams {
  name?: string
  base_url?: string
  api_token?: string
  webhook_secret?: string
  enabled?: boolean
  extra_config?: Record<string, any>
  remark?: string
}

/** 连通性测试结果 */
export interface TestConnectionResult {
  success: boolean
  message: string
  latency_ms: number
}

/** 同步日志 */
export interface SyncLog {
  id: string
  scanner_id: string | null
  scanner_type: string
  sync_type: string
  status: 'success' | 'partial' | 'failed'
  total_fetched: number
  total_created: number
  total_duplicate: number
  total_failed: number
  duration_ms: number | null
  error_message: string | null
  created_at: string | null
}

/** 同步统计结果 */
export interface SyncStats {
  total_fetched: number
  total_created: number
  total_duplicate: number
  total_failed: number
  duration_ms: number
  errors: string[]
}

// ── Dashboard 统计 ──────────────────────────────────────

/** 概览统计 */
export interface OverviewStats {
  today_new: number
  open_total: number
  fix_rate: number
  sla_compliance_rate: number
  critical_open: number
  high_open: number
  total: number
}

/** 趋势单日数据点 */
export interface TrendDayPoint {
  date: string
  new_count: number
  fixed_count: number
}

/** 趋势统计 */
export interface TrendStats {
  days: number
  points: TrendDayPoint[]
}

/** 单个等级分布 */
export interface SeverityBucket {
  severity: string
  total: number
  open_count: number
}

/** 等级分布统计 */
export interface SeverityStats {
  distribution: SeverityBucket[]
}

/** 单个来源分布 */
export interface SourceBucket {
  source: string
  total: number
  open_count: number
}

/** 来源分布统计 */
export interface SourceStats {
  distribution: SourceBucket[]
}

/** Top 未修复漏洞 */
export interface TopUnfixedVuln {
  id: string
  title: string
  severity: string
  asset_ip: string | null
  asset_domain: string | null
  vuln_type: string | null
  status: string
  discovered_at: string | null
  days_open: number
}

/** Top 未修复统计 */
export interface TopUnfixedStats {
  total: number
  items: TopUnfixedVuln[]
}
