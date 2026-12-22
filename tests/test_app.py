#!/usr/bin/env python3
"""
DevOps for Cloud Computing (CSC418) - Final-Term Lab, Section D
Selenium automated tests for the MERN task app.

Usage:
  BASE_URL=http://localhost       python3 tests/test_app.py   # Docker Compose (default)
  BASE_URL=http://localhost:8080  python3 tests/test_app.py   # Kubernetes (Docker Desktop)
  HEADLESS=0 python3 tests/test_app.py                        # watch the browser
"""

import json
import os
import sys
import time

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

BASE_URL = os.environ.get("BASE_URL", "http://localhost").rstrip("/")
HEADLESS = os.environ.get("HEADLESS", "1") != "0"
TIMEOUT = 15

# Unique per run so the test never matches records left by earlier runs
TASK_TITLE = "Selenium Final-Term Task {}".format(int(time.time()))


def make_driver():
    opts = Options()
    if HEADLESS:
        opts.add_argument("--headless=new")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--window-size=1366,900")
    # Selenium 4.6+ downloads the matching chromedriver itself (Selenium Manager)
    return webdriver.Chrome(options=opts)


def read_json(driver, path):
    """Open an API URL in the browser and parse the JSON it renders."""
    driver.get(BASE_URL + path)
    return json.loads(driver.find_element(By.TAG_NAME, "body").text)


def task_count(driver):
    # Badge text looks like "Total: 3"
    return int(driver.find_element(By.ID, "task-count").text.split(":")[1])


# ---------------------------------------------------------------- tests

def test_homepage_loads(driver, wait):
    """TC1: Homepage loads, title and main sections render."""
    driver.get(BASE_URL)
    assert "DevOps" in driver.title, "Unexpected title: " + driver.title
    header = wait.until(EC.visibility_of_element_located((By.ID, "page-header")))
    assert "DevOps" in header.text, "Unexpected header: " + header.text
    for elem_id in ("system-diagnostics", "task-title-input", "submit-btn", "task-count"):
        assert driver.find_element(By.ID, elem_id).is_displayed(), elem_id + " not visible"


def test_add_task_form(driver, wait):
    """TC2: Filling the form and clicking Submit adds a task to the list."""
    driver.get(BASE_URL)
    # Wait until the initial list load has finished before reading the count
    wait.until(EC.invisibility_of_element_located((By.CLASS_NAME, "loading-text")))
    before = task_count(driver)

    driver.find_element(By.ID, "task-title-input").send_keys(TASK_TITLE)
    driver.find_element(By.ID, "task-desc-input").send_keys("Added by Selenium (Section D)")
    driver.find_element(By.ID, "submit-btn").click()

    card_xpath = "//div[contains(@class,'task-card')][.//h3[text()='{}']]".format(TASK_TITLE)
    wait.until(EC.visibility_of_element_located((By.XPATH, card_xpath)))
    wait.until(lambda d: task_count(d) == before + 1)
    assert driver.find_element(By.ID, "task-title-input").get_attribute("value") == "", \
        "Form was not cleared after submit"


def test_backend_api(driver, wait):
    """TC3: Frontend proxy reaches the backend API and the database."""
    health = read_json(driver, "/api/health")
    assert health["status"] == "UP", "Backend status: {}".format(health)
    assert health["database"] == "CONNECTED", "Database status: {}".format(health)

    items = read_json(driver, "/api/items")
    assert any(i["title"] == TASK_TITLE for i in items), "Task from TC2 not returned by /api/items"

    # The UI badges show the same live status
    driver.get(BASE_URL)
    wait.until(EC.text_to_be_present_in_element((By.ID, "backend-status"), "UP"))
    wait.until(EC.text_to_be_present_in_element((By.ID, "db-status"), "CONNECTED"))


def test_delete_task_button(driver, wait):
    """TC4: The Delete button removes the task from the UI and the database."""
    driver.get(BASE_URL)
    card_xpath = "//div[contains(@class,'task-card')][.//h3[text()='{}']]".format(TASK_TITLE)
    card = wait.until(EC.visibility_of_element_located((By.XPATH, card_xpath)))
    card.find_element(By.CLASS_NAME, "btn-delete").click()
    wait.until(EC.staleness_of(card))

    items = read_json(driver, "/api/items")
    assert not any(i["title"] == TASK_TITLE for i in items), "Task still in database after delete"


TESTS = [test_homepage_loads, test_add_task_form, test_backend_api, test_delete_task_button]


def main():
    print("=" * 64)
    print("CSC418 Final-Term | Selenium Test Suite")
    print("BASE_URL: {}   headless: {}".format(BASE_URL, HEADLESS))
    print("=" * 64)

    driver = make_driver()
    wait = WebDriverWait(driver, TIMEOUT)
    failed = 0
    try:
        for test in TESTS:
            name = test.__doc__.split(":")[0] + " " + test.__name__
            try:
                test(driver, wait)
                print("[PASS] {} - {}".format(name, test.__doc__.split(": ", 1)[1]))
            except Exception as e:
                failed += 1
                msg = str(e).strip().splitlines()[0] if str(e).strip() else type(e).__name__
                print("[FAIL] {} - {}".format(name, msg))
                driver.save_screenshot("failure_{}.png".format(test.__name__))
    finally:
        driver.quit()

    print("-" * 64)
    print("RESULT: {} passed, {} failed, {} total".format(len(TESTS) - failed, failed, len(TESTS)))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
