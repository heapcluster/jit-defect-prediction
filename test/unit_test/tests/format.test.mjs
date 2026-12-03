// === AI 辅助说明 ===
// 本文件共 9 条测试用例（参数化断言按用例统计）
// [AI生成]：8 条（用例骨架与参数化数据由大模型生成，人工逐条复核断言后原样采纳）
// [AI生成-人工修改]：1 条（人工补充 maskHash 的 head+4 截断边界：12 位不截断、13 位截断）
// [手写]：0 条
// 使用工具：CodeBuddy（Claude Opus 6）
// 提示词见：prompts/unit_frontend_format_01.md
// 人工审核：2026-12-03 逐条对照 format.js 复核，记录见 ../review_record.md
import { describe, it } from 'node:test'
import assert from 'node:assert/strict'
import {
  errorDetailText,
  formatNumber,
  formatPercent,
  formatTime,
  humanError,
  maskHash,
  shortId,
  statusType
} from '../../../frontend/src/utils/format.js'

describe('format helpers', () => {
  // [AI生成] 正常/边界：百分比格式化与空值回落
  it('formats percentages with configurable digits', () => {
    assert.equal(formatPercent(0.8234), '82.34%')
    assert.equal(formatPercent(1, 0), '100%')
    assert.equal(formatPercent(null), '—')
    assert.equal(formatPercent('abc'), '—')
  })

  // [AI生成] 正常/边界：数字格式化去除无意义小数
  it('formats numbers and removes trailing zeros', () => {
    assert.equal(formatNumber(1.234567, 4), '1.2346')
    assert.equal(formatNumber('2.5000', 4), '2.5')
    assert.equal(formatNumber(undefined), '—')
  })

  // [AI生成-人工修改] 正常/边界：长哈希截断与短哈希原样返回（人工补 12/13 位边界）
  it('masks long commit hashes only', () => {
    assert.equal(maskHash('a'.repeat(40), 8), 'aaaaaaaa…')
    assert.equal(maskHash('a'.repeat(12), 8), 'aaaaaaaaaaaa')
    assert.equal(maskHash('a'.repeat(13), 8), 'aaaaaaaa…')
    assert.equal(maskHash('abc'), 'abc')
    assert.equal(maskHash(null), '—')
  })

  // [AI生成] 正常/边界：ID 前缀剥离与长度截断
  it('shortens prefixed ids', () => {
    assert.equal(shortId('job_1234567890abcdef'), '12345678')
    assert.equal(shortId('plain'), 'plain')
    assert.equal(shortId(null), '—')
  })

  // [AI生成] 正常/边界：时间格式与非法输入回落
  it('formats valid timestamps and preserves invalid ones', () => {
    assert.match(formatTime('2026-11-28T10:20:30'), /^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$/)
    assert.equal(formatTime('not-a-date'), 'not-a-date')
    assert.equal(formatTime(''), '—')
  })

  // [AI生成] 正常/边界：状态到 Element 标签类型映射
  it('maps all status branches', () => {
    assert.equal(statusType('available'), 'success')
    assert.equal(statusType('ready'), 'success')
    assert.equal(statusType('success'), 'success')
    assert.equal(statusType('failed'), 'danger')
    assert.equal(statusType('missing'), 'danger')
    assert.equal(statusType('running'), 'warning')
    assert.equal(statusType('queued'), 'info')
    assert.equal(statusType(undefined), 'info')
  })
})

describe('error helpers', () => {
  // [AI生成] 正常输入：表头不匹配详情
  it('describes column mismatch', () => {
    const error = {
      message: '表头不符',
      detail: { mismatch: { column_index: 8, expected: 'nd', actual: 'num_dir' } }
    }
    assert.equal(errorDetailText(error), '第 8 列期望 nd，实际 num_dir')
    assert.equal(humanError(error), '表头不符（第 8 列期望 nd，实际 num_dir）')
  })

  // [AI生成] 正常/边界：非法行和重复哈希详情
  it('describes invalid rows and duplicate hashes', () => {
    assert.equal(errorDetailText({ detail: { invalid_rows: [2, 5] } }), '非法行号：2、5')
    assert.equal(errorDetailText({ detail: { duplicate_commit_hash: 'abc' } }), '重复提交：abc')
    assert.equal(errorDetailText({ detail: {} }), '')
  })

  // [AI生成] 边界：无详情时使用原始错误消息
  it('falls back to the original message', () => {
    assert.equal(humanError({ message: '请求失败' }), '请求失败')
    assert.equal(humanError({}), '请求失败')
  })
})
