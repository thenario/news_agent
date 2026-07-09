<template>
  <div class="auth-container">
    <el-card class="auth-card">
      <h2 class="auth-title">AI 助手 - 登录</h2>
      <el-form :model="loginForm" :rules="rules" ref="loginFormRef" label-position="top">
        <el-form-item label="账号" prop="username">
          <el-input v-model="loginForm.username" placeholder="请输入用户名/邮箱" clearable />
        </el-form-item>
        
        <el-form-item label="密码" prop="password">
          <el-input v-model="loginForm.password" type="password" placeholder="请输入密码" show-password />
        </el-form-item>

        <div class="auth-options">
          <el-checkbox v-model="rememberMe">记住我</el-checkbox>
          <el-link type="primary" :underline="false" @click="goToRegister">注册新账号</el-link>
        </div>

        <el-form-item>
          <el-button type="primary" class="auth-btn" :loading="loading" @click="handleLogin">登录</el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import request from '../Axios/axios' // 保持与你一致的路径

const router = useRouter()
const loginFormRef = ref(null)
const loading = ref(false)
const rememberMe = ref(false)

const loginForm = reactive({
  username: '',
  password: ''
})

const rules = {
  username: [{ required: true, message: '请输入账号', trigger: 'blur' }],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, max: 20, message: '密码长度在 6 到 20 个字符', trigger: 'blur' }
  ]
}

const handleLogin = async () => {
  if (!loginFormRef.value) return
  
  await loginFormRef.value.validate(async (valid) => {
    if (valid) {
      loading.value = true
      try {
        const res = await request.post('/login', loginForm)
        // 假设后端返回 token
        if (res.data && res.data.token) {
          localStorage.setItem('token', res.data.token)
          ElMessage.success('登录成功！')
          router.push('/chat') // 跳转到你的聊天页面路径
        } else {
          ElMessage.error(res.data.message || '登录失败')
        }
      } catch (error) {
        console.error(error)
        ElMessage.error('网络错误或服务器异常')
      } finally {
        loading.value = false
      }
    }
  })
}

const goToRegister = () => {
  router.push('/register')
}
</script>

<style scoped>
.auth-container {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 100vh;
  background-color: #f5f7fa; /* 匹配你聊天背景色 */
}

.auth-card {
  width: 400px;
  padding: 20px;
  border-radius: 12px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.04);
}

.auth-title {
  text-align: center;
  margin-bottom: 30px;
  color: #303133;
}

.auth-options {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.auth-btn {
  width: 100%;
  height: 40px;
  font-size: 16px;
}
</style>