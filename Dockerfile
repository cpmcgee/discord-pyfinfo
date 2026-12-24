FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    FLASK_APP=app.py \
    FLASK_ENV=production

WORKDIR /app

# Install dependencies first (better layer caching)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the code
COPY . .

# Optional non-root user
RUN useradd --create-home --shell /usr/sbin/nologin botuser && \
    chown -R botuser:botuser /app
USER botuser

EXPOSE 5000

# Flask must bind to 0.0.0.0 inside the container
CMD ["flask", "run", "--host=0.0.0.0", "--port=5000"]