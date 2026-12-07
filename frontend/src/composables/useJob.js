import { computed, onUnmounted, ref, watch } from 'vue'
import { cancelJob, getJob } from '../api/jobs'

const POLL_INTERVAL = 3000

function elapsedSeconds(data) {
  const startText = data?.started_at || data?.created_at
  if (!startText) return 0
  const start = new Date(startText).getTime()
  const endText = data?.finished_at
  const end = endText ? new Date(endText).getTime() : Date.now()
  if (Number.isNaN(start) || Number.isNaN(end)) return 0
  return Math.max(0, Math.round((end - start) / 1000))
}

export function useJob() {
  const job = ref(null)
  const elapsed = ref(0)
  const error = ref('')
  let timer = null
  let ticker = null

  const status = computed(() => job.value?.status || 'idle')
  const isRunning = computed(() => status.value === 'queued' || status.value === 'running')
  const isSuccess = computed(() => status.value === 'success')
  const isFailed = computed(() => status.value === 'failed')
  const isCancelled = computed(() => status.value === 'cancelled')
  const progress = computed(() => {
    if (!job.value || !job.value.total) return 0
    return Math.min(100, Math.round((job.value.done / job.value.total) * 100))
  })

  function stop() {
    if (timer) clearTimeout(timer)
    if (ticker) clearInterval(ticker)
    timer = null
    ticker = null
  }

  function startTicker() {
    if (ticker) return
    ticker = setInterval(() => {
      elapsed.value = elapsedSeconds(job.value)
    }, 1000)
  }

  async function poll(jobId) {
    try {
      const data = await getJob(jobId)
      job.value = data
      if (['success', 'failed', 'cancelled'].includes(data.status)) {
        stop()
      } else {
        timer = setTimeout(() => poll(jobId), POLL_INTERVAL)
      }
    } catch (requestError) {
      error.value = requestError.message
      stop()
    }
  }

  function track(jobId, total = 0) {
    stop()
    error.value = ''
    job.value = { job_id: jobId, status: 'queued', done: 0, total, current_stage: '排队中' }
    poll(jobId)
  }

  function adopt(data) {
    stop()
    error.value = ''
    job.value = data
    poll(data.job_id)
  }

  async function cancel() {
    if (!job.value?.job_id) return
    await cancelJob(job.value.job_id)
    await poll(job.value.job_id)
  }

  function reset() {
    stop()
    job.value = null
    error.value = ''
  }

  watch(job, (data) => {
    elapsed.value = elapsedSeconds(data)
    if (isRunning.value) {
      startTicker()
    } else if (ticker) {
      clearInterval(ticker)
      ticker = null
    }
  })

  onUnmounted(stop)

  return { job, status, isRunning, isSuccess, isFailed, isCancelled, progress, elapsed, error, track, adopt, cancel, reset }
}
