export const actionGroups = [
  { label: '媒体库', actions: ['library_added', 'library_updated', 'library_deleted'] },
  {
    label: '播放与标记',
    actions: [
      'playback_started', 'playback_paused', 'playback_resumed', 'playback_stopped',
      'playback_progress', 'mark_played', 'mark_unplayed', 'rated',
    ],
  },
  {
    label: '账号与安全',
    actions: [
      'auth_success', 'auth_failed', 'user_locked', 'user_created', 'user_deleted',
      'user_password_changed', 'user_policy_updated',
    ],
  },
  {
    label: '系统与插件',
    actions: [
      'system_update_available', 'system_updated', 'server_restart_required',
      'server_startup', 'server_shutdown', 'task_completed', 'task_failed',
      'plugin_installed', 'plugin_updated', 'plugin_uninstalled', 'plugin_failed',
    ],
  },
  {
    label: '录制与外部',
    actions: [
      'recording_scheduled', 'recording_started', 'recording_completed',
      'recording_cancelled', 'recording_failed', 'external_notification', 'camera_uploaded',
    ],
  },
  { label: '调试', actions: ['test'] },
]

export const actionOrder = actionGroups.flatMap(group => group.actions)

export const mediaActions = new Set([
  'library_added', 'library_updated', 'library_deleted',
  'playback_started', 'playback_progress', 'playback_paused', 'playback_resumed', 'playback_stopped',
  'mark_played', 'mark_unplayed', 'rated',
])

export const actionMetaFallback = {
  library_added: { label: '已入库', description: '媒体文件加入媒体库时通知', icon: 'mdi-folder-arrow-down' },
  library_updated: { label: '媒体更新', description: '媒体元数据或图片更新时通知', icon: 'mdi-folder-refresh-outline' },
  library_deleted: { label: '已删除', description: '媒体文件从媒体库移除时通知', icon: 'mdi-delete-outline' },
  playback_started: { label: '开始播放', description: '用户开始播放媒体时通知', icon: 'mdi-play-circle-outline' },
  playback_progress: { label: '播放进度', description: '播放进度更新时通知（可能较频繁）', icon: 'mdi-progress-clock' },
  playback_paused: { label: '暂停播放', description: '用户暂停播放媒体时通知', icon: 'mdi-pause-circle-outline' },
  playback_resumed: { label: '继续播放', description: '用户继续播放媒体时通知', icon: 'mdi-play-circle' },
  playback_stopped: { label: '停止播放', description: '用户停止播放媒体时通知', icon: 'mdi-stop-circle-outline' },
  mark_played: { label: '标记已看', description: '用户将媒体标记为已观看时通知', icon: 'mdi-check-circle-outline' },
  mark_unplayed: { label: '标记未看', description: '用户将媒体标记为未观看时通知', icon: 'mdi-history' },
  rated: { label: '收藏变化', description: '用户收藏或取消收藏媒体时通知', icon: 'mdi-heart-outline' },
  auth_success: { label: '登录成功', description: '用户成功登录媒体服务器时通知', icon: 'mdi-login-variant' },
  auth_failed: { label: '登录失败', description: '媒体服务器登录失败时通知', icon: 'mdi-shield-alert-outline' },
  user_locked: { label: '用户被锁定', description: '用户登录失败次数过多被锁定或账号停用时通知', icon: 'mdi-lock-outline' },
  user_created: { label: '用户已创建', description: '媒体服务器新增用户时通知', icon: 'mdi-account-plus-outline' },
  user_deleted: { label: '用户已删除', description: '媒体服务器用户被删除时通知', icon: 'mdi-account-minus-outline' },
  user_password_changed: { label: '密码已修改', description: '用户修改登录密码时通知', icon: 'mdi-key-variant' },
  user_policy_updated: { label: '策略已更新', description: '用户权限或访问策略更新时通知', icon: 'mdi-shield-account-outline' },
  system_update_available: { label: '发现新版本', description: '媒体服务器有可用更新时通知', icon: 'mdi-package-up' },
  system_updated: { label: '服务器已更新', description: '媒体服务器完成版本更新时通知', icon: 'mdi-update' },
  server_restart_required: { label: '需要重启', description: '媒体服务器提示需要重启时通知', icon: 'mdi-restart' },
  server_startup: { label: '服务器已启动', description: '媒体服务器启动完成时通知', icon: 'mdi-server-network' },
  server_shutdown: { label: '服务器已关闭', description: '媒体服务器关闭或重启前通知', icon: 'mdi-power' },
  task_completed: { label: '任务完成', description: '计划任务执行完成时通知', icon: 'mdi-playlist-check' },
  task_failed: { label: '任务失败', description: '计划任务执行失败时通知', icon: 'mdi-alert-circle-outline' },
  plugin_installed: { label: '插件已安装', description: '媒体服务器安装新插件时通知', icon: 'mdi-puzzle-outline' },
  plugin_updated: { label: '插件已更新', description: '媒体服务器插件版本更新时通知', icon: 'mdi-puzzle' },
  plugin_uninstalled: { label: '插件已卸载', description: '媒体服务器卸载插件时通知', icon: 'mdi-puzzle-remove-outline' },
  plugin_failed: { label: '插件安装失败', description: '媒体服务器插件安装或更新失败时通知', icon: 'mdi-alert-octagon-outline' },
  recording_scheduled: { label: '已计划录制', description: 'Live TV 录制任务已计划时通知', icon: 'mdi-calendar-clock' },
  recording_started: { label: '开始录制', description: 'Live TV 开始录制时通知', icon: 'mdi-record-circle-outline' },
  recording_completed: { label: '录制完成', description: 'Live TV 录制完成时通知', icon: 'mdi-filmstrip' },
  recording_cancelled: { label: '录制已取消', description: 'Live TV 录制任务取消时通知', icon: 'mdi-calendar-remove-outline' },
  recording_failed: { label: '录制失败', description: 'Live TV 录制失败时通知', icon: 'mdi-alert-box-outline' },
  external_notification: { label: '外部通知', description: '媒体服务器通过 API 发送的外部通知', icon: 'mdi-message-text-outline' },
  camera_uploaded: { label: '相机上传', description: '设备上传相机照片时通知', icon: 'mdi-camera-outline' },
  test: { label: '测试', description: '用于检查当前通知样式', icon: 'mdi-flask-outline' },
}

