FROM python:3.11-slim AS builder
WORKDIR /app

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends gcc python3-dev

COPY requirements.txt .
RUN pip install --user --no-cache-dir -r requirements.txt

# Final image: minimal runtime
FROM python:3.11-slim AS runner

# Install curl for the health check
RUN apt-get update && apt-get install -y --no-install-recommends curl && \
    rm -rf /var/lib/apt/lists/*
    
# Create non-root user
RUN groupadd -g 999 appuser && \
    useradd -r -u 999 -g appuser appuser
WORKDIR /app

COPY --from=builder /root/.local /home/appuser/.local
COPY . .

# Ensure the non-root user owns the app directory
RUN chown -R appuser:appuser /app
USER appuser

# Add local bin to path to find uvicorn/mcp
ENV PATH=/home/appuser/.local/bin:$PATH
ENV PYTHONUNBUFFERED=1

EXPOSE 8000

CMD ["python", "main.py"]
