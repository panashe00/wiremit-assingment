FROM node:22-alpine AS build

WORKDIR /web

# Install the locked npm dependencies before copying source files.
COPY package.json package-lock.json ./
RUN npm ci

COPY . .

# Vite embeds this value into the static files during the build.
ARG VITE_API_URL=http://localhost:8000
ENV VITE_API_URL=${VITE_API_URL}
RUN npm run build

FROM nginx:alpine

COPY --from=build /web/dist /usr/share/nginx/html

EXPOSE 80
