import { get } from '@/utils/request'
import type {
  OverviewStats,
  TrendStats,
  SeverityStats,
  SourceStats,
  TopUnfixedStats,
} from '@/types'

/** Dashboard 概览统计 */
export function getOverview() {
  return get<OverviewStats>('/stats/overview')
}

/** 漏洞趋势（N天） */
export function getTrend(days: number = 30) {
  return get<TrendStats>('/stats/trend', { days })
}

/** 按严重等级分布 */
export function getBySeverity() {
  return get<SeverityStats>('/stats/by_severity')
}

/** 按来源分布 */
export function getBySource() {
  return get<SourceStats>('/stats/by_source')
}

/** Top N 未修复漏洞 */
export function getTopUnfixed(limit: number = 10) {
  return get<TopUnfixedStats>('/stats/top_unfixed', { limit })
}
