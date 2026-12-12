FROM python:3.13-slim

# Set working directory
WORKDIR /app

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Copy dependency files
COPY pyproject.toml uv.lock ./

# Install dependencies without installing the project
RUN uv sync --frozen --no-dev --no-install-project

# Copy application code
COPY . .

# Expose FastAPI port
EXPOSE 10000

# Start FastAPI
CMD ["sh", "-c", "uv run --no-sync uvicorn app.main:app --app-dir src --host 0.0.0.0 --port ${PORT:-10000}"]