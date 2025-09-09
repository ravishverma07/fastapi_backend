# Use Python 3.11 slim image
FROM python:3.11-slim as builder

# Install build dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Install Poetry
RUN pip install poetry

# Set working directory
WORKDIR /app

# Copy dependency files
COPY pyproject.toml poetry.lock ./

# Configure Poetry
RUN poetry config virtualenvs.create false

# Install dependencies
RUN poetry install --only=main --no-root

# Production stage
FROM python:3.11-slim

# Install runtime dependencies
RUN apt-get update && apt-get install -y \
    libpq5 \
    curl \
    && rm -rf /var/lib/apt/lists/* && apt-get clean

# Create non-root user
RUN groupadd -r appuser && useradd -r -g appuser appuser

# Set working directory
WORKDIR /app

# Copy installed packages from builder
COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# Copy application code
COPY src/ ./src/

# Create logs directory and set permissions
RUN mkdir -p /app/logs && chown -R appuser:appuser /app

# Set Python path
ENV PYTHONPATH="/app/src"

# Switch to non-root user
USER appuser

# Create startup script
RUN echo '#!/bin/bash\n\
echo "Running database migrations..."\n\
cd /app/src\n\
alembic upgrade head\n\
if [ $? -eq 0 ]; then\n\
    echo "Migrations completed successfully"\n\
    echo "Starting application..."\n\
    uvicorn main:app --host 0.0.0.0 --port 8000\n\
else\n\
    echo "Migration failed!"\n\
    exit 1\n\
fi' > /app/start.sh && chmod +x /app/start.sh

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8000/health

# Start with migrations
CMD ["/app/start.sh"]
