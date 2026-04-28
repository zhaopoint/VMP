/**
 * 扫描器管理 API
 */
import request from '@/utils/request'
import type {
  ScannerConfig,
  ScannerDetail,
  ScannerCreateParams,
  ScannerUpdateParams,
  TestConnectionResult,
  SyncLog,
  SyncStats,
} from '@/types'

/** 获取扫描器列表 */
export function getScannerList(scannerType?: string) {
  return request.get<ScannerConfig[]>('/scanners', {
    params: scannerType ? { scanner_type: scannerType } : {},
  })
}

/** 获取扫描器详情 */
export function getScannerDetail(id: string) {
  return request.get<ScannerDetail>(`/scanners/${id}`)
}

/** 创建扫描器 */
export function createScanner(data: ScannerCreateParams) {
  return request.post<ScannerConfig>('/scanners', data)
}

/** 更新扫描器 */
export function updateScanner(id: string, data: ScannerUpdateParams) {
  return request.patch<ScannerConfig>(`/scanners/${id}`, data)
}

/** 删除扫描器 */
export function deleteScanner(id: string) {
  return request.delete(`/scanners/${id}`)
}

/** 测试连通性 */
export function testConnection(id: string) {
  return request.post<TestConnectionResult>(`/scanners/${id}/test`)
}

/** 手动触发同步 */
export function triggerSync(id: string) {
  return request.post<SyncStats>(`/scanners/${id}/sync`)
}

/** 获取同步日志 */
export function getSyncLogs(scannerId: string, limit = 20) {
  return request.get<SyncLog[]>(`/scanners/${scannerId}/sync-logs`, {
    params: { limit },
  })
}

/** Webhook 健康检查 */
export function webhookHealth() {
  return request.get('/webhook/health')
}
