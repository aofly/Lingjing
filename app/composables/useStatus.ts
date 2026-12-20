export function useStatus() {
  const health = useState('health', () => ({ ...manifest }))
  const production = useRuntimeConfig().public.production
  const clock = useState('clock', () => Date.now())
  const loaded = useState('health-loaded', () => false)
  onMounted(async () => {
    clock.value = Date.now()
    if (loaded.value || (!production && location.hostname !== 'ai.xingaofei.com')) return
    loaded.value = true
    try {
      const live = await $fetch<Record<Source, Status>>(
        'https://raw.githubusercontent.com/aofly/Lingjing/main/data/checks.json',
        { timeout: 4000, retry: 0, responseType: 'json' },
      )
      for (const k of sources) {
        const h = live[k]
        if (h?.revision === manifest[k].revision && h.checked > manifest[k].checked)
          health.value[k] = { ...manifest[k], ...h }
      }
    } catch {
      /* static deployment stays usable offline */
    }
  })
  const stale = (s: Status) => clock.value - Date.parse(s.checked) > 48 * 3600000
  const state = (s: Status) =>
    s.status === 'blocked'
      ? '等待授权'
      : s.status === 'failed'
        ? '同步失败'
        : stale(s)
          ? '检查逾期'
          : s.status === 'same'
            ? '已检查 · 无变化'
            : '已同步'
  const latest = computed(() =>
    sources
      .map((k) => health.value[k].synced || '')
      .sort()
      .at(-1),
  )
  return { health, latest, state, stale }
}
