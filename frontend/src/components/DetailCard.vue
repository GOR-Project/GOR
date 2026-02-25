<!-- frontend/src/components/DetailCard.vue -->

<template>
  <div class="p-5 bg-white shadow border rounded-xl">
    <p class="text-sm text-gray-500">{{ title }}</p>
    <p class="text-2xl font-bold text-gray-900">{{ value }}</p>
  </div>
</template>

<script setup>
defineProps({
  title: String,
  value: String
})
</script>
