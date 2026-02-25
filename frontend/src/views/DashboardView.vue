<!-- frontend/src/views/DashboardView.vue -->

<script setup>
import { ref, computed, onMounted, onActivated } from "vue"
import { useRouter } from "vue-router"
import { useUserStore } from "../stores/user"

import { Bar } from "vue-chartjs"
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  Tooltip,
  Legend
} from "chart.js"

import PersonalRecommendCard from "../components/PersonalRecommendCard.vue"
import api from "../utils/axios"

ChartJS.register(
  CategoryScale,
  LinearScale,
  BarElement,
  Tooltip,
  Legend
)

const router = useRouter()
const userStore = useUserStore()
const token = computed(() => userStore.token)

/* =========================
  상태 변수
========================= */
const recentViews = ref([])
const topViewedParks = ref([])
const topSearchKeywords = ref([])
const recentRecommendations = ref([])
const preference = ref({})

/* 개인화 추천 결과 */
const personalizedRecommendations = ref([])

const batchReport = ref([])

const isLoading = ref(true)
const error = ref(false)

/* =========================
  대시보드 데이터 로딩
========================= */
async function loadDashboard() {
  try {
    const res = await api.get("http://127.0.0.1:8000/api/dashboard/", {
      headers: {
        Authorization: token.value ? `Bearer ${token.value}` : ""
      }
    })

    recentViews.value = res.data.recent_views || []
    topViewedParks.value = res.data.top_viewed_parks || []
    topSearchKeywords.value = res.data.top_search_keywords || []
    recentRecommendations.value = res.data.recent_recommendations || []
    preference.value = res.data.preference || {}

  } catch (err) {
    console.error("Dashboard API 오류:", err)
    error.value = true
  }
}

/* =========================
  개인화 추천 로딩
========================= */
const eligible = ref(false)
const guidMessage = ref("")

async function loadPersonalizedRecommendations() {
  try {
    const res = await api.get(
      "http://127.0.0.1:8000/api/recommendations/personal/",
      {
        params: { log: "true" }
      }
    )

    eligible.value = res.data.eligible
    guidMessage.value = res.data.message || ""
    personalizedRecommendations.value = res.data.recommendations || []
  } catch (err) {
    console.error("개인화 추천 오류:", err)
  }
}

/* =========================
  Spark 배치 리포트
========================= */
async function loadBatchReport() {
  try {
    const res = await api.get(
      "http://127.0.0.1:8000/api/dashboard/batch-report/"
    )
    batchReport.value = res.data || []
  } catch (err) {
    console.error("Batch report 오류:", err)
  }
}

function summarizeRecommendation(reasonJson) {
  if (!reasonJson) return "사용자 행동 패턴을 기반으로 추천되었습니다."

  const reasons = []

  if (reasonJson.env?.length) {
    reasons.push("최근 방문 패턴과 환경 조건을 반영")
  }

  if (reasonJson.preference?.length) {
    reasons.push("개인 취향 분석 결과 반영")
  }

  if (reasons.length === 0) {
    return "사용자 행동 로그를 기반으로 추천되었습니다."
  }

  return reasons.join(" · ") + " 추천"
}


/* =========================
  차트 데이터
========================= */
const batchChartOptions = computed(() => ({
  responsive: true,
  maintainAspectRatio: false,

  plugins: {
    legend: {
      display: false,
    },
    tooltip: {
      backgroundColor: "#111827", // gray-900
      titleColor: "#F9FAFB",
      bodyColor: "#E5E7EB",
      padding: 10,
      callbacks: {
        label: (ctx) => `평균 ${ctx.parsed.y.toLocaleString()}명`,
      },
    },
  },

  scales: {
    x: {
      grid: {
        display: false,
      },
      ticks: {
        color: "#374151", // gray-700
        font: { size: 11 },
      },
    },
    y: {
      beginAtZero: true,
      grid: {
        color: "#E5E7EB", // gray-200
        borderDash: [4, 4],
      },
      ticks: {
        color: "#6B7280", // gray-500
        callback: (v) => `${v.toLocaleString()}명`,
      },
    },
  },
}))


const batchChartData = computed(() => ({
  labels: batchReport.value.map(r => r.place_name),
  datasets: [
    {
      label: "공원별 평균 인구 (명)",
      data: batchReport.value.map(r => Math.round(r.avg_population)),

      // 핵심 스타일
      backgroundColor: "rgba(37, 99, 235, 0.75)", // blue-600
      borderColor: "rgba(37, 99, 235, 1)",
      borderWidth: 1,
      borderRadius: 6,
      barThickness: 28,

      // hover 효과
      hoverBackgroundColor: "rgba(29, 78, 216, 0.9)", // blue-700
    }
  ]
}))

async function loadAll() {
  isLoading.value = true
  try {
    await loadDashboard()
    await loadPersonalizedRecommendations()
    await loadBatchReport()
  } catch (e) {
    error.value = true
  }
  isLoading.value = false
}

onMounted(loadAll)
onActivated(loadAll)
</script>

