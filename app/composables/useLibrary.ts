export function useLibrary() {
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
  function compare(id: string) {
    if (selection.value.length >= 4 && !selection.value.includes(id))
      return notify('最多对比 4 个模型，请先移除一个')
    toggle(id, selection.value)
  }
  return { selection, dark, chosen, toast, notify, compare }
}
