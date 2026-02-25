// frontend/src/stores/user.js

import { defineStore } from "pinia"
import axios from "axios"

export const useUserStore = defineStore("user", {
  state: () => ({
    user: JSON.parse(localStorage.getItem("user")) || null,
    access: localStorage.getItem("access") || null,
    refresh: localStorage.getItem("refresh") || null,

    toast: {
      show: false,
      message: "",
      type: "success",
    },
  }),

  getters: {
    token(state) {
      return state.access
    }
  },

  actions: {
    notify(message, type = "success") {
      this.toast.message = message
      this.toast.type = type
      this.toast.show = true

      setTimeout(() => {
        this.toast.show = false
      }, 2500)
    },

    async login(email, password) {
      try {
        const res = await axios.post("http://127.0.0.1:8000/api/login/", {
          username: email,
          password: password,
        })

        this.access = res.data.access
        this.refresh = res.data.refresh
        const name = res.data.name

        // 로컬스토리지 저장
        localStorage.setItem("access", this.access)
        localStorage.setItem("refresh", this.refresh)

        this.user = {
          email: email,
          name: name,
        }

        localStorage.setItem("user", JSON.stringify(this.user))

        return true
      } catch (err) {
        console.error("LOGIN FAILED:", err)
        return false
      }
    },

    logout(options = {}) {
      const { confirmLogout = true, silent = false } = options

      if (confirmLogout) {
        const ok = confirm("로그아웃 하시겠습니까?")
        if (!ok) return
      }

      this.user = null
      this.access = null
      this.refresh = null

      localStorage.removeItem("access")
      localStorage.removeItem("refresh")
      localStorage.removeItem("user")

      if (!silent) {
        this.notify("로그아웃 되었습니다.")
      }
    },
  },
})
