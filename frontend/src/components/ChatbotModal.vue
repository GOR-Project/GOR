<!-- frontend/src/components/ChatbotModal.vue -->

<script setup>
import { ref, watch, nextTick, onMounted, onBeforeUnmount } from "vue"
import { useRouter } from "vue-router"
import api from "../utils/axios"

const props = defineProps({
  open: Boolean,
  originRect: Object,
  initialQuery: String,
  messages: {
    type: Array,
    default: () => []
  },
})

const emit = defineEmits(["update:messages", "close"])
const router = useRouter()

const modalRef = ref(null)
const chatRef = ref(null)
const isVisible = ref(false)

/**
 * 로컬 state
 * - props.messages를 초기값으로 쓰되,
 * - 이후에는 로컬에서 push/pop 하고, 변경분을 emit으로 상위에 반영
 */
const messages = ref([...props.messages])

const input = ref("")
const isSending = ref(false)

let eventSource = null

function onKeydown(e) {
  if (e.key === "Escape") emit("close")
}
onMounted(() => window.addEventListener("keydown", onKeydown))
onBeforeUnmount(() => window.removeEventListener("keydown", onKeydown))

/** 상위(HomeView)에서 내려주는 messages가 바뀌면 로컬에도 반영 */
watch(
  () => props.messages,
  (v) => {
    // 동일참조/무한루프 방지: 길이/내용이 이미 같으면 스킵하고 싶으면 여기서 비교 가능
    messages.value = Array.isArray(v) ? [...v] : []
  },
  { deep: true }
)

/** 로컬 messages 변경 시 상위로 동기화 */
watch(
  messages,
  () => {
    emit("update:messages", messages.value)
  },
  { deep: true }
)

watch(
  () => props.open,
  async (v) => {
    if (v) {
      document.body.style.overflow = "hidden"
      isVisible.value = true

      // 비어있을 때만 초기 메시지 넣기 (로그 유지 핵심)
      if (!messages.value || messages.value.length === 0) {
        messages.value = [{ role: "assistant", content: "어떤 한강 공원을 찾고 계신가요?" }]
      }

      await nextTick()
      playOpenAnimation()

      if (props.initialQuery) {
        sendMessage(props.initialQuery, true)
      } else {
        await nextTick()
        scrollToBottom()
      }
    } else {
      document.body.style.overflow = ""
      isVisible.value = false
      closeStream()
    }
  }
)

function playOpenAnimation() {
  if (!modalRef.value || !props.originRect) return

  const r = props.originRect
  const el = modalRef.value

  el.style.position = "fixed"
  el.style.left = `${r.left}px`
  el.style.top = `${r.top}px`
  el.style.width = `${r.width}px`
  el.style.height = `${r.height}px`
  el.style.opacity = "0"
  el.style.transform = "translateY(10px) scale(0.96)"
  el.style.transition = "none"

  requestAnimationFrame(() => {
    el.style.transition = "all 0.35s cubic-bezier(.22,.61,.36,1)"
    el.style.left = "50%"
    el.style.top = "50%"
    el.style.transform = "translate(-50%, -50%) translateY(0) scale(1)"
    el.style.width = "760px"
    el.style.height = "720px"
    el.style.borderRadius = "18px"
    el.style.opacity = "1"
  })
}

function closeStream() {
  if (eventSource) {
    eventSource.close()
    eventSource = null
  }
  isSending.value = false
}

function scrollToBottom() {
  const el = chatRef.value
  if (!el) return
  el.scrollTop = el.scrollHeight
}

function sendMessage(text, auto = false) {
  const q = (text || "").trim()
  if (!q) return
  if (!auto) input.value = ""

  closeStream()

  const assistantMsg = { role: "assistant", content: "", parks: null }
  messages.value.push({ role: "user", content: q })
  messages.value.push(assistantMsg)
  isSending.value = true

  eventSource = new EventSource(`/api/chat/stream/?q=${encodeURIComponent(q)}`)

  eventSource.onmessage = async (e) => {
    if (!e.data) return
    const data = JSON.parse(e.data)

    if (data.token) {
      assistantMsg.content += data.token
      await nextTick()
      scrollToBottom()
    }

    if (data.parks) {
      assistantMsg.parks = data.parks
      isSending.value = false
      closeStream()
      await nextTick()
      scrollToBottom()
    }
  }

  eventSource.onerror = () => {
    isSending.value = false
    closeStream()
    if (!assistantMsg.content) {
      assistantMsg.content =
        "⚠️ 답변을 가져오는 중 오류가 발생했습니다. 잠시 후 다시 시도해 주세요."
    }
  }
}

