<!-- SPDX-License-Identifier: MIT -->
<!-- One figure with its label, a detail line and an optional usage bar. -->
<script setup>
import { NProgress } from 'naive-ui'

defineProps({
  label: { type: String, required: true },
  value: { type: String, required: true },
  detail: { type: String, default: '' },
  percentage: { type: Number, default: null },
})
</script>

<template>
  <div class="ext-example-system-info-tile">
    <span>{{ label }}</span>
    <strong>{{ value }}</strong>
    <NProgress v-if="percentage !== null" type="line" :percentage="percentage" :show-indicator="false" />
    <small v-if="detail">{{ detail }}</small>
  </div>
</template>
