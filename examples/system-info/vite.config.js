// SPDX-License-Identifier: MIT
// Builds web/src into web/dist/page.js: one script that uses the Vue and
// Naive UI of the OneKVM web UI instead of bundling its own copies.
import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vite'

// The Vue functions the OneKVM web UI gives extension pages
// (window.OneKVMPluginUI.v1.vue). Naive UI is available in full.
const hostVue = new Set([
  'computed', 'createBlock', 'createCommentVNode', 'createElementBlock', 'createElementVNode',
  'createTextVNode', 'createVNode', 'defineComponent', 'Fragment', 'h', 'inject', 'isRef', 'markRaw',
  'mergeProps', 'nextTick', 'normalizeClass', 'normalizeStyle', 'onBeforeUnmount', 'onMounted',
  'openBlock', 'provide', 'reactive', 'ref', 'renderList', 'resolveComponent', 'shallowRef', 'Teleport',
  'toDisplayString', 'unref', 'watch', 'withCtx', 'withDirectives', 'withKeys', 'withModifiers',
  'vModelCheckbox', 'vModelSelect', 'vModelText', 'Transition',
])

// Stop the build on what would only fail in the browser.
function onekvmPage() {
  return {
    name: 'onekvm-page',
    enforce: 'post', // after Vite has collected the styles
    generateBundle(_, bundle) {
      for (const [name, file] of Object.entries(bundle)) {
        if (file.type === 'asset' && name.endsWith('.css')) {
          this.error('only web/src/page.css is loaded: move <style> blocks and other CSS imports there')
        }
        const missing = file.type === 'chunk' ? (file.importedBindings.vue ?? []).filter((binding) => !hostVue.has(binding)) : []
        if (missing.length) {
          this.error(`the OneKVM web UI does not provide ${missing.join(', ')} from vue; use another way to write it`)
        }
      }
    },
  }
}

export default defineConfig({
  plugins: [vue(), onekvmPage()],
  build: {
    lib: { entry: 'web/src/main.js', name: 'OneKVMExtensionPage', formats: ['iife'], fileName: () => 'page.js' },
    outDir: 'web/dist',
    rollupOptions: {
      external: ['vue', 'naive-ui'],
      output: { globals: { vue: 'OneKVMPluginUI.v1.vue', 'naive-ui': 'OneKVMPluginUI.v1.naive' } },
    },
  },
})
