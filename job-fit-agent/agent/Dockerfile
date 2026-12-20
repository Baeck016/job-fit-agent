FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
# Default question; override with: docker compose run agent python agent.py "your question"
CMD ["python", "agent.py"]
