# Image of the Student Notes web application
FROM python:3.13-slim

WORKDIR /app

# Install libraries first, so Docker can reuse this layer when only the code changes
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .
COPY templates/ templates/

# Run as an ordinary user instead of root
RUN useradd --uid 10001 --no-create-home notes
USER 10001
RUN cd /tmp

# Show log messages straight away
ENV PYTHONUNBUFFERED=1
EXPOSE 5000
CMD ["python", "app.py"]
