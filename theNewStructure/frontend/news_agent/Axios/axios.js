import axios from "axios"
import { ElMessage } from "element-plus"

const request = axios.create({
    baseURL: "/api",
    timeout: 5000,
})

// 请求拦截器：自动携带 token
request.interceptors.request.use(
    (config) => {
        const token = localStorage.getItem("token")
        if (token) {
            config.headers.Authorization = `Bearer ${token}`
        }
        return config
    },
    (error) => Promise.reject(error)
)

// 响应拦截器：统一处理 401
request.interceptors.response.use(
    (response) => {
        const res = response.data
        return res
    },
    (error) => {
        if (error.response && error.response.status === 401) {
            localStorage.removeItem("token")
            ElMessage.warning("登录已过期，请重新登录")
            window.location.href = "/login"
        }
        return Promise.reject(error)
    }
)

export default request;