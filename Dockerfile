# Dependencies only: Tx-AiAssure mounts the code from the repository.
FROM python:3.12-slim
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
