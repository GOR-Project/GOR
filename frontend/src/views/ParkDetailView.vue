<!-- frontend/src/views/ParkDetailView.vue -->

<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from "vue"
import { useRoute } from "vue-router"
import { useUserStore } from "../stores/user"
import api from "../utils/axios";
import DetailCard from "../components/DetailCard.vue"

// 🔵 항상 computed token 을 맨 위에서 선언
const userStore = useUserStore()
const token = computed(() => userStore.token)

const airQuality = ref(null)
const airQualityHistory = ref([])

// 라우터에서 공원 이름 받기
const route = useRoute()
const parkName = decodeURIComponent(route.params.name)

// 데이터 상태
const parkInfo = ref(null)
const isLoading = ref(true)

// 이미지 매핑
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
  "노들섬": "nodle.png"
}

// 🔵 안전한 headers 생성기
function authHeaders() {
  return token.value
    ? { Authorization: `Bearer ${token.value}` }
    : {}
}

/* =========================
   ⏱️ 측정 시각 → n분 전
========================= */
const measuredAgo = computed(() => {
  if (!airQuality.value?.measured_at) return null

  const t = airQuality.value.measured_at
  const measuredDate = new Date(
    t.slice(0, 4),
    t.slice(4, 6) - 1,
    t.slice(6, 8),
    t.slice(8, 10),
    t.slice(10, 12)
  )

  const diffMin = Math.floor((Date.now() - measuredDate.getTime()) / 60000)

  if (diffMin < 1) return "방금 전 업데이트"
  if (diffMin < 60) return `${diffMin}분 전 업데이트`
  return `${Math.floor(diffMin / 60)}시간 전 업데이트`
})

/* =========================
   🎨 대기질 색상
========================= */
const airQualityColor = computed(() => {
  switch (airQuality.value?.cai_grade) {
    case "좋음": return "text-blue-600"
    case "보통": return "text-green-600"
    case "나쁨": return "text-orange-500"
    case "매우나쁨": return "text-red-600"
    default: return "text-gray-400"
  }
})

/* =========================
   😊 대기질 아이콘
========================= */
const airQualityIcon = computed(() => {
  switch (airQuality.value?.cai_grade) {
    case "좋음": return "😄"
    case "보통": return "🙂"
    case "나쁨": return "😷"
    case "매우나쁨": return "🚫"
    default: return "⏳"
  }
})


// 🔵 상세 페이지 접근 로그 저장
async function saveViewLog(name) {
  if (!token.value) return
  try {
    await api.post(
      "http://127.0.0.1:8000/api/viewlog/",
      { park: name },
      { headers: authHeaders() }
    )
  } catch (e) {
    console.warn("뷰 로그 저장 실패:", e)
  }
}

// API 호출
async function loadDetail() {
  try {
    const res = await api.get(
      `http://127.0.0.1:8000/api/park/${encodeURIComponent(parkName)}/`,
      { headers: authHeaders() }
    )

    const item = res.data.data

    parkInfo.value = {
      ...item,
      image: imageMap[item.place_name] || "default.jpg",
      score: item.score,
      comment:
        item.score >= 80
          ? "지금 정말 여유롭고 쾌적한 시간이에요!"
          : item.score >= 60
          ? "지금 방문하기 좋은 편안한 시간대예요."
          : "약간 붐비는 시간대지만 산책은 충분히 가능해요!",
    }

    // 🔵 조회 로그 저장
    await saveViewLog(item.place_name)

    isLoading.value = false
  } catch (e) {
    console.error(e)
    isLoading.value = false
  }
}

const predStats = ref(null)

function airQualityPenalty(grade) {
  switch (grade) {
    case "좋음": return 0
    case "보통": return -3
    case "나쁨": return -8
    case "매우나쁨": return -15
    default: return 0
  }
}

const adjustedScore = computed(() => {
  if (!parkInfo.value) return null
  const base = parkInfo.value.score
  const penalty = airQuality.value
    ? airQualityPenalty(airQuality.value.cai_grade)
    : 0
  return Math.max(0, base + penalty)
})

async function loadPredictionErrorStats() {
  try {
    const res = await api.get(
      "http://127.0.0.1:8000/api/report/prediction-error-stats/",
      { headers: authHeaders() }
    )
    predStats.value = res.data
  } catch (e) {
    console.warn("예측 오차 통계 로드 실패:", e)
    predStats.value = null
  }
}

