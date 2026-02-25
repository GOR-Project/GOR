<!-- frontend/src/views/HomeView.vue -->

<script setup>
import { ref, computed, onMounted, watch } from "vue"
import { useRouter } from "vue-router"
import { useUserStore } from "../stores/user"
import HangangMap from "../components/HangangMap.vue"
import ChatbotModal from "../components/ChatbotModal.vue"

import api from "../utils/axios"

const reportTop3 = ref([])
const isLoadingReport = ref(true)
const chatMessages = ref(JSON.parse(localStorage.getItem("chatMessages") || "[]"))

async function loadRecommendTopReport() {
  try {
    const res = await api.get("http://127.0.0.1:8000/api/report/recommend-top/")
    reportTop3.value = res.data.results || []
  } catch (e) {
    console.warn("리포트 로딩 실패", e)
  } finally {
    isLoadingReport.value = false
  }
}

const router = useRouter()
const userStore = useUserStore()

/* 🔵 항상 token.value 를 보장하기 위해 computed 사용 */
const token = computed(() => userStore.token)

/* -------------------------------
  🔵 ES 검색창 관련 상태
-------------------------------- */
const esKeyword = ref("")
const esResults = ref([])
const esLoading = ref(false)
const esAutocomplete = ref([])
const showAutocomplete = ref(false)
const showError = ref(false)

/* -------------------------------
  🔵 돋보기 열기/닫기
-------------------------------- */
const isSearchOpen = ref(false)

function toggleSearch() {
  isSearchOpen.value = !isSearchOpen.value

  if (isSearchOpen.value) {
    esKeyword.value = ""
    esAutocomplete.value = []
    showAutocomplete.value = false
    showError.value = false
  }
}

/* -------------------------------
  🔵 자동완성 리스트 클릭
-------------------------------- */
function clickAutocomplete(item) {
  isSearchOpen.value = false
  showAutocomplete.value = false

  router.push("/park/" + encodeURIComponent(item.name))
}


/* -------------------------------
  🔵 엘라스틱 검색 실행
-------------------------------- */
async function searchElastic() {
  const q = esKeyword.value.trim()
  if (!q) return

  // 엔터 누르면 자동완성 fetch는 중단
  if (abortCtrl) abortCtrl.abort()
  if (autocompleteTimer) clearTimeout(autocompleteTimer)

  esLoading.value = true
  showError.value = false

  /* 🔵 검색 로그 저장 */
  if (token.value) {
    try {
      await api.post(
        "/api/searchlog/",
        { query: q },
        {
          headers: {
            Authorization: `Bearer ${token.value}`
          }
        }
      )
    } catch (e) {
      console.warn("검색 로그 저장 실패", e)
    }
  }

  try {
    // 1순위: 자동완성 결과가 있으면 그걸로 즉시 이동
    if (esAutocomplete.value.length > 0) {
      const best = esAutocomplete.value[0]
      isSearchOpen.value = false
      showAutocomplete.value = false
      await router.push("/park/" + encodeURIComponent(best.name))
      return
    }

    // 2순위: search API
    const res = await api.get(`/api/search/?q=${encodeURIComponent(q)}`)
    const results = res.data.results || []

    if (results.length > 0) {
      const best = results[0]   // 서버 정렬을 신뢰
      isSearchOpen.value = false
      showAutocomplete.value = false
      await router.push("/park/" + encodeURIComponent(best.name))
      return
    }

    showError.value = true
  } catch (err) {
    console.error("ES 검색 오류:", err)
    showError.value = true
  } finally {
    esLoading.value = false
  }
}


/* -------------------------------
  🔵 자동완성 (입력 감지)
-------------------------------- */
let autocompleteTimer = null
let lastReqId = 0
let abortCtrl = null

