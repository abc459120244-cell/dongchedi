#!/usr/bin/env bash
# 使用本地已构建的 target/dongchedi.jar 部署，避免服务器重新下载 Maven 依赖。
set -euo pipefail

cd "$(dirname "$0")/.."

if [ ! -f "target/dongchedi.jar" ]; then
  echo "缺少 target/dongchedi.jar，请先在本地执行：mvn clean package" >&2
  exit 1
fi

if ! command -v docker >/dev/null 2>&1; then
  echo "未安装 Docker，请先执行 deploy/deploy-ubuntu.sh 或安装 docker.io 与 docker-compose-v2。" >&2
  exit 1
fi

docker compose -f deploy/docker-compose.yml config >/dev/null
docker build -f deploy/Dockerfile.runtime -t deploy-app:latest .
docker compose -f deploy/docker-compose.yml up -d --no-build

echo "部署完成：http://服务器公网IP/"