function percentLabel(v) {
  const n = Number(v ?? 0)
  if (Number.isNaN(n)) return 0
  return Math.max(0, Math.min(100, Math.round(n)))
}

/** 혼잡도 “표시”만 반대로 */
function invertedPercent(v) {
  const n = percentLabel(v)
  return 100 - n
}

async function onClickParkCard(p) {
  try {
    await api.post("/api/chatbot/click/", {
      park_name: p.name,
      source_query: null,
    })
  } catch (e) {
    // 실패해도 UX 방해하지 않기
  } finally {
    router.push(`/park/${encodeURIComponent(p.name)}`)
  }
}
</script>


<template>
  <teleport to="body">
    <div v-if="isVisible" class="overlay">
      <div class="backdrop" @click.self="emit('close')" />

      <div ref="modalRef" class="modal">
        <header class="header">
          <div class="title">
            <div class="dot"></div>
            <h2>한강 공원 챗봇</h2>
          </div>
          <button class="close" @click="emit('close')" aria-label="close">✕</button>
        </header>

        <div ref="chatRef" class="chat">
          <div v-for="(m, i) in messages" :key="i" :class="['msg', m.role]">
            <div class="bubble">
              <div class="text">{{ m.content }}</div>

              <div v-if="m.parks" class="parks">
                <div
                  v-for="(p, idx) in m.parks"
                  :key="p.name"
                  :class="['park-card', { primary: idx === 0 }]"
                  @click="onClickParkCard(p)"
                >
                  <div class="park-top">
                    <strong class="park-name">{{ p.name }}</strong>
                    <span class="final-score">{{ percentLabel(p.final_score) }}</span>
                  </div>

                  <div class="scores">
                    <span class="pill">혼잡도 {{ invertedPercent(p.scores.congestion) }}%</span>
                    <span class="pill">기온 {{ percentLabel(p.scores.temperature) }}%</span>
                    <span class="pill">인구 {{ percentLabel(p.scores.population) }}%</span>
                    <span v-if="percentLabel(p.scores.personalized) > 0" class="pill personal">
                      개인화 +{{ percentLabel(p.scores.personalized) }}
                    </span>
                  </div>

                  <div class="score-bars">
                    <div class="bar">
                      <span :style="{ width: invertedPercent(p.scores.congestion) + '%' }"></span>
                    </div>
                    <div class="bar temp">
                      <span :style="{ width: percentLabel(p.scores.temperature) + '%' }"></span>
                    </div>
                    <div class="bar pop">
                      <span :style="{ width: percentLabel(p.scores.population) + '%' }"></span>
                    </div>
                  </div>

                  <p class="reason">{{ p.reason }}</p>
                </div>
              </div>
            </div>
          </div>

          <div v-if="isSending" class="msg assistant">
            <div class="bubble typing">
              <span class="t1"></span><span class="t2"></span><span class="t3"></span>
            </div>
          </div>
        </div>

        <form class="input" @submit.prevent="sendMessage(input)">
          <input
            v-model="input"
            class="text-input"
            placeholder="예: 노들섬 추천해줘 / 지금 한강 어디가 덜 붐벼?"
            autocomplete="off"
          />
          <button class="send" type="submit" :disabled="isSending">전송</button>
        </form>
      </div>
    </div>
  </teleport>
</template>

<style scoped>
.overlay {
  position: fixed;
  inset: 0;
  z-index: 9999;
}

.backdrop {
  position: absolute;
  inset: 0;
  background: rgba(0, 0, 0, 0.55);
  backdrop-filter: blur(10px);
}

.modal {
  background: radial-gradient(1200px 600px at 20% 0%, rgba(59,130,246,0.22), rgba(17,17,17,1) 60%);
  color: #fff;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  box-shadow: 0 30px 100px rgba(0,0,0,0.65);
  border: 1px solid rgba(255,255,255,0.08);
}

.header {
  height: 56px;
  padding: 0 16px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 1px solid rgba(255, 255, 255, 0.10);
}

.title {
  display: flex;
  align-items: center;
  gap: 10px;
}

.dot {
  width: 10px;
  height: 10px;
  border-radius: 999px;
  background: #3b82f6;
  box-shadow: 0 0 0 4px rgba(59,130,246,0.18);
}

