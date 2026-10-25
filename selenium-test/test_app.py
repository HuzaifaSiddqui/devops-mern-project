#!/usr/bin/env python3
"""
DevOps for Cloud Computing (CSC418) - Selenium WebDriver Test Script
Task 6: Open the deployed application, interact with UI, and verify web elements.

Usage:
  python3 test_app.py [--url http://<ALB-DNS-or-EC2-IP>] [--headless]
"""

import sys
import time
import argparse
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

def run_test(app_url="http://localhost", headless=True):
    print("=" * 60)
    print("🚀 STARTING SELENIUM AUTOMATION TEST SUITE")
    print(f"Target URL: {app_url}")
    print(f"Headless Mode: {headless}")
    print("=" * 60)

    # Configure Chrome Options
    chrome_options = Options()
    if headless:
        chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--window-size=1920,1080")

    # Initialize Chrome Driver
    try:
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=chrome_options)
    except Exception as e:
        print(f"⚠️ Warning: Automated driver manager fallback to system chromedriver: {e}")
        driver = webdriver.Chrome(options=chrome_options)

    wait = WebDriverWait(driver, 15)

    try:
        # Step 1: Open Application
        print(f"\n[Step 1] Navigating to application: {app_url} ...")
        driver.get(app_url)
        time.sleep(2)

        # Step 2: Verify Page Title and Header
        print("\n[Step 2] Verifying Title & Header Elements ...")
        assert "DevOps" in driver.title, f"Unexpected page title: {driver.title}"
        print(f"  ✓ Page Title verified: '{driver.title}'")

        header_elem = wait.until(EC.visibility_of_element_located((By.ID, "page-header")))
        header_text = header_elem.text
        print(f"  ✓ Found Header Element [id='page-header']: '{header_text}'")
        assert "DevOps" in header_text, "Header does not contain expected text"

        # Step 3: Verify Backend & Database Status Badges
        print("\n[Step 3] Checking Backend & Database Connectivity ...")
        try:
            backend_badge = wait.until(EC.visibility_of_element_located((By.ID, "backend-status")))
            print(f"  ✓ Backend Status Badge: {backend_badge.text}")
            db_badge = wait.until(EC.visibility_of_element_located((By.ID, "db-status")))
            print(f"  ✓ Database Status Badge: {db_badge.text}")
        except Exception as e:
            print(f"  ⚠️ Warning while checking badges: {e}")

        # Step 4: Interact with Form Elements (Input & Submit)
        print("\n[Step 4] Interacting with Web Elements (Form Submission) ...")
        test_title = f"Selenium Test Record - {int(time.time())}"
        test_desc = "Automated verification for DevOps Cloud Lab Mid Exam."

        title_input = wait.until(EC.presence_of_element_located((By.ID, "task-title-input")))
        title_input.clear()
        title_input.send_keys(test_title)
        print(f"  ✓ Typed Task Title: '{test_title}'")

        desc_input = driver.find_element(By.ID, "task-desc-input")
        desc_input.clear()
        desc_input.send_keys(test_desc)
        print(f"  ✓ Typed Task Description: '{test_desc}'")

        submit_btn = driver.find_element(By.ID, "submit-btn")
        submit_btn.click()
        print("  ✓ Clicked Submit Button [id='submit-btn']")

        # Step 5: Verify Newly Created Element in the DOM
        print("\n[Step 5] Verifying newly created item in the DOM ...")
        # Wait until element containing test_title appears in task list
        created_item_xpath = f"//*[contains(text(), '{test_title}')]"
        verified_elem = wait.until(EC.presence_of_element_located((By.XPATH, created_item_xpath)))
        assert verified_elem is not None, "Failed to verify created item in DOM"
        print(f"  ✅ SUCCESS: Successfully verified element in DOM containing: '{test_title}'")

        # Step 6: Capture Screenshot Evidence
        screenshot_path = "selenium_test_evidence.png"
        driver.save_screenshot(screenshot_path)
        print(f"\n[Step 6] Evidence saved: '{screenshot_path}'")

        print("\n" + "=" * 60)
        print("🎉 ALL SELENIUM AUTOMATION CHECKS PASSED SUCCESSFULLY!")
        print("=" * 60)
        return True

    except Exception as err:
        print(f"\n❌ TEST FAILED: {err}", file=sys.stderr)
        driver.save_screenshot("selenium_test_failure.png")
        return False

    finally:
        driver.quit()
        print("\n[Cleanup] Browser session closed.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="DevOps Selenium Test Script")
    parser.add_argument("--url", default="http://localhost", help="Application URL (ALB DNS or EC2 IP)")
    parser.add_argument("--headless", action="store_true", default=True, help="Run browser in headless mode")
    parser.add_argument("--no-headless", dest="headless", action="store_false", help="Run browser in visible mode")
    args = parser.parse_args()

    success = run_test(app_url=args.url, headless=args.headless)
    sys.exit(0 if success else 1)

