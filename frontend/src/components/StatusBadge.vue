<script setup>
import { color, label } from '../constants.js'

const props = defineProps({
  map: { type: Object, required: true },
  value: { type: String, required: true }
})
</script>

<template>
  <span class="badge" :style="{ background: color(map, value) }">{{ label(map, value) }}</span>
</template>
