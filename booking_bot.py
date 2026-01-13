"""
Nepal Passport Appointment Bot
Monitors appointment availability and sends email notifications when slots open up.
"""

import os
import time
import json
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    NoSuchElementException, 
    TimeoutException, 
    StaleElementReferenceException,
    ElementClickInterceptedException
)
from selenium.webdriver.common.action_chains import ActionChains
from webdriver_manager.chrome import ChromeDriverManager
from email_notifier import send_notification, play_alert_sound


def load_config():
    """Load configuration settings from config.json."""
    try:
        with open("config.json", "r") as config_file:
            return json.load(config_file)
    except Exception as e:
        print(f"❌ Error loading configuration file: {e}")
        return None


def setup_driver(headless=False):
    """Set up the Selenium WebDriver."""
    service = webdriver.chrome.service.Service(ChromeDriverManager().install())
    options = webdriver.ChromeOptions()
    
    # Anti-detection options
    options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option('useAutomationExtension', False)
    
    if headless:
        options.add_argument("--headless=new")
        options.add_argument("--window-size=1920,1080")
    
    driver = webdriver.Chrome(service=service, options=options)
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    
    return driver


def wait_and_click(driver, selector, by=By.XPATH, timeout=15):
    """Wait for element to be clickable and click it."""
    try:
        element = WebDriverWait(driver, timeout).until(
            EC.element_to_be_clickable((by, selector))
        )
        time.sleep(0.5)  # Small delay for stability
        element.click()
        return True
    except (TimeoutException, ElementClickInterceptedException) as e:
        print(f"⚠️ Could not click element {selector}: {e}")
        return False


def wait_for_element(driver, selector, by=By.XPATH, timeout=15):
    """Wait for element to be present."""
    try:
        return WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located((by, selector))
        )
    except TimeoutException:
        return None


def select_mat_dropdown(driver, dropdown_id, option_text, timeout=10):
    """Select an option from Angular Material dropdown."""
    try:
        # Click the dropdown to open it
        dropdown = WebDriverWait(driver, timeout).until(
            EC.element_to_be_clickable((By.ID, dropdown_id))
        )
        dropdown.click()
        time.sleep(0.5)
        
        # Wait for overlay options to appear and click the option
        option_xpath = f"//mat-option//span[contains(text(),'{option_text}')]"
        option = WebDriverWait(driver, timeout).until(
            EC.element_to_be_clickable((By.XPATH, option_xpath))
        )
        option.click()
        time.sleep(0.5)
        return True
        
    except Exception as e:
        print(f"⚠️ Could not select {option_text} from dropdown {dropdown_id}: {e}")
        return False


def navigate_to_appointment_page(driver, config):
    """Navigate through the full flow to reach appointment page."""
    base_url = config["base_url"]
    passport_type = config["passport_type"]
    
    print(f"\n🌐 Navigating to {base_url}")
    driver.get(base_url)
    time.sleep(2)
    
    # Step 1: Click "First Issuance"
    print("📋 Clicking 'First Issuance'...")
    first_issuance_xpath = "//h3[contains(text(),'First Issuance')]/ancestor::div[contains(@class,'iups-service-box')]"
    if not wait_and_click(driver, first_issuance_xpath):
        print("❌ Failed to click First Issuance")
        return False
    time.sleep(2)
    
    # Step 2: Select passport type (Ordinary 34 pages = PP)
    print(f"📄 Selecting passport type: {passport_type}")
    passport_radio = wait_for_element(driver, passport_type, By.ID, timeout=10)
    if passport_radio:
        driver.execute_script("arguments[0].click();", passport_radio)
        time.sleep(0.5)
    else:
        print("❌ Failed to find passport type radio button")
        return False
    
    # Step 3: Click "Proceed"
    print("➡️ Clicking 'Proceed'...")
    proceed_xpath = "//a[contains(@class,'btn-primary') and contains(text(),'Proceed')]"
    if not wait_and_click(driver, proceed_xpath):
        print("❌ Failed to click Proceed")
        return False
    time.sleep(1)
    
    # Step 4: Click "I agree" in popup
    print("✅ Clicking 'I agree' in consent popup...")
    agree_xpath = "//a[contains(text(),'I agree')]"
    if not wait_and_click(driver, agree_xpath, timeout=10):
        print("❌ Failed to click I agree")
        return False
    time.sleep(2)
    
    # Verify we're on appointment page
    if "/appointment" in driver.current_url:
        print("✅ Successfully reached appointment page!")
        return True
    else:
        print(f"⚠️ Current URL: {driver.current_url}")
        return True  # Continue anyway


