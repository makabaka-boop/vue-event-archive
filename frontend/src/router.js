import { createRouter, createWebHistory } from 'vue-router'
import Workbench from './views/Workbench.vue'
import EventDetail from './views/EventDetail.vue'

const routes = [
  { path: '/', name: 'workbench', component: Workbench },
  { path: '/events/:id', name: 'event-detail', component: EventDetail, props: true },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

export default router
