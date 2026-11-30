# 빌드는 minwon-pingpong 폴더에서: docker build -f src/Dockerfile -t minwon .
FROM python:3.12-slim
WORKDIR /app
COPY reference/engine.py reference/
COPY src/server.py src/service.py src/render.py src/basis.json src/ui.html src/
USER nobody
ENV HOST=0.0.0.0 PORT=8000 PYTHONDONTWRITEBYTECODE=1 PYTHONIOENCODING=utf-8
EXPOSE 8000
CMD ["python", "src/server.py"]
