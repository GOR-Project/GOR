<!-- frontend/src/components/EasterEggModal.vue -->

<script setup>
import { useEasterEggStore } from '../stores/easterEgg'
const store = useEasterEggStore()
</script>

<template>
  <div
    v-if="store.isOpen"
    class="fixed inset-0 bg-black/40 backdrop-blur-sm flex items-center justify-center z-50"
  >
    <div class="bg-white rounded-2xl shadow-xl p-8 w-140 text-center relative">

      <!-- 닫기 버튼 -->
      <button
        @click="store.close()"
        class="absolute top-3 right-3 text-gray-400 hover:text-gray-600"
      >
        ✖
      </button>

      <h2 class="text-xl font-bold mb-4">오늘의 한강 TMI 🌊</h2>
      <p class="text-gray-800 text-base leading-relaxed">
        {{ store.tmi }}
      </p>

    </div>
  </div>
</template>

<style scoped>
</style>
