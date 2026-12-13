# Use official Python image (slim variant to keep size small)
FROM python:3.13-slim
LABEL app=job-notifier

# Set working directory inside container
WORKDIR /app

# Copy requirements and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Install Chromium and its system libraries (libatomic1 needed by Playwright's Node)
RUN apt-get update && apt-get install -y --no-install-recommends libatomic1 \
    && python -m playwright install --with-deps chromium \
    && rm -rf /var/lib/apt/lists/*

# Copy the rest of your application code
COPY . .

# FastAPI port
EXPOSE 8000

# Default command to run your main script
CMD ["python", "-m", "main"]