async function loadAirQuality() {
  try {
    const res = await api.get(
      `http://127.0.0.1:8000/api/parks/${encodeURIComponent(parkName)}/air-quality/`
    )
    airQuality.value = res.data.data

    airQualityHistory.value.push({
      time: res.data.data.measured_at,
      cai: Number(res.data.data.cai),
    })

    // 최근 6개만 유지 (약 1시간)
    airQualityHistory.value = airQualityHistory.value.slice(-6)

  } catch (e) {
    console.warn("대기질 정보 로드 실패:", e)
    airQuality.value = null
  }
}

/* =========================
   🧠 점수 애니메이션
========================= */
const animatedScore = ref(0)

watch(
  () => adjustedScore.value,
  (newScore) => {
    if (newScore === null) return

    const start = animatedScore.value
    const diff = newScore - start
    const duration = 600
    const startTime = performance.now()

    function animate(time) {
      const progress = Math.min((time - startTime) / duration, 1)
      animatedScore.value = Math.round(start + diff * progress)
      if (progress < 1) requestAnimationFrame(animate)
    }

    requestAnimationFrame(animate)
  },
  { immediate: true }
)

onMounted(async () => {
  await loadDetail()
  await loadPredictionErrorStats()
  await loadAirQuality()
})

</script>

<template>
  <div class="container py-10 space-y-12">

    <!-- 로딩 -->
    <div v-if="isLoading" class="text-center text-gray-500 py-20">
      불러오는 중...
    </div>

    <!-- 데이터 없음 -->
    <div v-else-if="!parkInfo" class="text-center text-gray-600 py-20">
      해당 공원 데이터를 찾지 못했습니다.
    </div>

    <!-- 상세 페이지 -->
    <div v-else>

      <!-- 대표 이미지 -->
      <div class="w-full h-64 rounded-2xl overflow-hidden shadow">
        <img :src="'/' + parkInfo.image" class="w-full h-full object-cover" />
      </div>

      <!-- 기본 정보 -->
      <section class="mt-6 space-y-2">
        <h1 class="text-3xl font-bold text-gray-900">{{ parkInfo.place_name }}</h1>

        <div class="inline-block px-4 py-2 bg-blue-600 text-white rounded-xl text-lg font-bold mt-3">
          종합 점수: {{ parkInfo.score }}
        </div>

        <p class="text-blue-700 font-semibold text-lg mt-2">
          {{ parkInfo.comment }}
        </p>
      </section>

      <!-- 실시간 정보 -->
      <section>
        <h2 class="text-2xl font-semibold mt-10 mb-6">현재 환경 요약</h2>

        <!-- 🔵 핵심 요약 -->
        <div class="grid grid-cols-1 md:grid-cols-3 gap-6 mb-6">

          <!-- 통합 대기환경 -->
          <div class="p-6 rounded-2xl shadow border bg-white">
            <p class="text-sm text-gray-500 mb-1">통합 대기환경</p>

            <div class="flex items-center gap-3">
              <span class="text-4xl">{{ airQualityIcon }}</span>
              <p
                v-if="airQuality"
                class="text-3xl font-bold"
                :class="airQualityColor"
              >
                {{ airQuality.cai_grade }}
                <span class="text-base text-gray-400 font-medium">
                  (CAI {{ airQuality.cai }})
                </span>
              </p>

              <p v-else class="text-gray-400 text-lg">집계 중</p>
            </div>

            <p v-if="measuredAgo" class="text-xs text-gray-400 mt-2">
              {{ measuredAgo }}
            </p>
          </div>

          <!-- 종합 점수 -->
          <div class="p-6 rounded-2xl shadow bg-blue-600 text-white flex flex-col justify-center">
            <p v-if="adjustedScore !== parkInfo.score"
              class="text-sm text-orange-600 mt-1">
              대기질 영향으로 {{ parkInfo.score - adjustedScore }}점 하락
            </p>
            <p class="text-sm opacity-80 mb-1">종합 점수</p>
            <p class="text-5xl font-extrabold tracking-tight">
              {{ animatedScore }}
            </p>
            <p class="text-sm text-white/90 mt-2">
              {{
                adjustedScore >= 80
                  ? "지금 방문하기에 매우 좋은 시간대입니다."
                  : adjustedScore >= 60
                  ? "혼잡도가 낮아 비교적 여유로운 방문이 가능합니다."
                  : "다소 붐빌 수 있으니 시간대를 조정해보세요."
              }}
            </p>
          </div>

          <!-- 상태 코멘트 -->
          <div class="p-6 rounded-2xl shadow border bg-white flex flex-col justify-center">
            <p class="text-sm text-gray-500 mb-1">환경 코멘트</p>
            <p class="text-lg font-semibold text-gray-800">
              {{
                airQuality?.cai_grade === "좋음"
                  ? "야외 활동에 매우 적합한 환경입니다."
                  : airQuality?.cai_grade === "보통"
                  ? "일반적인 야외 활동에 무리가 없습니다."
                  : airQuality?.cai_grade === "나쁨"
                  ? "민감군은 야외 활동 시 주의가 필요합니다."
                  : "환경 정보를 확인 중입니다."
              }}
            </p>
          </div>
        </div>

        <!-- 🔵 세부 지표 -->
        <div class="grid grid-cols-1 md:grid-cols-3 gap-5">
          <DetailCard
            v-if="airQuality"
            title="미세먼지 (PM10)"
            :value="airQuality.pm10 + ' ㎍/㎥'"
          />

          <DetailCard
            v-if="airQuality"
            title="초미세먼지 (PM2.5)"
            :value="airQuality.pm25 + ' ㎍/㎥'"
          />

          <DetailCard
            v-if="airQuality && airQuality.ozone"
            title="오존 (O₃)"
            :value="airQuality.ozone + ' ppm'"
          />

          <DetailCard
            v-else-if="airQuality"
            title="오존 (O₃)"
            value="집계 중"
          />
        </div>
      </section>

      <!-- 예측 -->
      <section>
        <h2 class="text-2xl font-semibold mt-12 mb-4">
          혼잡도 / 인구 예측
        </h2>

        <div class="bg-white border rounded-xl p-6 shadow">
          <div class="grid grid-cols-2 gap-6">
            <div>
              <p class="text-gray-600 text-sm mb-1">1시간 후 ({{ parkInfo.fcst1_time }})</p>
              <p class="font-bold text-lg">
                혼잡도: <span class="text-blue-600">{{ parkInfo.fcst1_congestion_level }}</span>
              </p>
              <p class="text-gray-700">
                예상 인구: {{ parkInfo.fcst1_population_min }} ~ {{ parkInfo.fcst1_population_max }}명
              </p>
            </div>

            <div>
              <p class="text-gray-600 text-sm mb-1">2시간 후 ({{ parkInfo.fcst2_time }})</p>
              <p class="font-bold text-lg">
                혼잡도: <span class="text-green-600">{{ parkInfo.fcst2_congestion_level }}</span>
              </p>
              <p class="text-gray-700">
                예상 인구: {{ parkInfo.fcst2_population_min }} ~ {{ parkInfo.fcst2_population_max }}명
              </p>
            </div>
          </div>
        </div>
      </section>

      <!-- 예측 오차 통계 -->
      <section v-if="predStats" class="mt-8">
        <h2 class="text-2xl font-semibold mb-4">예측 신뢰도(누적 평균 오차)</h2>

        <div class="bg-white border rounded-xl p-6 shadow space-y-2">
          <p class="text-gray-900 font-semibold">
            1시간 예측 평균 오차:
            <span class="text-blue-700">
              {{ predStats.horizon_1h !== null ? (predStats.horizon_1h * 100).toFixed(1) + '%' : '데이터 없음' }}
            </span>
            <span class="text-gray-500 text-sm">
              (표본 {{ predStats.sample_count_1h }})
            </span>
          </p>

          <p class="text-gray-900 font-semibold">
            2시간 예측 평균 오차:
            <span class="text-green-700">
              {{ predStats.horizon_2h !== null ? (predStats.horizon_2h * 100).toFixed(1) + '%' : '데이터 없음' }}
            </span>
            <span class="text-gray-500 text-sm">
              (표본 {{ predStats.sample_count_2h }})
            </span>
          </p>
        </div>
      </section>

    </div>
  </div>
</template>

<style scoped></style>