const retiredFields = new Set(['client', 'year', 'channel', 'ip_location', 'play_link'])
const libraryUnsupportedFields = new Set(['user', 'device', 'progress', 'ip'])
const libraryActions = new Set(['library_added', 'library_updated', 'library_deleted'])
const isAllowedField = (action, key) =>
  !retiredFields.has(key) && (!libraryActions.has(action) || !libraryUnsupportedFields.has(key))
const clone = value => JSON.parse(JSON.stringify(value || {}))

export function normalizeNotificationModel(value) {
  const model = clone(value)
  model.field_configs = model.field_configs || {}
  const defaults = model._default_field_configs || {}

  for (const action of actionOrder) {
    const defaultRows = (defaults[action] || []).filter(row => isAllowedField(action, row.key))
    defaults[action] = defaultRows
    const allowed = new Set(defaultRows.map(row => row.key))
    const sourceRows = Array.isArray(model.field_configs[action]) ? model.field_configs[action] : []
    const rows = []
    const seen = new Set()

    for (const source of sourceRows) {
      if (!source || !isAllowedField(action, source.key) || seen.has(source.key)) continue
      if (allowed.size && !allowed.has(source.key)) continue
      const row = clone(source)
      if (row.key === 'device' && ['设备 / 客户端', '设备/客户端'].includes(row.label)) row.label = '设备'
      if (row.key === 'library' && ['媒体库', '媒体类别'].includes(row.label)) row.label = '媒体库分类'
      rows.push(row)
      seen.add(row.key)
    }
    for (const row of defaultRows) {
      if (!seen.has(row.key)) rows.push(clone(row))
    }
    model.field_configs[action] = rows
  }

  if (model._field_catalog) {
    for (const key of retiredFields) delete model._field_catalog[key]
  }
  return model
}