.header h2 {
  margin: 0;
  font-size: 16px;
  letter-spacing: -0.2px;
}

.close {
  width: 36px;
  height: 36px;
  border-radius: 10px;
  border: 1px solid rgba(255,255,255,0.10);
  background: rgba(255,255,255,0.06);
  color: #fff;
  cursor: pointer;
}

.close:hover {
  background: rgba(255,255,255,0.10);
}

.chat {
  flex: 1;
  padding: 16px;
  overflow-y: auto;
}

.msg {
  display: flex;
  margin-bottom: 12px;
}

.msg.user {
  justify-content: flex-end;
}

.bubble {
  max-width: 78%;
  padding: 12px 12px;
  border-radius: 16px;
  background: rgba(255, 255, 255, 0.10);
  border: 1px solid rgba(255,255,255,0.08);
}

.msg.user .bubble {
  background: rgba(59,130,246,0.28);
  border-color: rgba(59,130,246,0.18);
}

.text {
  white-space: pre-wrap;
  line-height: 1.5;
  font-size: 14px;
}

.parks {
  margin-top: 10px;
  display: grid;
  gap: 10px;
}

.park-card {
  padding: 12px;
  background: rgba(0,0,0,0.25);
  border: 1px solid rgba(255,255,255,0.08);
  border-radius: 14px;
  cursor: pointer;
  transition: transform 0.12s ease, background 0.12s ease;
}

.park-card:hover {
  background: rgba(255,255,255,0.08);
  transform: translateY(-1px);
}

.park-card.primary {
  border: 2px solid #60a5fa;
  box-shadow:
    0 0 0 3px rgba(96,165,250,0.25),
    0 12px 30px rgba(96,165,250,0.35);
  background: rgba(96,165,250,0.12);
}

.park-card.primary .park-name {
  color: #bfdbfe;
}

.park-card.primary .final-score {
  color: #dbeafe;
}

.park-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
}

.park-name {
  font-size: 15px;
}

.final-score {
  font-weight: 800;
  font-size: 18px;
  color: #93c5fd;
}

.scores {
  margin-top: 8px;
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.pill {
  font-size: 12px;
  padding: 4px 8px;
  border-radius: 999px;
  background: rgba(255,255,255,0.08);
  border: 1px solid rgba(255,255,255,0.08);
  color: rgba(255,255,255,0.88);
}

.pill.personal {
  background: rgba(34,197,94,0.16);
  border-color: rgba(34,197,94,0.18);
}

.score-bars {
  margin-top: 10px;
}

.bar {
  height: 7px;
  background: rgba(255,255,255,0.12);
  border-radius: 999px;
  overflow: hidden;
  margin-top: 6px;
}

.bar span {
  display: block;
  height: 100%;
  background: #3b82f6;
}

.bar.temp span { background: #22c55e; }
.bar.pop span { background: #f59e0b; }

.reason {
  margin-top: 10px;
  font-size: 12px;
  color: rgba(255,255,255,0.72);
  line-height: 1.45;
}

.input {
  display: flex;
  gap: 10px;
  padding: 12px;
  border-top: 1px solid rgba(255,255,255,0.10);
  background: rgba(0,0,0,0.18);
}

.text-input {
  flex: 1;
  padding: 12px 12px;
  border-radius: 14px;
  border: 1px solid rgba(255,255,255,0.12);
  outline: none;
  background: rgba(255,255,255,0.92);
  color: #0b1220; /* ✅ 입력 글자 확실히 보이게 */
  font-size: 14px;
}

.text-input::placeholder {
  color: rgba(11,18,32,0.55);
}

.send {
  padding: 12px 16px;
  border-radius: 14px;
  border: 0;
  background: #3b82f6;
  color: #fff;
  font-weight: 700;
  cursor: pointer;
}

.send:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

/* typing dots */
.typing {
  display: inline-flex;
  gap: 6px;
  align-items: center;
  padding: 12px 14px;
}

.typing span {
  width: 6px;
  height: 6px;
  border-radius: 999px;
  background: rgba(255,255,255,0.70);
  display: inline-block;
  animation: bounce 1.1s infinite ease-in-out;
}

.typing .t2 { animation-delay: 0.12s; }
.typing .t3 { animation-delay: 0.24s; }

@keyframes bounce {
  0%, 80%, 100% { transform: translateY(0); opacity: 0.55; }
  40% { transform: translateY(-4px); opacity: 1; }
}
</style>
