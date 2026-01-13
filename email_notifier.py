"""
Notification module for Nepal Passport Bot
Uses ntfy.sh for push notifications (free, no signup required)
"""

import requests
from datetime import datetime
import winsound  # For Windows alert sound


def send_push_notification(topic, slot_info):
    """
    Send push notification via ntfy.sh
    
    To receive notifications:
    1. Install ntfy app on your phone (Android/iOS)
    2. Subscribe to your topic: nepal-passport-{your-name}
    Or visit: https://ntfy.sh/{topic} in browser
    
    Args:
        topic: Your unique ntfy topic name
        slot_info: Dictionary with slot details
    
    Returns:
        bool: True if sent successfully
    """
    ntfy_url = f"https://ntfy.sh/{topic}"
    
    available_times = ", ".join(slot_info.get("times", []))
    location = slot_info.get("location", "Unknown")
    date = slot_info.get("date", "Unknown")
    
    # Use ASCII-safe title (no emojis in headers)
    title = f"PASSPORT SLOT: {location}"
    message = f"Date: {date}\nTimes: {available_times}\n\nBook now: emrtds.nepalpassport.gov.np"
    
    try:
        response = requests.post(
            ntfy_url, 
            data=message,
            headers={
                "Title": title,
                "Priority": "urgent",
                "Tags": "rotating_light,passport"  # ntfy converts this to emoji
            },
            timeout=10
        )
        
        if response.status_code == 200:
            print(f"   ✅ Push notification sent to ntfy.sh/{topic}")
            return True
        else:
            print(f"   ❌ ntfy.sh error: {response.status_code} - {response.text}")
            return False
            
    except Exception as e:
        print(f"   ❌ Push notification failed: {e}")
        return False


def send_email_notification(to_email, slot_info):
    """
    Send email notification via FormSubmit.co (HTML form submission)
    Note: Requires email confirmation on first use.
    
    Args:
        to_email: Recipient email
        slot_info: Slot details dict
    
    Returns:
        bool: True if sent
    """
    formsubmit_url = f"https://formsubmit.co/{to_email}"
    
    available_times = ", ".join(slot_info.get("times", []))
    location = slot_info.get("location", "Unknown")
    date = slot_info.get("date", "Unknown")
    
    data = {
        "name": "Nepal Passport Bot",
        "email": "bot@passport.local",
        "message": f"SLOT AVAILABLE!\n\nLocation: {location}\nDate: {date}\nTimes: {available_times}\n\nBook: https://emrtds.nepalpassport.gov.np/",
        "_subject": f"🚨 Passport Slot Available - {location} - {date}",
        "_captcha": "false",
        "_template": "box"
    }
    
    try:
        response = requests.post(formsubmit_url, data=data, timeout=30)
        if response.status_code == 200:
            print(f"✅ Email sent to {to_email}")
            return True
        return False
    except Exception as e:
        print(f"❌ Email failed: {e}")
        return False


def play_alert_sound():
    """Play Windows alert sound."""
    try:
        # Play system alert sound 3 times
        for _ in range(3):
            winsound.Beep(1000, 500)  # 1000 Hz for 500ms
            winsound.Beep(1500, 500)  # 1500 Hz for 500ms
    except Exception:
        pass


def send_notification(slot_info, email=None, ntfy_topic=None):
    """
    Send notification through all available channels.
    
    Args:
        slot_info: Slot details
        email: Optional email for FormSubmit
        ntfy_topic: Optional ntfy.sh topic for push notifications
    
    Returns:
        bool: True if at least one notification sent
    """
    success = False
    
    # Always play alert sound
    play_alert_sound()
    
    # Try ntfy.sh push notification
    if ntfy_topic:
        if send_push_notification(ntfy_topic, slot_info):
            success = True
    
    # Try email
    if email:
        if send_email_notification(email, slot_info):
            success = True
    
    return success


if __name__ == "__main__":
    # Test notification
    test_slot = {
        "location": "Makawanpur (TEST)",
        "date": datetime.now().strftime("%d %B %Y"),
        "times": ["10:00", "10:30", "11:00"]
    }
    
    print("Testing notifications...")
    
    # Test ntfy (subscribe to this topic on your phone!)
    send_push_notification("nepal-passport-rajan", test_slot)
    
    # Test sound
    play_alert_sound()
    
    print("Done!")
