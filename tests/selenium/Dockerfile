# Image holding the Selenium tests, Chromium and its driver
FROM python:3.13-slim

# Chromium and its driver come from the same source, so their versions match
# hadolint ignore=DL3008
RUN apt-get update \
    && apt-get install -y --no-install-recommends chromium chromium-driver \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /tests
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY conftest.py test_notes.py ./

# Chromium needs a writable home folder
ENV HOME=/tmp PYTHONDONTWRITEBYTECODE=1
RUN useradd --uid 10001 --no-create-home tester
USER 10001

# Write the results as JUnit XML to /reports, which the pipeline mounts
CMD ["pytest", "-v", "-p", "no:cacheprovider", "--junitxml=/reports/report.xml"]