watch(esKeyword, (val) => {
  showError.value = false

  const q = (val || "").trim()

  // 두 글자부터 자동완성
  if (q.length < 2) {
    esAutocomplete.value = []
    showAutocomplete.value = false

    // 진행 중 요청 취소
    if (abortCtrl) abortCtrl.abort()
    return
  }

  // debounce
  if (autocompleteTimer) clearTimeout(autocompleteTimer)

  autocompleteTimer = setTimeout(async () => {
    const reqId = ++lastReqId

    // 이전 요청 취소
    if (abortCtrl) abortCtrl.abort()
    abortCtrl = new AbortController()

    try {
      const res = await api.get(
        `/api/autocomplete/?q=${encodeURIComponent(q)}`,
        { signal: abortCtrl.signal }
      )

      // 늦게 도착한 응답이면 무시
      if (reqId !== lastReqId) return

      const results = res.data.results || []
      esAutocomplete.value = results
      showAutocomplete.value = results.length > 0
    } catch (err) {
      // 취소는 정상 케이스
      if (err?.name === "CanceledError" || err?.code === "ERR_CANCELED") return
      console.error("자동완성 오류:", err)
    }
  }, 20)
})


/* -------------------------------
  🔵 AI 검색
-------------------------------- */
const userInput = ref("")
const isChatOpen = ref(false)
const chatOriginRect = ref(null)
const initialChatQuery = ref("")
const chatInputRef = ref(null)

/* -------------------------------
  🔵 TOP3 추천
-------------------------------- */
const apiParks = ref([])
const recommendations = ref([])
const isLoadingTop3 = ref(true)

const imageMap = {
  "강서한강공원": "gangseo.jpg",
  "광나루한강공원": "gwangnaru.jpg",
  "난지한강공원": "nanji.jpg",
  "뚝섬한강공원": "dduksum.jpg",
  "망원한강공원": "mangwon.jpg",
  "반포한강공원": "banpo.jpg",
  "양화한강공원": "yanghwa.jpg",
  "여의도한강공원": "yeido.jpg",
  "이촌한강공원": "ichon.png",
  "잠실한강공원": "jamsil.jpg",
  "잠원한강공원": "jamwon.jpg",
  "노들섬": "nodle.png",
}



/* -------------------------------
  🔵 추천 공원 클릭
  (점수 전달 ❌, 서버에서 이미 로그 저장)
-------------------------------- */
function goPark(park) {
  router.push("/park/" + encodeURIComponent(park.name))
}

/* -------------------------------
  🔵 citydata 로딩 (지도용만)
-------------------------------- */
async function loadCityData() {
  try {
    const res = await api.get("http://127.0.0.1:8000/api/citydata/")

    apiParks.value = res.data.data.map(item => ({
      name: item.place_name,
      image: imageMap[item.place_name] || "default.jpg",
      congestion: item.live_congestion_level,
      temperature: item.temperature,
      popMin: item.live_population_min,
      popMax: item.live_population_max,

      score: item.score,

      score_breakdown: item.score_breakdown,
    }))

  } catch (err) {
    console.error("API ERROR:", err)
  }
}

/* -------------------------------
  🔵 오늘의 추천 TOP3 (공통)
-------------------------------- */
async function loadTodayRecommendations() {
  try {
    const res = await api.get(
      "http://127.0.0.1:8000/api/recommendations/today/"
    )
    recommendations.value = res.data.recommendations
  } catch (e) {
    console.error("오늘의 추천 오류:", e)
  } finally {
    isLoadingTop3.value = false
  }
}

/* -------------------------------
  🔵 추천 많이 받은 공원 TOP3
-------------------------------- */
function openChatbot() {
  if (!userInput.value.trim()) return

  // 애니메이션 시작점 저장
  chatOriginRect.value =
    chatInputRef.value?.getBoundingClientRect() ?? null

  initialChatQuery.value = userInput.value.trim()
  userInput.value = ""
  isChatOpen.value = true
}

function populationStabilityDesc(rank) {
  if (rank === 1) return "최근 추천 로그 기준, 방문 수요가 가장 안정적인 공원입니다."
  if (rank === 2) return "일정 수준의 꾸준한 추천이 유지되고 있는 공원입니다."
  return "특정 시간대에 추천이 집중되는 경향이 있는 공원입니다."
}


