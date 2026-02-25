<!-- frontend/src/components/PersonalRecommendCard.vue -->

<script setup>
// ============================================================
// PersonalRecommendCard.vue
// - 개인화 추천 카드 1개를 렌더링
// - (1) 이미지 + 공원명 + 점수
// - (2) 환경 기여도(%) 도넛 차트
// - (3) 점수 변화 히스토리(라인 차트)
// - (4) 점수 변화량(▲/▼) 표시
// ============================================================

import axios from "axios"
import { ref, computed, watch } from "vue"
import { useRouter } from "vue-router"

// ------------------------------------------------------------
// vue-chartjs 컴포넌트
// - Doughnut: 기여도 도넛 차트
// - Line: 점수 히스토리 라인 차트
// ------------------------------------------------------------
import { Doughnut, Line } from "vue-chartjs"

// ------------------------------------------------------------
// chart.js 본체 + 필요한 요소들
// - Doughnut에는 ArcElement가 필요
// - Line에는 LineElement, PointElement, CategoryScale, LinearScale가 필요
// - Tooltip/Legend는 둘 다에서 사용
// ------------------------------------------------------------
import {
  Chart as ChartJS,
  ArcElement,
  LineElement,
  PointElement,
  CategoryScale,
  LinearScale,
  Tooltip,
  Legend
} from "chart.js"

// ------------------------------------------------------------
// props: 상위 컴포넌트(DashboardView.vue)에서 park 객체를 전달받음
// 기대 형태 예시:
// park = {
//   park_id: 1,
//   name: "뚝섬한강공원",
//   image: "/ttukseom.jpg",
//   score: 82,
//   reasons: {
//     env: [
//       { factor: "혼잡도", score: 40, ratio: 50 },
//       { factor: "기온", score: 25, ratio: 30 },
//       { factor: "인구", score: 15, ratio: 20 },
//     ],
//     preference: [
//       { message: "조용한 공원을 선호하는 사용자 성향 반영" },
//     ]
//   }
// }
// ------------------------------------------------------------
const props = defineProps({
  park: {
    type: Object,
    required: true
  }
})

const router = useRouter()

// ============================================================
// 1) 점수 히스토리 로딩 (작은 라인 차트에 사용)
// - 카드별로 park_id가 다르므로 카드 단위로 history API 호출
// - 대시보드가 추천을 새로 뿌릴 때 park가 바뀌면 다시 로딩해야 함
// ============================================================
const scoreHistory = ref([])

/**
 * 점수 히스토리 API 호출
 * - Authorization이 필요한 API라면 토큰을 헤더에 넣어야 함
 * - 여기서는 localStorage access 토큰을 사용
 *
 * 응답 예시:
 * { history: [{ time: "12-18 17:20", score: 78 }, ...] }
 */
async function loadScoreHistory() {
  // park_id가 없으면 요청할 수 없음
  if (!props.park?.park_id) return

  try {
    const res = await axios.get(
      `http://127.0.0.1:8000/api/recommendations/history/${props.park.park_id}/`,
      {
        headers: {
          Authorization: `Bearer ${localStorage.getItem("access")}`
        }
      }
    )

    scoreHistory.value = res.data.history || []
  } catch (e) {
    // 실패해도 카드 UI 전체가 죽으면 안되므로 warn만 찍고 넘어감
    console.warn("점수 히스토리 로딩 실패", e)
    scoreHistory.value = []
  }
}

/**
 * park_id가 바뀌면(추천이 갱신되면) 즉시 히스토리를 다시 로딩
 * - immediate: true -> 처음 렌더링 시에도 1회 실행
 */
watch(
  () => props.park?.park_id,
  (id) => {
    if (id) loadScoreHistory()
  },
  { immediate: true }
)

// ============================================================
// 2) 점수 변화량 계산
// - 히스토리가 2개 이상이면 변화량 표시 (마지막 - 이전)
// ============================================================
const scoreDiff = computed(() => {
  if (scoreHistory.value.length < 2) return null
  const last = scoreHistory.value.at(-1).score
  const prev = scoreHistory.value.at(-2).score
  return last - prev
})

// ============================================================
// 3) 점수에 따른 색상(초/노/빨)
// - 점수 텍스트 색상 + 도넛 중앙 텍스트 + 라인 차트 선 색상에 사용
// ============================================================
const scoreColor = computed(() => {
  const score = props.park?.score ?? 0
  if (score >= 80) return "#22C55E" // green-500
  if (score >= 60) return "#F59E0B" // amber-500
  return "#EF4444"                 // red-500
})

