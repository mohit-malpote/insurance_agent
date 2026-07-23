# Multi-stage Python 3.11 container configuration
FROM python:3.11-slim

# Prevent Python from writing .pyc files and enable unbuffered output
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Install system dependencies (curl, git) with retries
RUN apt-get update || true && \
    apt-get install -y --no-install-recommends git curl || true && \
    rm -rf /var/lib/apt/lists/*

# Copy dependencies manifest
COPY requirements.txt /app/requirements.txt

# Install Python packages
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy source code and files
COPY . /app

# Expose Streamlit default port
EXPOSE 8501

# Run Streamlit application
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
