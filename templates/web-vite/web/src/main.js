// SPDX-License-Identifier: MIT
// Registers the settings page of __ID__ with the OneKVM web UI.
import Page from './Page.vue'
import styles from './page.css?inline'

window.OneKVMPluginUI.v1.register('__ID__', { apiVersion: 1, component: Page, styles: [styles] })
