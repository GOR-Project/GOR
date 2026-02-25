<!-- frontend/src/components/AppHeader.vue -->

<script setup>
import { useEasterEggStore } from '../stores/easterEgg'
const easterStore = useEasterEggStore()
</script>

<template>
  <header class="w-full bg-white border-b border-gray-200">
    <div class="container flex justify-between items-end h-16 pb-2.5">

      <!-- 로고 -->
      <router-link 
        to="/" 
        class="text-2xl font-bold text-gray-900 hover:text-blue-600 transition"
      >
        GOR
      </router-link>

      <!-- TMI 이스터에그 트리거 -->
      <div
        class="text-sm font-semibold text-gray-700 select-none"
        @click="easterStore.open()"
      >
        흐르는 강물을 거꾸로 거슬러 오르는 러너들의
      </div>

      <!-- 메뉴 -->
      <nav>
        <router-link 
          to="/dashboard"
          class="text-xl font-bold text-gray-900 hover:text-blue-600 transition"
        >
          DashBoard
        </router-link>
      </nav>

    </div>
  </header>
</template>

<style scoped>
</style>