def select_location(driver, config):
    """Select the appointment location from dropdowns."""
    location = config["location"]
    
    print(f"\n📍 Setting location to: {location['district']}, {location['province']}")
    
    # Wait for page to load
    time.sleep(2)
    
    # Province dropdown (mat-select-2)
    if location.get("province"):
        print(f"  Selecting Province: {location['province']}")
        select_mat_dropdown(driver, "mat-select-2", location["province"])
        time.sleep(1)
    
    # District dropdown (mat-select-3)
    if location.get("district"):
        print(f"  Selecting District: {location['district']}")
        select_mat_dropdown(driver, "mat-select-3", location["district"])
        time.sleep(1)
    
    # Location dropdown (mat-select-1)
    if location.get("location"):
        print(f"  Selecting Location: {location['location']}")
        select_mat_dropdown(driver, "mat-select-1", location["location"])
        time.sleep(1)
    
    print("✅ Location selection complete")
    return True


def check_for_available_slots(driver):
    """
    Check if appointment slots are available.
    
    Returns:
        dict or None: Slot info if available, None if no slots
    """
    try:
        # Check for "no slots" message
        no_slots_elements = driver.find_elements(By.CSS_SELECTOR, "p.unavalable-date")
        for elem in no_slots_elements:
            if "no available slots" in elem.text.lower():
                return None
        
        # Check for time slot chips
        time_chips = driver.find_elements(By.CSS_SELECTOR, "mat-chip.normal-am")
        
        if time_chips and len(time_chips) > 0:
            available_times = []
            for chip in time_chips:
                try:
                    time_text = chip.text.strip()
                    if time_text:
                        available_times.append(time_text)
                except StaleElementReferenceException:
                    continue
            
            if available_times:
                # Get selected date
                selected_date = "Unknown"
                try:
                    active_date = driver.find_element(By.CSS_SELECTOR, "td.ui-datepicker-current-day a.ui-state-active")
                    day = active_date.text.strip()
                    month_elem = driver.find_element(By.CSS_SELECTOR, "span.ui-datepicker-month")
                    year_elem = driver.find_element(By.CSS_SELECTOR, "span.ui-datepicker-year")
                    selected_date = f"{day} {month_elem.text} {year_elem.text}"
                except:
                    pass
                
                return {
                    "times": available_times,
                    "date": selected_date,
                    "location": driver.find_element(By.CSS_SELECTOR, "#mat-select-1 .mat-select-value-text span").text
                }
        
        return None
        
    except Exception as e:
        print(f"⚠️ Error checking slots: {e}")
        return None


def click_available_date(driver):
    """Click on an available date in the calendar."""
    try:
        # Find clickable date links (not disabled)
        available_dates = driver.find_elements(
            By.CSS_SELECTOR, 
            "td:not(.ui-datepicker-other-month):not(.ui-state-disabled) a.ui-state-default"
        )
        
        for date_elem in available_dates:
            try:
                # Skip if already selected
                if "ui-state-active" in date_elem.get_attribute("class"):
                    continue
                    
                date_elem.click()
                time.sleep(1)
                return True
            except (StaleElementReferenceException, ElementClickInterceptedException):
                continue
        
        return False
        
    except Exception as e:
        print(f"⚠️ Error clicking date: {e}")
        return False


def navigate_calendar_month(driver, direction="next"):
    """Navigate to next or previous month in calendar."""
    try:
        if direction == "next":
            nav_selector = "a.ui-datepicker-next"
        else:
            nav_selector = "a.ui-datepicker-prev"
        
        nav_button = driver.find_element(By.CSS_SELECTOR, nav_selector)
        nav_button.click()
        time.sleep(1)
        return True
        
    except Exception as e:
        print(f"⚠️ Could not navigate calendar: {e}")
        return False


def check_session_timeout(driver):
    """
    Check if session timeout popup has appeared.
    If detected, clicks Close button to dismiss it.
    """
    try:
        # Look for the specific timeout dialog
        # <app-error-dialog> with text "Your session has timed out"
        timeout_dialog = driver.find_elements(By.CSS_SELECTOR, "app-error-dialog")
        
        if timeout_dialog:
            # Check if it contains the timeout message
            dialog_text = timeout_dialog[0].text.lower()
            if "session has timed out" in dialog_text or "session timed out" in dialog_text:
                print("\n⏰ Session timeout popup detected!")
                
                # Try to click the Close button
                try:
                    close_button = driver.find_element(By.ID, "landing-button-2")
                    close_button.click()
                    time.sleep(1)
                    print("   Clicked Close button.")
                except:
                    pass
                
                return True
        
        # Also check for overlay backdrop (indicates a modal is open)
        overlay = driver.find_elements(By.CSS_SELECTOR, ".cdk-overlay-backdrop-showing")
        if overlay:
            # Check page source for timeout text
            if "session has timed out" in driver.page_source.lower():
                return True
        
        # Check if redirected back to home page unexpectedly
        current_url = driver.current_url.rstrip('/')
        if current_url == "https://emrtds.nepalpassport.gov.np":
            print("\n⚠️ Redirected to home page - session likely expired")
            return True
            
        return False
        
    except Exception as e:
        print(f"⚠️ Error checking session: {e}")
        return False