// ============================================================
// 4) 도넛 차트: env(기여도%)만 사용
// - env: [{factor, score, ratio}] 3개를 기대
// ============================================================
const envReasons = computed(() => props.park?.reasons?.env || [])

// ------------------------------------------------------------
// ChartJS 요소 등록 (이거 안 하면 Line이 안 뜸!)
// ------------------------------------------------------------
ChartJS.register(
  ArcElement,       // Doughnut 필수
  LineElement,      // Line 필수
  PointElement,     // Line 점 표시 필수
  CategoryScale,    // Line x축(카테고리) 필수
  LinearScale,      // Line y축(숫자) 필수
  Tooltip,
  Legend,
)

// ============================================================
// 5) 도넛 차트 데이터
// - ratio(%)만 시각화
// - 색상은 scoreColor(초/노/빨) 기반으로 “톤 3단계” 구성
//   (환경요소 3개가 같은 계열로도 구분되게)
// ============================================================
const ENV_COLOR_MAP = {
  "혼잡도": "rgba(34, 197, 94, 0.5)",   // soft green
  "기온":   "rgba(234, 179, 8, 0.5)",   // soft yellow (yellow-500)
  "인구":   "rgba(168, 85, 247, 0.5)",  // soft purple
}

const doughnutData = computed(() => {
  const env = envReasons.value

  return {
    labels: env.map(r => r.factor),
    datasets: [
      {
        data: env.map(r => r.ratio),
        backgroundColor: env.map(
          r => ENV_COLOR_MAP[r.factor] || "#9CA3AF"
        ),
        borderWidth: 1,
        hoverOffset: 6
      }
    ],
  }
})

// 도넛 차트 옵션
const doughnutOptions = computed(() => ({
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: { position: "bottom" },
    tooltip: {
      callbacks: {
        label: (ctx) => `${ctx.label}: ${ctx.parsed}%`
      }
    }
  },
  cutout: "65%"
}))

// ============================================================
// 6) 라인 차트(점수 히스토리)
// - history = [{ time, score }]
// - 작은 미니 그래프 형태로 보여주기 위해 축/범례 숨김
// ============================================================
const historyChartData = computed(() => ({
  labels: scoreHistory.value.map(h => h.time),
  datasets: [
    {
      data: scoreHistory.value.map(h => h.score),
      borderColor: scoreColor.value,
      tension: 0.4,
      fill: false,
      pointRadius: 0 // 미니그래프라 점을 숨기는게 깔끔함
    }
  ]
}))

const historyChartOptions = computed(() => ({
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: { display: false }
  },
  scales: {
    x: { display: false },
    y: { display: false }
  }
}))

// ============================================================
// 7) 취향(텍스트) 이유
// - preference: [{ message }]
// ============================================================
const preferenceReasons = computed(() => props.park?.reasons?.preference || [])

// ============================================================
// 8) 카드 클릭 -> 공원 상세로 이동
// - router 경로는 기존 구현에 맞춰 park name 기반 이동
// ============================================================
function goDetail() {
  router.push("/park/" + encodeURIComponent(props.park.name))
}
</script>

<template>
  <!-- 카드 전체 클릭 가능 -->
  <div
    @click="goDetail"
    class="rounded-2xl bg-white border shadow hover:shadow-xl cursor-pointer overflow-hidden"
  >
    <!-- 이미지 영역 -->
    <div class="h-32 bg-gray-100">
      <img
        :src="park.image || '/default.jpg'"
        class="w-full h-full object-cover"
        @error="$event.target.src='/default.jpg'"
      />
    </div>

    <div class="p-5">
      <!-- 헤더: 공원명 + 점수 -->
      <div class="flex justify-between items-center">
        <h3 class="text-lg font-bold">{{ park.name }}</h3>

        <!-- 점수 텍스트는 점수에 따라 초/노/빨 -->
        <span
          class="text-xl font-extrabold"
          :style="{ color: scoreColor }"
        >
          {{ park.score }}
        </span>
      </div>

      <!-- 취향 기반 텍스트 이유 -->
      <ul
        v-if="preferenceReasons.length"
        class="text-xs text-gray-600 mt-2 list-disc pl-4"
      >
        <li v-for="(r, i) in preferenceReasons" :key="i">
          {{ r.message }}
        </li>
      </ul>

      <!-- 도넛 차트: 환경 기여도 -->
      <div class="mt-4" style="height: 170px;">
        <!-- key를 park_id로 주면 카드 재사용 시 차트 갱신 안정적 -->
        <Doughnut
          :key="park.park_id"
          :data="doughnutData"
          :options="doughnutOptions"
        />
      </div>
    </div>
  </div>
</template>
