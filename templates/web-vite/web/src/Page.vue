<!-- SPDX-License-Identifier: MIT -->
<!-- Settings page for __ID__. Vue and Naive UI come from the OneKVM web UI. -->
<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { NAlert, NButton, NInputNumber } from 'naive-ui'

const props = defineProps({ host: { type: Object, required: true } })

const labels = window.OneKVMPluginUI.v1.i18n.createMessages({
  default: { description: '__PAGE_DESCRIPTION__', count: 'Count', step: 'Step', add: 'Add', reset: 'Reset', refresh: 'Refresh' },
  zh: { description: '__PAGE_DESCRIPTION_ZH__', count: '计数', step: '步长', add: '增加', reset: '清零', refresh: '刷新' },
  'zh-TW': { description: '__PAGE_DESCRIPTION_ZH_TW__', count: '計數', step: '步長', add: '增加', reset: '歸零', refresh: '重新整理' },
})

const stored = (settings) => Number(settings?.step) || 1
const step = ref(stored(props.host.extension.value.settings))
const saved = ref(step.value)
const count = ref(null)
const busy = ref(false)
const error = ref('')

// Join the host's Save / Reset buttons for the settings shown here.
const unregister = props.host.registerSettings({
  dirty: computed(() => step.value !== saved.value),
  valid: computed(() => Number.isInteger(step.value) && step.value >= 1 && step.value <= 10),
  collect: () => ({ step: step.value }),
  reset: (settings) => {
    step.value = stored(settings)
    saved.value = step.value
  },
})
onBeforeUnmount(unregister)

// Methods declared in manifest.json run on the device and return JSON.
async function call(method) {
  busy.value = true
  error.value = ''
  try {
    const response = await props.host.invoke(method, {})
    count.value = response.count
  } catch (reason) {
    error.value = reason instanceof Error ? reason.message : String(reason)
  } finally {
    busy.value = false
  }
}
onMounted(() => call('status'))
</script>

<template>
  <section class="ext-__ID__-page">
    <p>{{ labels.description }}</p>
    <NAlert v-if="error" type="error" :show-icon="false">{{ error }}</NAlert>
    <div class="ext-__ID__-count">
      <span>{{ labels.count }}</span>
      <strong>{{ count ?? '–' }}</strong>
    </div>
    <div class="ext-__ID__-actions">
      <NButton type="primary" :loading="busy" @click="call('increment')">{{ labels.add }}</NButton>
      <NButton :disabled="busy" @click="call('reset')">{{ labels.reset }}</NButton>
      <NButton quaternary :disabled="busy" @click="call('status')">{{ labels.refresh }}</NButton>
    </div>
    <label class="ext-__ID__-row">
      <span>{{ labels.step }}</span>
      <NInputNumber :value="step" :min="1" :max="10" :precision="0" @update:value="(value) => (step = value ?? 1)" />
    </label>
  </section>
</template>
