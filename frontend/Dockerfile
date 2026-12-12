FROM node:22-alpine AS build
WORKDIR /app/frontend
COPY package*.json ./
RUN npm ci
COPY . .
ARG VITE_API_URL=http://127.0.0.1:8000
ARG FRONTEND_URL=http://127.0.0.1:3000
RUN npm run build

FROM nginx:alpine
COPY --from=build /app/frontend/dist/ /usr/share/nginx/html/
COPY nginx.conf /etc/nginx/conf.d/default.conf
