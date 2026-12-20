export function useLibrary() {
  const saved = useState<string[]>('saved', () => [])
  const selection = useState<string[]>('selection', () => [])
  const dark = useState('dark', () => false)
  const toast = useState('toast', () => '')
  const chosen = computed(() => selection.value.flatMap((id) => byId.get(id) ?? []))
  function notify(message: string) {
    toast.value = message
    setTimeout(() => {
      if (toast.value === message) toast.value = ''
    }, 2400)
  }
  function toggle(id: string, list: string[]) {
    if (list.includes(id)) list.splice(list.indexOf(id), 1)
    else list.push(id)
  }
  function save(id: string) {
    toggle(id, saved.value)
    notify(saved.value.includes(id) ? '已加入我的收藏' : '已取消收藏')
  }
  function compare(id: string) {
    if (selection.value.length >= 4 && !selection.value.includes(id))
      return notify('最多对比 4 个模型，请先移除一个')
    toggle(id, selection.value)
  }
  return { saved, selection, dark, chosen, toast, notify, save, compare }
}
