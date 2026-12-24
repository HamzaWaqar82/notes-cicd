"""Selenium tests for the deployed Student Notes application."""
import uuid

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


def note_xpath(title):
    return f"//article[contains(@class, 'note')][h3[text()='{title}']]"


def add_note(driver, title, body):
    driver.find_element(By.ID, "title").send_keys(title)
    driver.find_element(By.ID, "body").send_keys(body)
    driver.find_element(By.ID, "save").click()
    WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.XPATH, note_xpath(title)))
    )


def delete_note(driver, title):
    note = driver.find_element(By.XPATH, note_xpath(title))
    note.find_element(By.TAG_NAME, "button").click()
    WebDriverWait(driver, 10).until(
        EC.invisibility_of_element_located((By.XPATH, note_xpath(title)))
    )


def test_home_page_loads(driver, base_url):
    """The page opens with its heading and the form for a new note."""
    driver.get(base_url)
    assert driver.title == "Student Notes"
    assert driver.find_element(By.TAG_NAME, "h1").text == "Student Notes"
    assert driver.find_element(By.ID, "title").is_displayed()
    assert driver.find_element(By.ID, "body").is_displayed()


def test_note_is_saved_in_database(driver, base_url):
    """A new note is still there after the page is loaded again."""
    title = f"Selenium {uuid.uuid4().hex[:8]}"
    driver.get(base_url)
    add_note(driver, title, "Written by an automated test")
    try:
        driver.get(base_url)
        note = driver.find_element(By.XPATH, note_xpath(title))
        assert "Written by an automated test" in note.text
    finally:
        delete_note(driver, title)


def test_note_can_be_deleted(driver, base_url):
    """A deleted note is gone after the page is loaded again."""
    title = f"Selenium {uuid.uuid4().hex[:8]}"
    driver.get(base_url)
    add_note(driver, title, "This note will be deleted")
    delete_note(driver, title)
    driver.get(base_url)
    assert not driver.find_elements(By.XPATH, note_xpath(title))


def test_empty_note_is_not_saved(driver, base_url):
    """Pressing Save on an empty form does not add a note."""
    driver.get(base_url)
    before = driver.find_element(By.ID, "count").text
    driver.find_element(By.ID, "save").click()
    driver.get(base_url)
    assert driver.find_element(By.ID, "count").text == before
