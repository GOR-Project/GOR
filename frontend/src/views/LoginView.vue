<template>
  <div class="min-h-screen flex items-center justify-center bg-gray-50">
    <div class="bg-white shadow-lg rounded-2xl p-10 w-full max-w-md border">

      <!-- 로그인 필요 안내 -->
      <p
        v-if="route.query.reason === 'required'"
        class="text-sm text-gray-500 mb-3 text-center"
      >
        로그인이 필요한 서비스입니다.
      </p>

      <!-- 세션 만료 안내 -->
      <p
        v-if="route.query.reason === 'expired'"
        class="text-sm text-red-500 mb-3 text-center"
      >
        로그인 세션이 만료되었습니다. 다시 로그인해주세요.
      </p>

      <h1 class="text-3xl font-bold text-center mb-6">로그인</h1>

      <form class="space-y-6" @submit.prevent="handleLogin">

        <!-- 이메일 -->
        <div>
          <label class="block mb-1">이메일</label>
          <input
            v-model="email"
            type="email"
            placeholder="example@email.com"
            class="w-full rounded px-3 py-2 border transition"
            :class="emailError ? 'border-red-500 shake' : 'border-gray-300'"
            @input="emailError=''"
          />
          <p v-if="emailError" class="text-xs text-red-500 mt-1">
            {{ emailError }}
          </p>
        </div>

        <!-- 비밀번호 -->
        <div>
          <label class="block mb-1">비밀번호</label>
          <input
            v-model="password"
            type="password"
            placeholder="•••••••"
            class="w-full rounded px-3 py-2 border transition"
            :class="passwordError ? 'border-red-500 shake' : 'border-gray-300'"
            @input="passwordError=''"
          />
          <p v-if="passwordError" class="text-xs text-red-500 mt-1">
            {{ passwordError }}
          </p>
        </div>

        <button
          class="w-full bg-blue-600 text-white py-2 rounded"
          :disabled="!email || !password"
          :class="{
            'opacity-50 cursor-not-allowed': !email || !password
          }"
        >
          로그인
        </button>
      </form>

      <p class="text-center mt-4 text-sm">
        계정이 없나요?
        <router-link to="/signup" class="text-blue-600 hover:underline">
          회원가입
        </router-link>
      </p>

    </div>
  </div>
</template>

<script setup>
import { ref, nextTick } from "vue"
import { useRouter, useRoute } from "vue-router"
import { useUserStore } from "../stores/user"

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()

const email = ref("")
const password = ref("")

const emailError = ref("")
const passwordError = ref("")

function isValidEmail(email) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)
}

async function handleLogin() {
  emailError.value = ""
  passwordError.value = ""

  let hasError = false

  if (!email.value) {
    emailError.value = ""
    await nextTick()
    emailError.value = "이메일을 입력해주세요."
    hasError = true
  } else if (!isValidEmail(email.value)) {
    emailError.value = "올바른 이메일 형식이 아닙니다."
    hasError = true
  }

  if (!password.value) {
    passwordError.value = ""
    await nextTick()
    passwordError.value = "비밀번호를 입력해주세요."
    hasError = true
  }

  if (hasError) return

  const success = await userStore.login(email.value, password.value)

  if (success) {
    userStore.notify(`👋 ${userStore.user?.name}님 안녕하세요!`)
    router.replace("/")
  } else {
    userStore.notify("로그인 실패! 아이디 또는 비밀번호를 확인해주세요.", "error")
  }
}
</script>

<style scoped>
@keyframes shake {
  0% { transform: translateX(0); }
  25% { transform: translateX(-4px); }
  50% { transform: translateX(4px); }
  75% { transform: translateX(-4px); }
  100% { transform: translateX(0); }
}

.shake {
  animation: shake 0.3s ease-in-out;
}
</style>
