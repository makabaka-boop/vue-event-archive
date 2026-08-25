import { createRouter, createWebHistory } from 'vue-router'
import Workbench from './views/Workbench.vue'
import EventList from './views/EventList.vue'
import EventDetail from './views/EventDetail.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'workbench', component: Workbench },
    { path: '/events', name: 'events', component: EventList },
    { path: '/events/:id', name: 'event-detail', component: EventDetail, props: true }
  ]
})

export default router
