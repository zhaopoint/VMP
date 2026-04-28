import { get, post, patch, del } from '@/utils/request'
import type {
  Asset,
  AssetCreateParams,
  PageResponse,
} from '@/types'

/** 资产列表 */
export function getAssetList(params?: {
  page?: number
  page_size?: number
  keyword?: string
  team?: string
  importance?: number
  is_active?: boolean
  has_vulns?: boolean
  sort_by?: string
  sort_order?: string
}) {
  return get<PageResponse<Asset>>('/assets', params)
}

/** 资产详情 */
export function getAssetDetail(id: string) {
  return get<Asset>(`/assets/${id}`)
}

/** 创建资产 */
export function createAsset(data: AssetCreateParams) {
  return post<Asset>('/assets', data)
}

/** 更新资产 */
export function updateAsset(id: string, data: Partial<AssetCreateParams>) {
  return patch<Asset>(`/assets/${id}`, data)
}

/** 删除资产 */
export function deleteAsset(id: string) {
  return del(`/assets/${id}`)
}
