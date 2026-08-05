FROM nginx:1.28.3-alpine

COPY deploy/nginx.conf /etc/nginx/conf.d/default.conf

COPY index.html offline.html manifest.webmanifest sw.js /usr/share/nginx/html/
COPY assets/ /usr/share/nginx/html/assets/
COPY content/ /usr/share/nginx/html/content/

RUN chown -R nginx:nginx /usr/share/nginx/html

EXPOSE 8080
STOPSIGNAL SIGQUIT

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
  CMD wget -q --spider http://127.0.0.1:8080/healthz || exit 1

CMD ["nginx", "-g", "daemon off;"]
