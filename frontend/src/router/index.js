// frontend/src/router/index.js

import { createRouter, createWebHistory } from 'vue-router'
import HomeView from '../views/HomeView.vue'
import ParkDetailView from '../views/ParkDetailView.vue'
import DashboardView from '../views/DashboardView.vue'
import LoginView from '../views/LoginView.vue'
import SignUpView from '../views/SignUpView.vue'

const routes = [
  { path: '/', component: HomeView },
  { path: '/park/:name', component: ParkDetailView, props: true },
  { path: '/dashboard', component: DashboardView },
  { path: '/login', name: 'login',component: LoginView },
  {
  path: '/signup',
  name: 'signup',
  component: SignUpView
}
]

export default createRouter({
  history: createWebHistory(),
  routes
})
