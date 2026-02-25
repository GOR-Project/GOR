<!-- frontend/src/views/SignUpView.vue -->

<template>
  <div class="min-h-screen flex items-center justify-center bg-gray-50">
    <div class="bg-white shadow-lg rounded-2xl p-10 w-full max-w-md border border-gray-200">

      <h1 class="text-3xl font-bold text-gray-900 mb-3 text-center">
        회원가입
      </h1>

      <form class="space-y-6" @submit.prevent="handleSignup">

        <div>
          <label class="block text-gray-700 font-medium mb-1">이름</label>
          <input
            v-model="name"
            type="text"
            placeholder="홍길동"
            class="w-full rounded-lg px-4 py-2 border transition"
            :class="[
              nameError ? 'border-red-500 shake' : 'border-gray-300'
            ]"
            @input="nameError=''"
          />

          <p v-if="nameError" class="text-xs text-red-500 mt-1">
            {{ nameError }}
          </p>
        </div>

        <div>
          <label class="block mb-1">이메일</label>

          <div class="flex gap-2">
            <input
              v-model="email"
              type="email"
              placeholder="example@email.com"
              class="flex-1 rounded px-3 py-2 border transition"
              :class="emailBorderClass"
              @input="resetEmailCheck"
            />

            <button
              type="button"
              @click="checkEmail"
              class="px-3 py-2 rounded text-sm bg-gray-200 hover:bg-gray-300"
            >
              중복 확인
            </button>
          </div>

          <p
            v-if="emailMessage"
            class="text-xs mt-1 flex items-center gap-1"
            :class="emailAvailable ? 'text-green-600' : 'text-red-500'"
          >
            <span v-if="emailAvailable">✔</span>
            <span v-else>✖</span>
            {{ emailMessage }}
          </p>
        </div>

        <div>
          <label class="block text-gray-700 font-medium mb-1">비밀번호</label>
          <input
            v-model="password"
            type="password"
            placeholder="•••••••"
            class="w-full rounded-lg px-4 py-2 border transition"
            :class="passwordError ? 'border-red-500 shake' : 'border-gray-300'"
            @input="passwordError=''"
          />
        </div>

        <p v-if="passwordError" class="text-xs text-red-500 mt-1">
          {{ passwordError }}
        </p>

        <div>
          <label class="block text-gray-700 font-medium mb-1">비밀번호 확인</label>
          <input
            v-model="passwordConfirm"
            type="password"
            placeholder="•••••••"
            class="w-full rounded-lg px-4 py-2 border transition"
            :class="passwordConfirmError ? 'border-red-500 shake' : 'border-gray-300'"
            @input="passwordConfirmError=''"
          />
        </div>

        <p v-if="passwordConfirmError" class="text-xs text-red-500 mt-1">
          {{ passwordConfirmError }}
        </p>

        <button
          class="w-full bg-blue-600 text-white py-2 rounded"
          :disabled="!(
            emailChecked &&
            emailAvailable &&
            name &&
            password &&
            passwordConfirm
          )"
          :class="{
            'opacity-50 cursor-not-allowed': !(
              emailChecked &&
              emailAvailable &&
              name &&
              password &&
              passwordConfirm
            )
          }"
        >
          회원가입
        </button>

      </form>

      <p class="text-center text-gray-500 text-sm mt-6">
        이미 계정이 있나요?
        <router-link to="/login" class="text-blue-600 hover:underline">
          로그인
        </router-link>
      </p>

    </div>
  </div>
</template>

<script setup>
import { ref, computed, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import api from "../utils/axios"

const emailBorderClass = computed(() => {
  if (emailMessage.value && !emailAvailable.value) return "border-red-500"
  if (emailAvailable.value) return "border-green-500"
  return "border-gray-300"
})

function resetEmailCheck() {
  emailChecked.value = false
  emailAvailable.value = false
  emailMessage.value = ""
}

const API_BASE = "http://127.0.0.1:8000"

const name = ref("")
const email = ref("")
const emailChecked = ref(false)
const emailMessage = ref("")
const emailAvailable = ref(false)
const password = ref("")
const passwordConfirm = ref("")

const nameError = ref("")
const passwordError = ref("")
const passwordConfirmError = ref("")


const router = useRouter()

function isValidEmail(email) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)
}

async function checkEmail() {
  emailChecked.value = false
  emailMessage.value = ""
  emailAvailable.value = false

  if (!email.value) {
    emailMessage.value = "이메일을 입력해주세요."
    return
  }

  if (!isValidEmail(email.value)) {
    emailMessage.value = "올바른 이메일 형식이 아닙니다."
    return
  }

  try {
    const res = await api.get("http://127.0.0.1:8000/api/auth/check-email/", {
      params: { email: email.value }
    })

    emailAvailable.value = !!res.data.available
    emailChecked.value = true
    emailMessage.value = res.data.message || (emailAvailable.value ? "사용 가능" : "이미 사용 중")
  } catch (e) {
    emailMessage.value = "중복 확인 실패"
  }
}

async function handleSignup() {
  nameError.value = ""
  passwordError.value = ""
  passwordConfirmError.value = ""
  emailMessage.value = ""

  let hasError = false

  if (!isValidEmail(email.value)) {
    emailMessage.value = "올바른 이메일 형식이 아닙니다."
    emailChecked.value = false
    emailAvailable.value = false
    hasError = true
  } else if (!emailChecked.value || !emailAvailable.value) {
    emailMessage.value = "이메일 중복 확인을 완료해주세요."
    hasError = true
  }

  if (!name.value.trim()) {
    nameError.value = ""
    await nextTick()
    nameError.value = "이름을 입력해주세요."
    hasError = true
  }

  if (password.value.length < 4) {
    passwordError.value = "비밀번호는 최소 4자리 이상이어야 합니다."
    hasError = true
  }

  if (password.value !== passwordConfirm.value) {
    passwordConfirmError.value = "비밀번호가 일치하지 않습니다."
    hasError = true
  }

  if (hasError) return

  try {
    await api.post(`${API_BASE}/api/signup/`, {
      name: name.value,
      email: email.value,
      password: password.value
    })

    alert(`${name.value}님, 회원가입이 완료되었습니다!`)
    router.push('/login')

  } catch (err) {
    console.error(err)
    alert(err.response?.data?.error || "회원가입 중 오류가 발생했습니다.")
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
