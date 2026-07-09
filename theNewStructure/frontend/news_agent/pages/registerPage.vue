<template>
  <div class="auth-container">
    <el-card class="auth-card">
      <h2 class="auth-title">AI 助手 - 注册</h2>
      <el-form :model="registerForm" :rules="rules" ref="registerFormRef" label-position="top">
        <el-form-item label="用户名" prop="username">
          <el-input v-model="registerForm.username" placeholder="请设置用户名" clearable />
        </el-form-item>

        <el-form-item label="密码" prop="password">
          <el-input v-model="registerForm.password" type="password" placeholder="请设置密码" show-password />
        </el-form-item>

        <el-form-item label="确认密码" prop="rePassword">
          <el-input v-model="registerForm.rePassword" type="password" placeholder="请再次输入密码" show-password />
        </el-form-item>

        <div class="auth-options">
          <span class="tips">已有账号？</span>
          <el-link type="primary" :underline="false" @click="goToLogin">立即登录</el-link>
        </div>

        <el-form-item>
          <el-button type="success" class="auth-btn" :loading="loading" @click="handleRegister">注册</el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import request from '../Axios/axios'

const router = useRouter()
const registerFormRef = ref(null)
const loading = ref(false)

const registerForm = reactive({
  username: '',
  password: '',
  rePassword: ''
})

// 自定义校验：二次密码是否一致
const validatePass2 = (rule, value, callback) => {
  if (value === '') {
    callback(new Error('请再次输入密码'))
  } else if (value !== registerForm.password) {
    callback(new Error('两次输入密码不一致!'))
  } else {
    callback()
  }
}

const rules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 3, max: 15, message: '长度在 3 到 15 个字符', trigger: 'blur' }
  ],
  password: [
    { required: true, message: '请设置密码', trigger: 'blur' },
    { min: 6, max: 20, message: '密码长度在 6 到 20 个字符', trigger: 'blur' }
  ],
  rePassword: [
    { required: true, validator: validatePass2, trigger: 'blur' }
  ]
}

const handleRegister = async () => {
  if (!registerFormRef.value) return
  
  await registerFormRef.value.validate(async (valid) => {
    if (valid) {
      loading.value = true
      try {
        // 实际发送请求时不需要传 rePassword 给后端
        const submitData = {
          username: registerForm.username,
          password: registerForm.password
        }
        const res = await request.post('/register', submitData)
        
        if (res.data && res.data.code === 200) { // 假设成功状态码为 200
          ElMessage.success('注册成功，正在跳转登录...');
          setTimeout(() => {
            router.push('/login')
          }, 1500)
        } else {
          ElMessage.error(res.data.message || '注册失败')
        }
      } catch (error) {
        console.error(error)
        ElMessage.error('注册请求失败，请检查网络')
      } finally {
        loading.value = false
      }
    }
  })
}

const goToLogin = () => {
  router.push('/login')
}
</script>

<style scoped>
/* 样式复用登录页，保持视觉统一 */
.auth-container {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 100vh;
  background-color: #f5f7fa;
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
  justify-content: flex-end;
  align-items: center;
  margin-bottom: 20px;
  font-size: 14px;
}

.tips {
  color: #909399;
}

.auth-btn {
  width: 100%;
  height: 40px;
  font-size: 16px;
}
</style>