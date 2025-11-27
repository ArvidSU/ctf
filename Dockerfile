FROM python:3.12-slim

# Create app directory
WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Create the initial time file at build time
RUN echo "00:00:00" > current_time.txt

COPY src/ /app/

EXPOSE 8000

CMD ["python", "app.py"]