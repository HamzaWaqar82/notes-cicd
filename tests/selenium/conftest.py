"""Shared set-up: starts one headless browser for each test."""
import os

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.service import Service


@pytest.fixture
def base_url():
    return os.environ.get("BASE_URL", "http://notes-web:5000")


@pytest.fixture
def driver():
    options = webdriver.ChromeOptions()
    options.binary_location = "/usr/bin/chromium"
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1280,900")
    browser = webdriver.Chrome(
        service=Service("/usr/bin/chromedriver"), options=options
    )
    browser.set_page_load_timeout(30)
    yield browser
    browser.quit()
