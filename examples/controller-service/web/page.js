(() => {
  const runtime = window.OneKVMPluginUI.v1
  const { computed, defineComponent, h, onBeforeUnmount, ref } = runtime.vue
  const { NAlert, NButton, NInput, NInputNumber, NSwitch } = runtime.naive
  const labels = runtime.i18n.createMessages({
    default: { title: 'Controller service example', description: 'Edit settings or call the controller ping method.', enabled: 'Example worker', message: 'Message', interval: 'Interval (seconds)', ping: 'Ping controller', pinging: 'Pinging…', response: 'Controller response' },
    zh: { title: 'Controller 服务示例', description: '修改设置或调用 Controller 的 ping 方法。', enabled: '示例 Worker', message: '消息', interval: '间隔（秒）', ping: '调用 Controller', pinging: '正在调用…', response: 'Controller 响应' },
    'zh-TW': { title: 'Controller 服務範例', description: '修改設定或呼叫 Controller 的 ping 方法。', enabled: '範例 Worker', message: '訊息', interval: '間隔（秒）', ping: '呼叫 Controller', pinging: '正在呼叫…', response: 'Controller 回應' },
  })

  const Page = defineComponent({
    name: 'ExampleControllerServicePage',
    props: { host: { type: Object, required: true } },
    setup(props) {
      const initial = props.host.extension.value.settings
      const serviceEnabled = ref(initial.service_enabled !== false)
      const message = ref(String(initial.message || 'Hello from OneKVM'))
      const interval = ref(Number(initial.interval_seconds || 60))
      const saved = ref(JSON.stringify([serviceEnabled.value, message.value, interval.value]))
      const busy = ref(false)
      const result = ref('')
      const error = ref('')
      const snapshot = () => JSON.stringify([serviceEnabled.value, message.value, interval.value])
      const dirty = computed(() => snapshot() !== saved.value)
      const valid = computed(() => message.value.length > 0 && message.value.length <= 120 && Number.isInteger(interval.value) && interval.value >= 5 && interval.value <= 3600)
      const unregister = props.host.registerSettings({
        dirty,
        valid,
        collect: () => ({ service_enabled: serviceEnabled.value, message: message.value, interval_seconds: interval.value }),
        reset: (settings) => {
          serviceEnabled.value = settings.service_enabled !== false
          message.value = String(settings.message || 'Hello from OneKVM')
          interval.value = Number(settings.interval_seconds || 60)
          saved.value = snapshot()
          error.value = ''
        },
      })
      onBeforeUnmount(unregister)

      async function ping() {
        busy.value = true
        error.value = ''
        result.value = ''
        try {
          const response = await props.host.invoke('ping', {})
          result.value = JSON.stringify(response)
        } catch (reason) {
          error.value = reason instanceof Error ? reason.message : String(reason)
        } finally {
          busy.value = false
        }
      }

      return () => h('section', { class: 'example-controller-page' }, [
        h('h2', labels.title),
        h('p', labels.description),
        error.value ? h(NAlert, { type: 'error', showIcon: false }, { default: () => error.value }) : null,
        h('label', { class: 'example-row example-switch' }, [h('span', labels.enabled), h(NSwitch, { value: serviceEnabled.value, 'onUpdate:value': (value) => { serviceEnabled.value = value } })]),
        h('label', { class: 'example-row' }, [h('span', labels.message), h(NInput, { value: message.value, maxlength: 120, 'onUpdate:value': (value) => { message.value = value } })]),
        h('label', { class: 'example-row' }, [h('span', labels.interval), h(NInputNumber, { value: interval.value, min: 5, max: 3600, precision: 0, 'onUpdate:value': (value) => { interval.value = value ?? 60 } })]),
        h('div', { class: 'example-actions' }, [
          h(NButton, { type: 'primary', secondary: true, loading: busy.value, onClick: ping }, { default: () => busy.value ? labels.pinging : labels.ping }),
          result.value ? h('code', [h('strong', `${labels.response}: `), result.value]) : null,
        ]),
      ])
    },
  })

  runtime.register('example-controller-service', {
    apiVersion: 1,
    component: Page,
    styles: [`
      .example-controller-page { display: grid; gap: 14px; }
      .example-controller-page h2, .example-controller-page p { margin: 0; }
      .example-row { display: grid; gap: 7px; }
      .example-row > span { font-size: 13px; font-weight: 600; }
      .example-switch { grid-template-columns: 1fr auto; align-items: center; }
      .example-actions { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
      .example-actions code { overflow-wrap: anywhere; }
    `],
  })
})()
