(() => {
  const { vue, naive, i18n, toolbox } = window.OneKVMPluginUI.v1
  const { defineComponent, h, ref, computed, onBeforeUnmount } = vue
  const translate = i18n.createTranslator({
    default: { message: 'Message', hint: 'Change the message, then save or close this drawer.' },
    zh: { message: '消息', hint: '修改消息后保存，或关闭此侧栏。' },
    'zh-TW': { message: '訊息', hint: '修改訊息後儲存，或關閉此側欄。' },
  })
  toolbox.register('example-toolbox', 'settings', {
    apiVersion: 1,
    component: defineComponent({
      props: { host: { type: Object, required: true } },
      setup({ host }) {
        const saved = ref(host.extension.value.settings.message || '')
        const message = ref(saved.value)
        const unregister = host.registerSettings({
          dirty: computed(() => message.value !== saved.value),
          valid: computed(() => message.value.length <= 120),
          collect: () => ({ message: message.value }),
          reset: settings => { saved.value = message.value = settings.message || '' },
        })
        onBeforeUnmount(unregister)
        return () => h('div', [
          h('p', translate('hint')),
          h(naive.NFormItem, { label: translate('message') }, {
            default: () => h(naive.NInput, { value: message.value, maxlength: 120, 'onUpdate:value': value => { message.value = value } }),
          }),
        ])
      },
    }),
  })
})()
