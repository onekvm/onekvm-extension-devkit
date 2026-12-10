// SPDX-License-Identifier: MIT
// Registers the page. Vite bundles the .vue files and page.css into one script.
import Page from './Page.vue'
import styles from './page.css?inline'

window.OneKVMPluginUI.v1.register('example-system-info', { apiVersion: 1, component: Page, styles: [styles] })