watch(
  chatMessages,
  (v) => {
    localStorage.setItem("chatMessages", JSON.stringify(v))
  },
  { deep: true }
)

watch(
  () => userStore.user,
  (u) => {
    if (!u) {
      chatMessages.value = []
      localStorage.removeItem("chatMessages")
    }
  }
)


/* -------------------------------
  🔵 초기 로딩
-------------------------------- */
onMounted(async () => {
  loadRecommendTopReport()
  await loadCityData()        // 지도용
  await loadTodayRecommendations() // Top 3
})
</script>


<template>
  <div class="container py-3 space-y-12">

    <!-- 로그인 영역 -->
    <section class="flex justify-end text-sm text-gray-500 mt-1">
      <template v-if="!userStore.user">
        <router-link to="/login">로그인/회원가입</router-link>
      </template>
      <template v-else>
        <div class="flex items-center gap-3">
          <span class="text-gray-800 font-semibold">{{ userStore.user.name }}님</span>
          <button @click="userStore.logout()" class="text-xs text-gray-500 hover:text-blue-600">로그아웃</button>
        </div>
      </template>
    </section>

    <!-- 제목 + 돋보기 검색 -->
    <div class="flex items-center justify-between">
      <div>
        <h1 class="text-3xl font-bold mb-6">지금 나에게 딱 맞는 한강공원은 어디일까?</h1>
      </div>

      <!-- 🔍 검색 아이콘 -->
      <div class="relative">
        <button @click="toggleSearch" class="p-2 rounded-full hover:bg-gray-100 transition">
          🔍
        </button>

        <!-- 🔍 ES 검색창 -->
        <div
          v-if="isSearchOpen"
          class="absolute right-0 mt-2 w-72 bg-white shadow-lg border rounded-xl p-3 z-50 animate-fadeScale"
        >
          <div class="flex gap-2 items-center">
            <input
              v-model="esKeyword"
              @keyup.enter="searchElastic"
              class="flex-1 border rounded-lg px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-blue-500"
              placeholder="공원 이름 (예: 뚝섬)"
            />
            <button
              @click="searchElastic"
              class="px-3 py-2 bg-blue-600 text-white rounded-lg text-sm hover:bg-blue-700"
            >
              검색
            </button>
          </div>

          <div v-if="esLoading" class="mt-2 text-xs text-gray-500">검색 중...</div>

          <!-- 자동완성 -->
          <div
            v-if="showAutocomplete && esAutocomplete.length > 0"
            class="mt-2 max-h-56 overflow-y-auto bg-white border rounded-lg"
          >
            <div
              v-for="item in esAutocomplete"
              :key="item.name"
              @click="clickAutocomplete(item)"
              class="px-3 py-2 text-sm hover:bg-gray-100 cursor-pointer"
            >
              {{ item.name }}
            </div>
          </div>

          <div v-if="showError" class="mt-2 text-xs text-red-600">검색 결과가 없습니다.</div>
        </div>
      </div>
    </div>

    <!-- 지도 -->
    <section :style="{ marginTop: isSearchOpen ? '80px' : '0px', transition: 'margin-top 0.25s ease' }">
      <HangangMap :parks="apiParks" />
    </section>

    <!-- 챗봇 트리거 -->
    <section class="flex justify-center">
      <div
        ref="chatInputRef"
        class="w-full max-w-xl rounded-xl bg-white border shadow px-4 py-3 flex gap-3 items-center cursor-text"
      >
        <span class="text-gray-500 text-xl">💬</span>

        <input
          v-model="userInput"
          class="flex-1 outline-none text-gray-700"
          placeholder="한강 공원에 대해 물어보세요"
          @keydown.enter.prevent="openChatbot"
        />

        <button
          @click="openChatbot"
          class="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition"
        >
          검색
        </button>
      </div>
    </section>

    <!-- TOP 3 -->
    <section>
      <h2 class="text-2xl font-semibold mb-6">오늘의 추천 공원</h2>

      <div v-if="isLoadingTop3" class="text-center text-gray-500">불러오는 중...</div>

      <div v-else class="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div
          v-for="park in recommendations"
          :key="park.name"
          @click="goPark(park)"
          class="rounded-2xl bg-white border shadow hover:shadow-xl cursor-pointer overflow-hidden"
        >
          <div class="h-32">
            <img :src="park.image" class="w-full h-full object-cover" />
          </div>

          <div class="p-5">
            <div class="flex justify-between">
              <h3 class="text-xl font-bold">{{ park.name }}</h3>
              <span class="text-2xl font-extrabold text-blue-600">{{ park.score }}</span>
            </div>
            <ul class="text-sm text-gray-600 list-disc pl-4">
              <li v-for="(reason, idx) in park.reasons" :key="idx">
                {{ reason }}
              </li>
            </ul>
          </div>
        </div>
      </div>
    </section>

    <!-- recommend TOP 3 -->
    <section class="mt-10">
      <h2 class="text-2xl font-semibold mb-1">전체 사용자에게 인기 있는 공원</h2>
      <p class="text-sm text-gray-500 mb-3">
        최근 추천 로그를 기준으로 집계된 인기 공원입니다.
      </p>

      <div v-if="isLoadingReport" class="text-gray-500">불러오는 중...</div>

      <div v-else-if="reportTop3.length === 0" class="text-gray-500">
        아직 추천 데이터가 충분하지 않아요. 공원을 둘러보고 추천을 남겨보세요!
      </div>

      <div v-else class="overflow-visible rounded-xl border bg-white shadow-sm">
        <table class="w-full text-sm">
          <thead class="bg-gray-50 text-gray-600">
            <tr>
              <th class="px-4 py-2 text-left">순위</th>
              <th class="px-4 py-2 text-left">공원</th>
              <th class="px-4 py-2 text-right">추천 횟수</th>
            </tr>
          </thead>

          <tbody>
            <tr
              v-for="(row, idx) in reportTop3"
              :key="row.park_name"
              class="group hover:bg-blue-50 cursor-pointer transition"
              @click="router.push('/park/' + encodeURIComponent(row.park_name))"
            >
              <!-- 순위 -->
              <td class="px-4 py-3 font-semibold">
                {{ idx + 1 }}
              </td>

              <!-- 공원명 + hover 설명 -->
              <td class="px-4 py-3 relative">
                <span class="font-medium text-gray-800">
                  {{ row.park_name }}
                </span>

                <!-- tooltip -->
                <div
                  class="absolute left-0 bottom-full mt-1 w-64 rounded-lg bg-black text-white text-xs px-3 py-2 opacity-0 group-hover:opacity-100 transition pointer-events-none z-20"
                >
                  {{ populationStabilityDesc(idx + 1) }}
                </div>
              </td>

              <!-- 추천 횟수 -->
              <td class="px-4 py-3 text-right font-bold text-blue-600">
                {{ row.recommend_count }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      
    </section>

    <ChatbotModal
      :open="isChatOpen"
      :messages="chatMessages"
      @update:messages="(v) => (chatMessages.value = v)"
      :origin-rect="chatOriginRect"
      :initial-query="initialChatQuery"
      @close="isChatOpen = false"
    />

  </div>
</template>

<style scoped>
.result-card {
  opacity: 0;
  animation: fadeIn 0.6s ease-out forwards;
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(12px); }
  to { opacity: 1; transform: translateY(0); }
}

@keyframes fadeScale {
  0% { opacity: 0; transform: scale(0.95); }
  100% { opacity: 1; transform: scale(1); }
}

.animate-fadeScale {
  animation: fadeScale 0.15s ease-out;
}

/* 지도 위 UI 겹침 버그 방지 */
.leaflet-container,
.leaflet-pane,
.leaflet-map-pane {
  z-index: 0 !important;
}
</style>