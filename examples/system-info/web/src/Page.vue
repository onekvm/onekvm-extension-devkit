<!-- SPDX-License-Identifier: MIT -->
<!-- System Info page. Vue and Naive UI come from the OneKVM web UI. -->
<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { NAlert, NButton, NInputNumber } from 'naive-ui'
import StatTile from './StatTile.vue'

const props = defineProps({ host: { type: Object, required: true } })

// t(key, values) fills {name} placeholders in the current language.
const t = window.OneKVMPluginUI.v1.i18n.createTranslator({
  default: {
    uptime: 'Uptime', uptimeValue: '{days} d {hours} h {minutes} min', load: 'Load (1, 5, 15 min)',
    cpus: '{count} CPUs', memory: 'Memory', memoryUsed: '{percent}% used', kernel: 'Linux {kernel} on {machine}',
    refreshEvery: 'Refresh every (seconds)', refresh: 'Refresh',
  },
  zh: {
    uptime: '运行时间', uptimeValue: '{days} 天 {hours} 小时 {minutes} 分', load: '负载（1、5、15 分钟）',
    cpus: '{count} 个 CPU', memory: '内存', memoryUsed: '已用 {percent}%', kernel: 'Linux {kernel}，{machine}',
    refreshEvery: '刷新间隔（秒）', refresh: '刷新',
  },
  'zh-TW': {
    uptime: '執行時間', uptimeValue: '{days} 天 {hours} 小時 {minutes} 分', load: '負載（1、5、15 分鐘）',
    cpus: '{count} 個 CPU', memory: '記憶體', memoryUsed: '已用 {percent}%', kernel: 'Linux {kernel}，{machine}',
    refreshEvery: '重新整理間隔（秒）', refresh: '重新整理',
  },
})

const info = ref(null)
const busy = ref(false)
const error = ref('')

// Methods declared in manifest.json run on the device and return JSON.
async function refresh() {
  if (busy.value || document.hidden) return
  busy.value = true
  try {
    info.value = await props.host.invoke('overview', {})
    error.value = ''
  } catch (reason) {
    error.value = reason instanceof Error ? reason.message : String(reason)
  } finally {
    busy.value = false
  }
}

const uptime = computed(() => {
  const seconds = info.value?.uptime_seconds ?? 0
  return t('uptimeValue', {
    days: Math.floor(seconds / 86400),
    hours: Math.floor((seconds % 86400) / 3600),
    minutes: Math.floor((seconds % 3600) / 60),
  })
})
const load = computed(() => (info.value?.load ?? []).map((value) => value.toFixed(2)).join('  '))
const memory = computed(() => {
  const { total_kb: total = 0, available_kb: available = 0 } = info.value?.memory ?? {}
  const used = total - available
  return {
    value: `${Math.round(used / 1024)} / ${Math.round(total / 1024)} MB`,
    percent: total ? Math.round((used / total) * 100) : 0,
  }
})

// The refresh interval is a setting: join the host's Save / Reset buttons.
const stored = (settings) => Number(settings?.refresh_seconds) || 10
const interval = ref(stored(props.host.extension.value.settings))
const saved = ref(interval.value)
const unregister = props.host.registerSettings({
  dirty: computed(() => interval.value !== saved.value),
  valid: computed(() => Number.isInteger(interval.value) && interval.value >= 5 && interval.value <= 60),
  collect: () => ({ refresh_seconds: interval.value }),
  reset: (settings) => {
    interval.value = stored(settings)
    saved.value = interval.value
  },
})

// Poll while the page is open. Each method call starts a process on the
// device and can take seconds, so wait the saved interval after a call ends.
let timer = 0
let closed = false
function schedule() {
  clearTimeout(timer)
  if (!closed) timer = setTimeout(update, saved.value * 1000)
}
async function update() {
  await refresh()
  schedule()
}
watch(saved, schedule)
onMounted(update)
onBeforeUnmount(() => {
  closed = true
  clearTimeout(timer)
  unregister()
})
</script>

<template>
  <section class="ext-example-system-info-page">
    <NAlert v-if="error" type="error" :show-icon="false">{{ error }}</NAlert>
    <template v-if="info">
      <div class="ext-example-system-info-tiles">
        <StatTile :label="t('uptime')" :value="uptime" />
        <StatTile :label="t('load')" :value="load" :detail="t('cpus', { count: info.cpus })" />
        <StatTile :label="t('memory')" :value="memory.value" :detail="t('memoryUsed', { percent: memory.percent })"
          :percentage="memory.percent" />
      </div>
      <p class="ext-example-system-info-kernel">{{ t('kernel', { kernel: info.kernel, machine: info.machine }) }}</p>
    </template>
    <div class="ext-example-system-info-row">
      <label>
        <span>{{ t('refreshEvery') }}</span>
        <NInputNumber :value="interval" :min="5" :max="60" :precision="0" @update:value="(value) => (interval = value ?? 10)" />
      </label>
      <NButton :loading="busy" @click="update">{{ t('refresh') }}</NButton>
    </div>
  </section>
</template>
