// frontend/src/utils/axios.js

import axios from "axios"
import { useUserStore } from "../stores/user"
import router from "../router"

const api = axios.create({
  baseURL: "http://127.0.0.1:8000",
  timeout: 5000,
})

let isRefreshing = false
let refreshQueue = []
let isNotifyingAuth = false

function resolveQueue(error, newAccess = null) {
  refreshQueue.forEach(({ resolve, reject }) => {
    if (error) reject(error)
    else resolve(newAccess)
  })
  refreshQueue = []
}

/** 요청마다 access 자동 부착 */
api.interceptors.request.use(
  (config) => {
    const userStore = useUserStore()
    if (userStore.token) {
      config.headers = config.headers || {}
      config.headers.Authorization = `Bearer ${userStore.token}`
    }
    return config
  },
  (error) => Promise.reject(error)
)

api.interceptors.response.use(
  res => res,
  async err => {
    const userStore = useUserStore()
    const originalRequest = err.config

    // 401이 아닌 경우 그대로 반환
    if (!err.response || err.response.status !== 401) {
      return Promise.reject(err)
    }

    // 로그인 안 한 상태(토큰 자체 없음)에서 보호된 API 맞으면: "만료" 알림 없이 로그인 화면만
    if (!userStore.token || !userStore.refresh) {
      if (!isNotifyingAuth) {
        isNotifyingAuth = true
        router.replace("/login")
        setTimeout(() => {
          isNotifyingAuth = false
        }, 500)
      }
      return Promise.reject(err)
    }

    // refresh 요청 자체가 401이면 무한루프 방지
    if (originalRequest?.url?.includes("/api/token/refresh/")) {
      userStore.logout({ confirmLogout: false, silent: true })

      if (!isNotifyingAuth) {
        isNotifyingAuth = true
        alert("로그인이 만료되었습니다. 다시 로그인해주세요.")
        router.replace("/login")
        setTimeout(() => {
          isNotifyingAuth = false
        }, 500)
      }
      return Promise.reject(err)
    }

    // 이미 재시도 했는데도 401이면 종료
    if (originalRequest._retry) {
      userStore.logout({ confirmLogout: false, silent: true })

      if (!isNotifyingAuth) {
        isNotifyingAuth = true
        alert("로그인이 만료되었습니다. 다시 로그인해주세요.")
        router.replace("/login")
        setTimeout(() => {
          isNotifyingAuth = false
        }, 500)
      }
      return Promise.reject(err)
    }

    // refresh 중이면 큐에 대기
    if (isRefreshing) {
      return new Promise((resolve, reject) => {
        refreshQueue.push({ resolve, reject })
      }).then((newAccess) => {
        originalRequest.headers = originalRequest.headers || {}
        originalRequest.headers.Authorization = `Bearer ${newAccess}`
        return api(originalRequest)
      })
    }

    // refresh 시작
    originalRequest._retry = true
    isRefreshing = true

    try {
      const refreshRes = await axios.post(
        "http://127.0.0.1:8000/api/token/refresh/",
        { refresh: userStore.refresh }
      )

      const newAccess = refreshRes.data.access

      userStore.access = newAccess
      localStorage.setItem("access", newAccess)

      resolveQueue(null, newAccess)

      originalRequest.headers = originalRequest.headers || {}
      originalRequest.headers.Authorization = `Bearer ${newAccess}`

      return api(originalRequest)

    } catch (refreshErr) {
      resolveQueue(refreshErr, null)
      userStore.logout({ confirmLogout: false, silent: true })

      if (!isNotifyingAuth) {
        isNotifyingAuth = true
        alert("세션이 만료되었습니다. 다시 로그인해주세요.")
        router.replace("/login")
        setTimeout(() => {
          isNotifyingAuth = false
        }, 500)
      }

      return Promise.reject(refreshErr)

    } finally {
      isRefreshing = false
    }
  }
)

export default api
