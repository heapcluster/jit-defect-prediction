/**
 * ECharts 深色配色：与 tokens.css 保持一致，避免各页面重复硬编码。
 */
export const CHART = {
  ink: '#cccccc',
  muted: '#9d9d9d',
  soft: '#868686',
  rule: '#2b2b2b',
  ruleStrong: '#3c3c3c',
  accent: '#6f8cff',
  red: '#f48771',
  amber: '#d7ba7d',
  green: '#89d185',
  purple: '#c586c0',
  series: ['#6f8cff', '#89d185', '#d7ba7d', '#c586c0', '#4ec9b0', '#f48771']
}

export const axisLine = { lineStyle: { color: CHART.ruleStrong } }

export const splitLine = { lineStyle: { color: CHART.rule } }

export const axisLabel = { color: CHART.muted, fontSize: 12 }

export const tooltipStyle = {
  backgroundColor: '#202020',
  borderColor: '#2b2b2b',
  textStyle: { color: CHART.ink, fontSize: 12 }
}
