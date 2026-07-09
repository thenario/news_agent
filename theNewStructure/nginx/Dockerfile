FROM docker.m.daocloud.io/library/nginx:stable-alpine

RUN rm /etc/nginx/conf.d/default.conf

# 读取 nginx/conf 下的配置
COPY nginx/conf/nginx.conf /etc/nginx/nginx.conf

# 读取根目录下前端dist打包文件
COPY frontend/news_agent/dist/ /usr/share/nginx/html/

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]