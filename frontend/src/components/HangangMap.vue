<!-- frontend/src/components/HangangMap.vue -->

<script setup>
import { onMounted, watch } from "vue"
import L from "leaflet"
import { parkCoords } from "../data/parkCoords.js"

const props = defineProps({
  parks: {
    type: Array,
    required: true
  }
})

let map = null
let markerLayer = null

/* --------------------------------
  🔵 Hover Box DOM
-------------------------------- */
const hoverBox = document.createElement("div")
hoverBox.style.position = "fixed"
hoverBox.style.pointerEvents = "none"
hoverBox.style.background = "white"
hoverBox.style.padding = "12px 16px"
hoverBox.style.borderRadius = "12px"
hoverBox.style.boxShadow = "0 4px 14px rgba(0,0,0,0.15)"
hoverBox.style.fontSize = "13px"
hoverBox.style.display = "none"
hoverBox.style.zIndex = "9999"
hoverBox.style.width = "180px"
document.body.appendChild(hoverBox)

/* --------------------------------
  🔵 Hover UI (서버 점수만 사용)
-------------------------------- */
function showHoverBox(e, park) {
  const breakdown = park.score_breakdown || {}

  const congestionScore = breakdown.congestion ?? 0
  const congestionDisplay = 100 - congestionScore
  const tempScore = breakdown.temperature ?? 0
  const populationScore = breakdown.population ?? 0
  const totalScore = park.score ?? 0

  let active = "red"
  if (totalScore >= 70) active = "green"
  else if (totalScore >= 40) active = "yellow"

  const smallLight = (color) => `
    <div style="
      width:10px;height:10px;border-radius:50%;
      margin-right:4px;
      background:${active===color
        ? color==='red'?'#ff4d4d':color==='yellow'?'#ffe15c':'#5cff86'
        : '#999'};
    "></div>
  `

  const bar = (label, score, color) => `
    <div style="margin-bottom:8px;font-size:12px;">
      <div style="margin-bottom:3px;font-weight:600;">${label}</div>
      <div style="width:120px;height:8px;background:#ddd;border-radius:6px;">
        <div style="width:${score}%;height:8px;background:${color};"></div>
      </div>
    </div>
  `

  hoverBox.innerHTML = `
    <div style="font-weight:700;font-size:15px;margin-bottom:8px;">
      ${park.name}
    </div>

    <div style="display:flex;align-items:center;margin-bottom:10px;">
      총점: <b style="margin:0 8px;">${totalScore}</b>
      <div style="display:flex;">
        ${smallLight("red")}
        ${smallLight("yellow")}
        ${smallLight("green")}
      </div>
    </div>

    <div style="height:1px;background:#e5e5e5;margin:8px 0;"></div>

    ${bar("혼잡도", congestionDisplay, "#ff6b6b")}
    ${bar("온도 적합도", tempScore, "#4dabf7")}
    ${bar("인구 변동 안정성", populationScore, "#82c91e")}
  `

  hoverBox.style.left = e.originalEvent.clientX + 15 + "px"
  hoverBox.style.top = e.originalEvent.clientY + 15 + "px"
  hoverBox.style.display = "block"
}

function moveHoverBox(e) {
  hoverBox.style.left = e.originalEvent.clientX + 15 + "px"
  hoverBox.style.top = e.originalEvent.clientY + 15 + "px"
}

function hideHoverBox() {
  hoverBox.style.display = "none"
}

/* --------------------------------
  🔵 지도 초기화
-------------------------------- */
function initMap() {
  map = L.map("hangang-map", {
    center: [37.55, 126.98],
    zoom: 12,
    zoomControl: false,
    dragging: false,
    scrollWheelZoom: false,
  })

  L.tileLayer(
    "https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png",
    { maxZoom: 19 }
  ).addTo(map)

  markerLayer = L.layerGroup().addTo(map)

  if (props.parks?.length) {
    renderMarkers(props.parks)
  }
}

/* --------------------------------
  🔵 마커 렌더링
-------------------------------- */
function renderMarkers(parks) {
  if (!map || !markerLayer) return
  if (!Array.isArray(parks) || parks.length === 0) return

  markerLayer.clearLayers()

  parks.forEach((park) => {
    const coords = parkCoords[park.name]
    if (!coords) return

    const marker = L.marker(coords, {
      icon: L.icon({
        iconUrl: "/markers/parks.png",
        iconSize: [32, 32],
        iconAnchor: [16, 32]
      })
    })

    marker.on("mouseover", (e) => showHoverBox(e, park))
    marker.on("mousemove", moveHoverBox)
    marker.on("mouseout", hideHoverBox)
    marker.on("click", () => {
      window.location.href = `/park/${encodeURIComponent(park.name)}`
    })

    markerLayer.addLayer(marker)
  })
}

watch(
  () => props.parks,
  (newVal) => {
    if (!map || !markerLayer) return
    if (!newVal || newVal.length === 0) return
    renderMarkers(newVal)
  }
)

onMounted(initMap)
</script>

<template>
  <div
    id="hangang-map"
    class="w-full h-80 rounded-xl shadow border overflow-hidden"
  ></div>
</template>

<style scoped>
#hangang-map {
  height: 350px;
}
</style>
