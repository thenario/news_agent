<template>
  <div class="tabs-layout">
    <div class="tabs-header">
      <el-tabs v-model="activeTab" type="card" @tab-click="handleTabClick">
        <el-tab-pane label="AI 聊天" name="/chat" />
        <el-tab-pane label="个人中心" name="/profile" />
      </el-tabs>
      <el-button type="danger" size="small" @click="handleLogout">退出登录</el-button>
    </div>
    <div class="tabs-content">
      <router-view />
    </div>

    <el-dialog
      v-model="showLogoutDialog"
      title="退出登录"
      width="320px"
      align-center
    >
      <span>确定要退出登录吗？</span>
      <template #footer>
        <el-button @click="showLogoutDialog = false">取消</el-button>
        <el-button type="danger" @click="confirmLogout">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import request from '../Axios/axios'

const router = useRouter()
const route = useRoute()
const activeTab = ref(route.path)
const showLogoutDialog = ref(false)

watch(() => route.path, (newPath) => { activeTab.value = newPath })
const handleTabClick = (tab) => { router.push(tab.props.name) }

const handleLogout = () => {
  showLogoutDialog.value = true
}

const confirmLogout = async () => {
  try {
    await request.post("/logout")
    localStorage.removeItem("token")
    ElMessage.success("已退出登录")
    router.push("/login")
  } catch {
    // 不处理
  }
}
</script>

<style scoped>
.tabs-layout {
  padding: 20px;
  max-width: 1200px;
  margin: 0 auto;
}
.tabs-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.tabs-content {
  margin-top: 16px;
}
</style>