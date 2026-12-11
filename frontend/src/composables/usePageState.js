import { onMounted, onUnmounted, reactive, ref, watch } from 'vue'
import { deletePageState, getPageState, putPageState } from '../api/pageState'

export function usePageState(page, factory) {
  const state = reactive(factory())
  const loaded = ref(false)
  const syncError = ref('')
  let timer = null
  let retryTimer = null
  let skip = true
  let resolveReady
  const ready = new Promise((resolve) => {
    resolveReady = resolve
  })

  async function restore() {
    try {
      const data = await getPageState(page)
      if (data?.state) {
        Object.assign(state, factory(), data.state)
      }
      syncError.value = ''
    } catch (error) {
      syncError.value = String(error.message || '').trim() || '页面进度读取失败'
    } finally {
      loaded.value = true
      skip = false
      if (resolveReady) {
        resolveReady()
        resolveReady = null
      }
    }
  }

  function snapshot() {
    return JSON.parse(JSON.stringify(state))
  }

  const MAX_STATE_BYTES = 64 * 1024

  function byteLength(text) {
    return new TextEncoder().encode(text).length
  }

  function isRetryable(error) {
    return error?.status === 0 || (error?.status ?? 0) >= 500
  }

  async function save() {
    const payload = snapshot()
    const size = byteLength(JSON.stringify(payload))
    if (size > MAX_STATE_BYTES) {
      syncError.value = `页面进度 ${Math.round(size / 1024)}KB 超过 64KB 上限，未保存，刷新页面会丢失当前进度`
      return
    }
    try {
      await putPageState(page, payload)
      syncError.value = ''
    } catch (error) {
      syncError.value = String(error.message || '').trim() || '页面进度保存失败'
      if (retryTimer || !isRetryable(error)) return
      retryTimer = setTimeout(() => {
        retryTimer = null
        save()
      }, 3000)
    }
  }

  function schedule() {
    if (timer) clearTimeout(timer)
    timer = setTimeout(save, 500)
  }

  async function reset() {
    if (timer) clearTimeout(timer)
    if (retryTimer) clearTimeout(retryTimer)
    retryTimer = null
    try {
      await deletePageState(page)
    } finally {
      Object.assign(state, factory())
      skip = true
      loaded.value = true
      setTimeout(() => {
        skip = false
      }, 0)
    }
  }

  watch(
    state,
    () => {
      if (!skip && loaded.value) schedule()
    },
    { deep: true }
  )

  onMounted(restore)
  onUnmounted(() => {
    if (timer) clearTimeout(timer)
    if (retryTimer) clearTimeout(retryTimer)
  })

  return reactive({ state, loaded, ready, syncError, restore, save, reset })
}