def monitor_slots(driver, config):
    """
    Continuously monitor for available slots.
    Stays on appointment page without refreshing.
    """
    check_interval = config.get("check_interval_seconds", 5)
    notification_email = config.get("notification_email")
    ntfy_topic = config.get("ntfy_topic")
    check_count = 0
    last_notification_time = 0
    notification_cooldown = 300  # 5 minutes between notifications
    
    print(f"\n🔍 Starting slot monitoring (checking every {check_interval}s)...")
    if ntfy_topic:
        print(f"📱 Push notifications: ntfy.sh/{ntfy_topic}")
    if notification_email:
        print(f"📧 Email notifications: {notification_email}")
    print("=" * 50)
    
    while True:
        check_count += 1
        current_time = datetime.now().strftime("%H:%M:%S")
        
        try:
            # Check for session timeout
            if check_session_timeout(driver):
                print(f"\n⏰ [{current_time}] Session timeout detected! Restarting...")
                return "restart"
            
            # Check for slots
            slot_info = check_for_available_slots(driver)
            
            if slot_info:
                print(f"\n🎉 [{current_time}] SLOTS AVAILABLE!")
                print(f"   📅 Date: {slot_info['date']}")
                print(f"   ⏰ Times: {', '.join(slot_info['times'])}")
                print(f"   📍 Location: {slot_info['location']}")
                
                # Send notification (with cooldown)
                current_timestamp = time.time()
                if current_timestamp - last_notification_time > notification_cooldown:
                    if send_notification(slot_info, email=notification_email, ntfy_topic=ntfy_topic):
                        last_notification_time = current_timestamp
                        print("   🔔 Notification sent!")
                    else:
                        print("   ⚠️ Failed to send notification")
                else:
                    remaining = int(notification_cooldown - (current_timestamp - last_notification_time))
                    print(f"   🔔 Notification cooldown: {remaining}s remaining")
            else:
                print(f"[{current_time}] Check #{check_count}: No slots available", end="\r")
            
            # Try clicking different dates to refresh slot data
            if check_count % 5 == 0:
                click_available_date(driver)
            
            # Navigate to next month periodically
            if check_count % 20 == 0:
                print(f"\n📅 [{current_time}] Checking next month...")
                navigate_calendar_month(driver, "next")
                time.sleep(2)
                navigate_calendar_month(driver, "prev")  # Go back
            
            time.sleep(check_interval)
            
        except Exception as e:
            print(f"\n⚠️ [{current_time}] Error during monitoring: {e}")
            time.sleep(check_interval)


def main():
    """Main entry point for the bot."""
    print("=" * 50)
    print("🇳🇵 Nepal Passport Appointment Bot")
    print("=" * 50)
    
    config = load_config()
    if not config:
        print("❌ Failed to load configuration. Exiting.")
        return
    
    print(f"📧 Email notifications: {config['notification_email']}")
    print(f"📍 Location: {config['location']['district']}, {config['location']['province']}")
    
    while True:  # Main restart loop
        driver = None
        try:
            print("\n🚀 Starting browser...")
            driver = setup_driver(headless=config.get("headless", False))
            
            # Navigate to appointment page
            if not navigate_to_appointment_page(driver, config):
                print("❌ Failed to navigate to appointment page. Retrying in 30s...")
                time.sleep(30)
                continue
            
            # Select location
            select_location(driver, config)
            
            # Start monitoring
            result = monitor_slots(driver, config)
            
            if result == "restart":
                print("\n🔄 Restarting session...")
                time.sleep(5)
                continue
                
        except KeyboardInterrupt:
            print("\n\n👋 Bot stopped by user.")
            break
            
        except Exception as e:
            print(f"\n❌ Unexpected error: {e}")
            print("🔄 Restarting in 30 seconds...")
            time.sleep(30)
            
        finally:
            if driver:
                try:
                    driver.quit()
                except:
                    pass


if __name__ == "__main__":
    main()
