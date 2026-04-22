# Use Python 3.12 for better compatibility with your local dev
FROM python:3.12-slim

# Set working directory
WORKDIR /app

# NEW: Install system packages required for PostgreSQL & build tools
RUN apt-get update && apt-get install -y \
    libpq-dev \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first (improves build speed via caching)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of your backend code
COPY . .

# Expose the port FastAPI runs on
EXPOSE 8000

# Start the application
# Note: In production, we usually remove --reload, but for your project demo, it's fine!
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]