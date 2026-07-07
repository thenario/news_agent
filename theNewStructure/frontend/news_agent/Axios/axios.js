import axios from "axios"

const request = axios.create({
    // 🔴 注意：不要再写死 http://127.0.0.1:8000 了
    // 写成 '/api'，这样前端发请求会变成 http://当前域名/api/chat
    // 刚好能被 Nginx 的 location /api 拦截到并转发
    baseURL: "/api", 
    timeout: 5000,
})

request.interceptors.response.use(
    (response) => {
        const res = response.data
        return res
    },
    (error) => {
        return Promise.reject(error)
    }
)

export default request;