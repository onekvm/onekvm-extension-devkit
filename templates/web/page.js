// SPDX-License-Identifier: MIT
// Settings page for __ID__. It reuses the host's Vue, Naive UI and i18n
// runtime from window.OneKVMPluginUI.v1; do not bundle another copy.
(() => {
  const runtime = window.OneKVMPluginUI.v1
  const { computed, defineComponent, h, onBeforeUnmount, onMounted, ref } = runtime.vue
  const { NAlert, NButton, NInputNumber } = runtime.naive
  const labels = runtime.i18n.createMessages({
    default: { description: '__PAGE_DESCRIPTION__', count: 'Count', step: 'Step', add: 'Add', reset: 'Reset', refresh: 'Refresh' },
    zh: { description: '__PAGE_DESCRIPTION_ZH__', count: '计数', step: '步长', add: '增加', reset: '清零', refresh: '刷新' },
    'zh-TW': { description: '__PAGE_DESCRIPTION_ZH_TW__', count: '計數', step: '步長', add: '增加', reset: '歸零', refresh: '重新整理' },
  })

  const Page = defineComponent({
    name: 'ExtensionPage',
    props: { host: { type: Object, required: true } },
    setup(props) {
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

      return () => h('section', { class: 'ext-__ID__-page' }, [
        h('p', labels.description),
        error.value ? h(NAlert, { type: 'error', showIcon: false }, { default: () => error.value }) : null,
        h('div', { class: 'ext-__ID__-count' }, [h('span', labels.count), h('strong', count.value ?? '–')]),
        h('div', { class: 'ext-__ID__-actions' }, [
          h(NButton, { type: 'primary', loading: busy.value, onClick: () => call('increment') }, { default: () => labels.add }),
          h(NButton, { disabled: busy.value, onClick: () => call('reset') }, { default: () => labels.reset }),
          h(NButton, { quaternary: true, disabled: busy.value, onClick: () => call('status') }, { default: () => labels.refresh }),
        ]),
        h('label', { class: 'ext-__ID__-row' }, [
          h('span', labels.step),
          h(NInputNumber, { value: step.value, min: 1, max: 10, precision: 0, 'onUpdate:value': (value) => { step.value = value ?? 1 } }),
        ]),
      ])
    },
  })

  runtime.register('__ID__', {
    apiVersion: 1,
    component: Page,
    styles: [`
      .ext-__ID__-page { display: grid; gap: 14px; max-width: 420px; }
      .ext-__ID__-page p { margin: 0; }
      .ext-__ID__-count { display: flex; align-items: baseline; gap: 12px; }
      .ext-__ID__-count strong { font-size: 32px; font-variant-numeric: tabular-nums; }
      .ext-__ID__-actions { display: flex; gap: 8px; flex-wrap: wrap; }
      .ext-__ID__-row { display: grid; gap: 7px; }
      .ext-__ID__-row > span { font-size: 13px; font-weight: 600; }
    `],
  })
})()
