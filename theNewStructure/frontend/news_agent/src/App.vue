<template>
  <div class="chat-wrapper">
    <el-scrollbar ref="scrollContainer" class="chat-container">
      <div class="chat-list">
        <div v-for="(msg, index) in chatHistory" :key="index" :class="['chat-item', msg.role === 'user' ? 'user-style' : 'assistant-style']">
          <el-avatar :size="36">{{ msg.role === 'user' ? 'U' : 'AI' }}</el-avatar>
          <div class="message-bubble">
            <div class="message-content">{{ msg.content }}</div>
          </div>
        </div>
      </div>
    </el-scrollbar>
    <div class="chat-footer">
      <el-input v-model="inputMessage" placeholder="请输入内容..." type="textarea" :rows="2" resize="none" @keydown.enter.exact.prevent="sendMessage" />
      <div class="btn-group">
        <el-button type="primary" :loading="isLoading" @click="sendMessage">发送</el-button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, nextTick } from 'vue'
import { ElMessage } from 'element-plus'
import request from '../Axios/axios' 

const inputMessage = ref('')
const isLoading = ref(false)
//为什么这里是空的，什么时候绑定了上面的容器
const scrollContainer = ref(null)

const chatHistory = ref([
  { role: 'assistant', content: '你好！我是 AI 助理，请问有什么可以帮您？' }
])

const sendMessage = async () => {
  if (!inputMessage.value.trim() || isLoading.value) return

  const userText = inputMessage.value.trim()
  chatHistory.value.push({ role: 'user', content: userText })
  inputMessage.value = ''
  scrollToBottom()

  isLoading.value = true

  // 创建一个空的 AI 回复对象用于占位和流式追加
  //reactive，ref以及storetoref的区别,这里的响应式变量变了，下面的push怎么办
  //为什么回答会出现在前端页面，没看到绑定和把结果输出到某一个容器里啊
  const aiMessageObj = reactive({ role: 'assistant', content: '' })
  chatHistory.value.push(aiMessageObj)

  try {
    //下面是什么用法，没见过
    await request.post('/chat', {
      message: userText,
      //SLICE的具体用法
      history: chatHistory.value.slice(0, -2)
    }, {
      responseType: 'text', 
      onDownloadProgress: (progressEvent) => {
        // progressEvent.event.target.response 包含了目前为止收到的所有文本
        const currentTotalText = progressEvent.event.target.response
        
        // 实时更新前端气泡内容
        aiMessageObj.content = currentTotalText
        scrollToBottom()
      }
    })

  } catch (error) {
    console.error('对话失败：', error)
    ElMessage.error('请求失败，请检查网络或 Nginx 配置')
    aiMessageObj.content = '❌（消息传输发生意外，请稍后重试）'
  } finally {
    isLoading.value = false
    scrollToBottom()
  }
}

const scrollToBottom = async () => {
  //这里是什么意思
  await nextTick()
  if (scrollContainer.value) {
    //美元符号是什么意思
    const scrollEl = scrollContainer.value.$el.querySelector('.el-scrollbar__wrap')
    if (scrollEl) {
      //这里滑动的具体细节
      scrollEl.scrollTo({ top: scrollEl.scrollHeight, behavior: 'smooth' })
    }
  }
}
</script>

<style scoped>
.chat-wrapper {
  display: flex;
  flex-direction: column;
  height: 85vh;
  border: 1px solid #e4e7ed;
  border-radius: 12px;
  background-color: #f5f7fa;
  overflow: hidden;
  box-shadow: 0 4px 16px rgba(0,0,0,0.04);
}

.chat-header {
  padding: 16px 20px;
  background-color: #fff;
  border-bottom: 1px solid #e4e7ed;
}

.chat-container {
  flex: 1;
  padding: 20px 15px;
  background-color: #f9fafc;
}

.chat-list {
  display: flex;
  flex-direction: column;
  gap: 20px;
  padding-bottom: 10px;
}

.chat-item {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  max-width: 85%;
}

.user-style {
  flex-direction: row-reverse;
  align-self: flex-end;
}
.user-style .message-bubble {
  background-color: #409eff;
  color: #fff;
  border-radius: 12px 4px 12px 12px;
}

.assistant-style {
  align-self: flex-start;
}
.assistant-style .message-bubble {
  background-color: #fff;
  color: #303133;
  border-radius: 4px 12px 12px 12px;
  box-shadow: 0 2px 10px rgba(0,0,0,0.03);
}

.message-bubble {
  padding: 11px 15px;
  font-size: 14px;
  line-height: 1.6;
  word-break: break-all;
  white-space: pre-wrap; /* 保持大模型的换行格式 */
}

.avatar {
  font-weight: bold;
  flex-shrink: 0;
}
.user-av { background-color: #79bbff; }
.ai-av { background-color: #67c23a; }

.chat-footer {
  padding: 16px 20px;
  background-color: #fff;
  border-top: 1px solid #e4e7ed;
}

.btn-group {
  display: flex;
  justify-content: flex-end;
  margin-top: 10px;
}
</style>