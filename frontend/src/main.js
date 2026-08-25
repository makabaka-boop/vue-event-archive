import { createApp } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'
import App from './App.vue'
import Workbench from './views/Workbench.vue'
import EventDetail from './views/EventDetail.vue'
import './styles.css'

// Home goes straight to the workbench — no landing/intro page.
const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'workbench', component: Workbench },
    { path: '/events/:id', name: 'event-detail', component: EventDetail, props: true }
  ]
})

createApp(App).use(router).mount('#app')
