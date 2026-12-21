<script setup>
import { ref } from 'vue'
import Config from './components/Config.vue'
import { actionMetaFallback, actionOrder } from './notificationModel.js'

const mediaFields = ['season_episode', 'user', 'device', 'progress', 'rating', 'region', 'actors', 'overview', 'library', 'server', 'ip', 'time']
const libraryFields = ['season_episode', 'library', 'rating', 'region', 'actors', 'overview', 'server', 'time']
const userFields = ['user', 'device', 'ip', 'detail', 'server', 'time']
const accountFields = ['user', 'detail', 'server', 'time']
const systemFields = ['version', 'detail', 'server', 'time']
const serverFields = ['detail', 'server', 'time']
const pluginFields = ['version', 'detail', 'server', 'time']
const recordingFields = ['season_episode', 'overview', 'server', 'time']
const externalFields = ['user', 'detail', 'server', 'time']
const cameraFields = ['user', 'device', 'ip', 'detail', 'server', 'time']
const labels = {
  season_episode: '季集', user: '用户', device: '设备', progress: '播放进度', ip: 'IP',
  server: '服务器', library: '媒体库分类', rating: '评分', actors: '演员', region: '地区',
  time: '时间', overview: '剧情简介', version: '版本', detail: '详情',
}
const fields = Object.fromEntries(actionOrder.map(action => {
  if (action.startsWith('library_')) return [action, [...libraryFields]]
  if (['auth_failed', 'user_locked', 'camera_uploaded'].includes(action)) return [action, action === 'camera_uploaded' ? [...cameraFields] : [...userFields]]
  if (['auth_success'].includes(action)) return [action, ['user', 'device', 'ip', 'server', 'time']]
  if (['user_created', 'user_deleted', 'user_password_changed', 'user_policy_updated'].includes(action)) return [action, [...accountFields]]
  if (['system_update_available', 'system_updated', 'plugin_installed', 'plugin_updated', 'plugin_uninstalled', 'plugin_failed'].includes(action)) return [action, [...pluginFields]]
  if (['server_restart_required', 'server_startup', 'server_shutdown', 'task_completed', 'task_failed'].includes(action)) return [action, [...serverFields]]
  if (action.startsWith('recording_')) return [action, [...recordingFields]]
  if (action === 'external_notification') return [action, [...externalFields]]
  if (action === 'test') return [action, ['server', 'time']]
  return [action, [...mediaFields]]
}))
const defaultEnabled = {
  library_added: libraryFields,
  library_updated: ['season_episode', 'library', 'overview', 'server', 'time'],
  library_deleted: ['season_episode', 'library', 'rating', 'overview', 'server', 'time'],
  playback_started: mediaFields.filter(key => key !== 'library'),
  playback_progress: mediaFields.filter(key => key !== 'library'),
  playback_stopped: mediaFields.filter(key => key !== 'library'),
  playback_paused: mediaFields.filter(key => key !== 'library'),
  playback_resumed: mediaFields.filter(key => key !== 'library'),
  mark_played: ['season_episode', 'user', 'rating', 'region', 'actors', 'overview', 'server', 'time'],
  mark_unplayed: ['season_episode', 'user', 'rating', 'region', 'actors', 'overview', 'server', 'time'],
  rated: ['season_episode', 'user', 'rating', 'region', 'actors', 'overview', 'server', 'time'],
  auth_success: ['user', 'device', 'ip', 'server', 'time'],
  auth_failed: ['user', 'device', 'ip', 'server', 'time'],
  user_locked: ['user', 'device', 'ip', 'server', 'time'],
  user_created: ['user', 'detail', 'server', 'time'],
  user_deleted: ['user', 'detail', 'server', 'time'],
  user_password_changed: ['user', 'detail', 'server', 'time'],
  user_policy_updated: ['user', 'detail', 'server', 'time'],
  system_update_available: ['version', 'server', 'time'],
  system_updated: ['version', 'server', 'time'],
  server_restart_required: ['detail', 'server', 'time'],
  server_startup: ['server', 'time'],
  server_shutdown: ['server', 'time'],
  task_completed: ['detail', 'server', 'time'],
  task_failed: ['detail', 'server', 'time'],
  plugin_installed: ['version', 'server', 'time'],
  plugin_updated: ['version', 'server', 'time'],
  plugin_uninstalled: ['version', 'server', 'time'],
  plugin_failed: ['version', 'server', 'time'],
  recording_scheduled: recordingFields,
  recording_started: recordingFields,
  recording_completed: recordingFields,
  recording_cancelled: recordingFields,
  recording_failed: recordingFields,
  external_notification: ['detail', 'server', 'time'],
  camera_uploaded: ['user', 'device', 'server', 'time'],
  test: ['server', 'time'],
}
const defaultTypes = ['library_added', 'library_deleted', 'playback_started', 'playback_stopped', 'playback_paused', 'playback_resumed', 'mark_played', 'mark_unplayed', 'rated', 'auth_success', 'auth_failed', 'test']
const config = ref({
  enabled: true,
  types: defaultTypes,
  mediaservers: ['家庭影音'],
  field_configs: Object.fromEntries(actionOrder.map(action => [action, fields[action].map(key => ({ key, label: labels[key], enabled: defaultEnabled[action].includes(key) }))])),
  aggregate_enabled: true, aggregate_time: 15, dedupe_library: 30, dedupe_playback: 30,
  flush_on_stop: false, preview_type: 'library_added', send_test: false,
  _action_meta: Object.fromEntries(Object.entries(actionMetaFallback).map(([key, value]) => [key, { label: value.label, description: value.description }])),
  _field_catalog: Object.fromEntries(Object.entries(labels).map(([key, label]) => [key, { label }])),
  _server_options: [
    { title: '家庭影音', value: '家庭影音' },
    { title: '客厅 Plex', value: '客厅 Plex' },
  ],
})
config.value._default_field_configs = JSON.parse(JSON.stringify(config.value.field_configs))
</script>

<template>
  <VApp><VMain><VContainer class="py-8" style="max-width: 1480px"><Config :initial-config="config" @save="config = $event" /></VContainer></VMain></VApp>
</template>
