# ProofPath 生产镜像（task-15 · 部署场配置）
# 多阶段构建：前端 build 出静态文件 → 后端一把伺服页面+接口（同源，无 CORS）
# 两个平台通用：Railway / Render 都认这个文件（Build → Deploy 全自动）

# ---------- 阶段 1：Node 构建前端 ----------
FROM node:22-slim AS frontend-build
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci                      # 有 lock 文件：精确复现依赖，平台构建慢不了
COPY frontend/ ./
RUN npm run build               # 产出 dist/

# ---------- 阶段 2：Python 运行时 ----------
FROM python:3.11-slim
WORKDIR /app
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./
COPY --from=frontend-build /build/dist ./frontend/dist   # 前端产物搬进来

# 数据落盘目录（Railway 挂 Volume 时把持久卷指到 /app/data）
# 本地 data/ 不进镜像不进 git——线上数据从线上重新长，不是从你 Mac 搬家
ENV PROOFPATH_DATA_DIR=/app/data
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
