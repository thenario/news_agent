// 1. 修正：去掉了多余的 "er"，正确的函数名是 createRouter 和 createWebHistory
import { createRouter, createWebHistory } from "vue-router";
import { ElMessage } from "element-plus"; // 记得引入 ElMessage 弹窗

const routes = [
  // 独立页面：登录和注册不需要外壳，依然平铺在外层
  {
    path: "/login",
    name: "LoginPage",
    component: () => import("../pages/loginPage.vue"),
  },
  {
    path: "/register",
    name: "RegisterPage",
    component: () => import("../pages/registerPage.vue"),
  },

  // 嵌套页面：加一个根路径 '/' 作为写字楼外壳
  {
    path: "/",
    component: () => import("../layouts/mainLayout.vue"), // 👈 引入你刚才创建的标签页布局组件
    redirect: "/chat", // 默认输入网址直接重定向到聊天页
    children: [
      {
        path: "chat", 
        name: "ChatPage",
        component: () => import("../pages/chatPage.vue"),
        meta: { requireAuth: true },
      },
      // 以后如果有个人中心或者其他页面，直接加在下面即可：
      // {
      //   path: "profile",
      //   name: "ProfilePage",
      //   component: () => import("../pages/profilePage.vue"),
      // }
    ],
  },
];

const router = createRouter({
  history: createWebHistory(),
  routes,
});

router.beforeEach((to, from, next) => {
  const token = localStorage.getItem("token");
  
  if (to.meta.requireAuth) {
    if (token) {
      next();
    } else {
      ElMessage.warning("请先登录后再操作");
      next({
        path: "/login",
        query: { redirect: to.fullPath },
      });
    }
  } else {
    next();
  }
});

export default router;