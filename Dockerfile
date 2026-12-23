FROM python:3.12-slim

RUN apt-get update && apt-get install -y ffmpeg curl unzip fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

# Deno (yt-dlp-এর YouTube JavaScript runtime)
RUN curl -fsSL https://deno.land/install.sh | sh
ENV DENO_INSTALL=/root/.deno
ENV PATH="/root/.deno/bin:${PATH}"

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

CMD ["python", "main.py"]
