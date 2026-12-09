(() => {
  const { vue, naive, i18n, toolbox } = window.OneKVMPluginUI.v1
  const { defineComponent, h, ref } = vue
  const translate = i18n.createTranslator({ default: { count: 'Count', add: 'Add one' }, zh: { count: '计数', add: '加一' }, 'zh-TW': { count: '計數', add: '加一' } })
  toolbox.register('example-toolbox', 'scripts', {
    apiVersion: 1,
    component: defineComponent({
      setup() {
        const count = ref(0)
        return () => h('div', [
          h('p', `${translate('count')}: ${count.value}`),
          h(naive.NButton, { onClick: () => count.value++ }, { default: () => translate('add') }),
        ])
      },
    }),
  })
})()
