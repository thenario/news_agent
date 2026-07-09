<template>
  <div class="tabs-layout">
    <el-tabs v-model="activeTab" type="card" @tab-click="handleTabClick">
      <el-tab-pane label="AI 聊天" name="/chat" />
      <el-tab-pane label="个人中心" name="/profile" />
    </el-tabs>
    <div class="tabs-content">
      <router-view /> </div>
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'

const router = useRouter()
const route = useRoute() // 在子层级里用 useRoute() 就绝对不会是 undefined 了！
const activeTab = ref(route.path)

watch(() => route.path, (newPath) => { activeTab.value = newPath })
const handleTabClick = (tab) => { router.push(tab.props.name) }
</script>