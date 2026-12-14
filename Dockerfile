FROM python:3.12-slim

WORKDIR /app

COPY lesson-02/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY lesson-02/app.py .

USER 10001:10001
EXPOSE 5555

CMD ["python", "-m", "uvicorn", "app:app", "--host", "0.0.0.0", "--port", "5555"]
