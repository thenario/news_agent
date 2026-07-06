FROM nginx:alpine
# 把刚才写的网页放进 nginx 服务器的目录里
COPY index.html /usr/share/nginx/html/
# 暴露 80 端口
EXPOSE 80