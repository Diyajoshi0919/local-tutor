# Step 1: build the website into plain files
FROM node:22-slim AS website
WORKDIR /site
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend .
RUN npm run build

# Step 2: the backend, which also serves those files
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY ai ai
COPY backend backend
COPY --from=website /site/dist frontend/dist
CMD ["uvicorn", "backend.website:site", "--host", "0.0.0.0", "--port", "8000"]
