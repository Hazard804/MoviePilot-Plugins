export const previewActionIcons = {
  library_added: '📂', library_updated: '🔄', library_deleted: '🗑️',
  playback_started: '▶️', playback_progress: '📈', playback_paused: '⏸️',
  playback_resumed: '▶️', playback_stopped: '⏹️',
  mark_played: '✅', mark_unplayed: '↩️', rated: '❤️',
  auth_success: '🔐', auth_failed: '⚠️',
  user_locked: '🔒', user_created: '👤', user_deleted: '🚫',
  user_password_changed: '🔑', user_policy_updated: '📋',
  system_update_available: '📦', system_updated: '🆙', server_restart_required: '🔃',
  server_startup: '🚀', server_shutdown: '🛑',
  task_completed: '🏁', task_failed: '❌',
  plugin_installed: '🧩', plugin_updated: '⬆️', plugin_uninstalled: '🧹', plugin_failed: '❗',
  recording_scheduled: '📅', recording_started: '🔴', recording_completed: '🎞️',
  recording_cancelled: '✖️', recording_failed: '❗',
  external_notification: '📨', camera_uploaded: '📷', test: '🧪',
}

export const previewFieldMeta = {
  season_episode: { label: '季集', icon: '📺' },
  user: { label: '用户', icon: '👤' },
  device: { label: '设备', icon: '📱' },
  progress: { label: '播放进度', icon: '⏱️' },
  server: { label: '服务器', icon: '🖥️' },
  library: { label: '媒体库分类', icon: '🗂️' },
  rating: { label: '评分', icon: '⭐' },
  actors: { label: '演员', icon: '🎬' },
  region: { label: '地区', icon: '🏳️' },
  ip: { label: 'IP', icon: '🌐' },
  time: { label: '时间', icon: '🕐' },
  overview: { label: '剧情简介', icon: '📖', block: true },
  version: { label: '版本', icon: '🏷️' },
  detail: { label: '详情', icon: '📝', block: true },
}

const mediaExample = {
  name: '光阴之外', year: 2025, episode: 'S01E22 - 老爷子，我要筑基了',
  library: '动漫剧集', rating: '9.4/10', region: '中国大陆',
  actors: '陈张太康、凌振赫、常文涛、万舒心、刘思岑',
  overview: '许青为隐藏异质秘密，独自前往南凰州雨林开辟洞府筑基，布下多重法阵严防外人窥探。',
}

export function createPreviewSample() {
  const media = mediaExample
  return {
    mediaName: `${media.name} (${media.year})`,
    fileCount: 1,
    fields: {
      season_episode: media.episode,
      user: '预览',
      device: 'Apple_TV · VidHub',
      progress: '23.6%',
      server: 'cz',
      library: media.library,
      rating: media.rating,
      actors: media.actors,
      region: media.region,
      ip: '66.66.66.66 本地局域网',
      time: '2026-09-23 15:06:26',
      overview: media.overview,
      version: '4.8.2',
      detail: '这是一段用于检查系统、插件、任务、录制或外部通知排版的示例详情。',
    },
  }
}

function formatPreviewProgress(value) {
  const text = String(value || '').trim()
  if (!text.endsWith('%')) return text
  const percentage = Number(text.slice(0, -1).trim())
  if (!Number.isFinite(percentage)) return text
  const filled = Math.round(Math.max(0, Math.min(100, percentage)) / 10)
  return `${'▰'.repeat(filled)}${'▱'.repeat(10 - filled)} ${text}`
}

export function buildPreviewRows(fieldRows, sample, selectedServer = '') {
  if (!sample) return []
  return fieldRows.filter(row => row.enabled).map(row => {
    const meta = previewFieldMeta[row.key]
    const rawValue = row.key === 'server' && selectedServer ? selectedServer : sample.fields[row.key]
    const block = Boolean(meta?.block)
    let value = String(rawValue || '').trim()
    if (row.key === 'progress') value = formatPreviewProgress(value)
    return {
      key: row.key,
      icon: meta?.icon || '',
      label: String(row.label || meta?.label || row.key).trim(),
      value,
      block,
      fullWidth: !block && (['season_episode', 'actors', 'ip', 'time'].includes(row.key) || value.length > 18),
    }
  }).filter(row => row.value)
}