<template>
  <div class="container py-10 space-y-12">

    <h1 class="text-3xl font-bold">내 대시보드</h1>

    <!-- 로딩 -->
    <div v-if="isLoading" class="text-gray-500">
      불러오는 중...
    </div>

    <!-- 오류 -->
    <div v-else-if="error" class="text-red-500">
      데이터를 불러오지 못했습니다.
    </div>

    <!-- =========================
      최근 본 공원
    ========================= -->
    <section v-else>
      <h2 class="text-xl font-semibold mb-4">최근 본 공원</h2>

      <div v-if="recentViews.length === 0" class="text-gray-500">
        아직 조회한 공원이 없습니다.
      </div>

      <div v-else class="space-y-3">
        <div
          v-for="item in recentViews.slice(0, 3)"
          :key="item.created_at"
          @click="router.push('/park/' + encodeURIComponent(item.park__name))"
          class="p-4 bg-white border rounded-xl shadow cursor-pointer"
        >
          <p class="font-bold">{{ item.park__name }}</p>
          <p class="text-xs text-gray-400">
            {{ new Date(item.created_at).toLocaleString() }}
          </p>
        </div>
      </div>
    </section>

    <!-- =========================
      나를 위한 추천 공원
    ========================= -->
    <section>
      <h2 class="text-xl font-semibold mb-1">나를 위한 추천 공원</h2>
      <p class="text-sm text-gray-500 mb-4">
        최근 방문 기록과 선호 성향을 종합해 추천한 결과입니다.
      </p>

      <!-- 신규 유저 / 추천 불가 -->
      <div v-if="!eligible" class="text-gray-500">
        {{ guidMessage || "공원을 조금 더 둘러보면 맞춤 추천을 제공해드려요 🙂" }}
      </div>

      <!-- 추천 가능하지만 결과가 아직 없음 (거의 없음) -->
      <div
        v-else-if="eligible && personalizedRecommendations.length === 0"
        class="text-gray-400"
      >
        현재 조건에 맞는 추천 공원이 없습니다.
      </div>

      <!-- 정상 추천 -->
      <div v-else class="grid grid-cols-1 md:grid-cols-3 gap-6">
        <PersonalRecommendCard
          v-for="park in personalizedRecommendations"
          :key="park.park_id"
          :park="park"
        />
      </div>
    </section>

    <!-- =========================
      자주 본 공원
    ========================= -->
    <section>
      <h2 class="text-xl font-semibold mb-4">내가 자주 본 공원</h2>

      <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div
          v-for="item in topViewedParks"
          :key="item.park__name"
          @click="router.push('/park/' + item.park__name)"
          class="p-5 bg-blue-50 border rounded-xl cursor-pointer
                hover:bg-blue-100 transition"
        >
          <p class="font-bold text-blue-700">{{ item.park__name }}</p>
          <p class="text-sm">조회 {{ item.count }}회</p>
        </div>
      </div>
    </section>

    <!-- =========================
      검색 키워드
    ========================= -->
    <section>
      <h2 class="text-xl font-semibold mb-4">자주 검색한 키워드</h2>

      <div class="flex flex-wrap gap-2">
        <span
          v-for="item in topSearchKeywords"
          :key="item.query"
          class="px-3 py-1 bg-gray-100 rounded-full text-sm text-gray-600"
        >
          {{ item.query }} ({{ item.count }})
        </span>
      </div>
    </section>

    <!-- =========================
      취향 분석
    ========================= -->
    <section>
      <h2 class="text-xl font-semibold mb-4">내 취향 분석</h2>

      <div class="p-5 bg-white border rounded-xl space-y-2">
        <p>✔ 조용한 분위기 선호: <b>{{ preference.calm ? "YES" : "NO" }}</b></p>
        <p>✔ 야경 감성 선호: <b>{{ preference.night ? "YES" : "NO" }}</b></p>
        <p>✔ 활동적인 성향: <b>{{ preference.active ? "YES" : "NO" }}</b></p>
      </div>
    </section>

    <!-- =========================
      이전 추천 기록 (로그)
    ========================= -->
    <section v-if="!eligible" class="p-5 bg-gray-50 border rounded-xl text-sm">
      공원을 둘러보고 나만의 추천을 받아보세요 😊
    </section>

    <section v-if="eligible">
      <h2 class="text-xl font-semibold mb-3">최근에 추천받았던 공원</h2>

      <div v-if="recentRecommendations.length === 0" class="text-gray-500">
        아직 추천 히스토리가 없습니다.
      </div>

      <div v-else class="space-y-2">
        <div
          v-for="item in recentRecommendations"
          :key="item.created_at"
          @click="router.push('/park/' + encodeURIComponent(item.park__name))"
          class="p-3 bg-white border rounded-lg text-sm cursor-pointer
                hover:shadow hover:border-blue-300 transition"
        >
          <p class="font-bold">{{ item.park__name }}</p>

          <p class="text-sm text-blue-600">
            점수 {{ item.score }}
          </p>

          <!-- ✅ 요약 설명만 유지 -->
          <p class="text-xs text-gray-500 mt-1">
            {{ summarizeRecommendation(item.reason_json) }}
          </p>
        </div>
      </div>
    </section>


    <!-- =========================
      Spark 배치 리포트
    ========================= -->
    <section>
      <h2 class="text-xl font-semibold mb-4">
        전체 공원 평균 인구
      </h2>

      <!-- 데이터 없을 때 가드 -->
      <div v-if="batchReport.length === 0" class="text-gray-500">
        배치 분석 결과가 아직 없습니다.
      </div>

      <!-- 차트는 height 있는 컨테이너로 감싸야 함 -->
      <div
        v-else
        class="bg-white border rounded-2xl p-6 shadow-sm"
        style="height: 420px;"
      >
        <Bar
          :data="batchChartData"
          :options="batchChartOptions"
        />
      </div>
    </section>


  </div>
</template>

<style scoped>
</style>
