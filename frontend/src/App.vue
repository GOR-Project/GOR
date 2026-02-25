<template>
  <!-- 전역 상단 헤더 -->
  <AppHeader />

  <!-- 
    router-view: 
    라우터가 현재 URL에 맞는 컴포넌트를 여기다 그려줌.
    "/" → HomeView
    "/park/:id" → ParkDetailView
    "/dashboard" → DashboardView
  -->
  <EasterEggModal />
  <router-view />

  <!-- 전역 토스트 -->
  <div
    v-if="userStore.toast.show"
    class="fixed top-6 right-6 px-4 py-2 rounded-xl shadow-lg text-white z-50 transition"
    :class="{
      'bg-green-600': userStore.toast.type === 'success',
      'bg-red-600': userStore.toast.type === 'error'
    }"
  >
    {{ userStore.toast.message }}
  </div>

</template>

<script setup>
// 전역 Header 컴포넌트 가져오기
import AppHeader from './components/AppHeader.vue'
import EasterEggModal from './components/EasterEggModal.vue'
import { useUserStore } from "./stores/user"

// 사용자 스토어 인스턴스 생성
const userStore = useUserStore()
</script>

<style>
/* 
  App.vue 에서는 글로벌 스타일보다 “전체 레이아웃 흐름”만 제어.

  display:flex; 같은 과거 Vite 기본 스타일은 모두 제거해야
  화면이 제대로 위에서 아래로 흐르는 웹 레이아웃이 됨.
*/

#app {
  /* 기본 root 스타일 — 불필요한 제한 요소 없애기 */
  min-height: 100vh;
  display: block;
}

/* body, html 스타일은 style.css에서 Tailwind 기반으로 제어 중 */
</style>
