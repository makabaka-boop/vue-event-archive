<template>
  <div class="layout">
    <header class="topbar">
      <h1 @click="$router.push('/')" style="cursor:pointer">活动档案协作平台</h1>
      <span class="sub">创建 · 场次 · 报名 · 素材 · 审阅 · 历史</span>
    </header>
    <main class="container">
      <router-view />
    </main>
  </div>
</template>

<script setup>
</script>
