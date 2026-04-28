import { get, post, patch, del } from '@/utils/request'
import type {
  Vulnerability,
  VulnCreateParams,
  VulnQuickCreateParams,
  VulnTransitionParams,
  VulnBatchAssignParams,
  VulnBatchCloseParams,
  VulnQueryParams,
  DuplicateCheckResult,
  BulkResult,
  PageResponse,
} from '@/types'

/** 漏洞列表查询 */
export function getVulnList(params: VulnQueryParams) {
  return get<PageResponse<Vulnerability>>('/vulns', params)
}

/** 获取漏洞详情 */
export function getVulnDetail(id: string) {
  return get<Vulnerability>(`/vulns/${id}`)
}

/** 标准录入漏洞 */
export function createVuln(data: VulnCreateParams) {
  return post<Vulnerability>('/vulns', data)
}

/** 快速录入漏洞 */
export function createVulnQuick(data: VulnQuickCreateParams) {
  return post<Vulnerability>('/vulns/quick', data)
}

/** 更新漏洞 */
export function updateVuln(id: string, data: Partial<VulnCreateParams>) {
  return patch<Vulnerability>(`/vulns/${id}`, data)
}

/** 删除漏洞 */
export function deleteVuln(id: string) {
  return del(`/vulns/${id}`)
}

/** 录入前重复检测 */
export function checkDuplicate(params: {
  title: string
  asset_ip?: string
  vuln_type?: string
  asset_path?: string
}) {
  return get<DuplicateCheckResult>('/vulns/check-duplicate', params)
}

/** 状态流转 */
export function transitionVuln(id: string, data: VulnTransitionParams) {
  return post<Vulnerability>(`/vulns/${id}/transition`, data)
}

/** 批量指派 */
export function batchAssignVulns(data: VulnBatchAssignParams) {
  return post<BulkResult>('/vulns/batch/assign', data)
}

/** 批量关闭 */
export function batchCloseVulns(data: VulnBatchCloseParams) {
  return post<BulkResult>('/vulns/batch/close', data)
}
