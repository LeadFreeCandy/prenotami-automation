#!/usr/bin/env python3
"""
Simple test script for desktop-notifier
"""

import asyncio
from desktop_notifier import DesktopNotifier, DEFAULT_SOUND

async def test_notifications():
    """Test desktop notifications"""
    notifier = DesktopNotifier()
    
    print("Testing desktop notifications...")
    
    # Test 1: Basic notification
    print("Sending basic notification...")
    await notifier.send(
        title="Test Notification",
        message="This is a basic test notification from the visa monitor script.",
        sound=DEFAULT_SOUND,
    )
    
    await asyncio.sleep(2)
    
    # Test 2: Booking page notification
    print("Sending booking page notification...")
    await notifier.send(
        title="Booking Page Reached",
        message="Successfully reached booking page - starting autofill!",
    )
    
    await asyncio.sleep(2)
    
    # Test 3: Success notification
    print("Sending success notification...")
    await notifier.send(
        title="Visa Monitor SUCCESS",
        message="Schengen visa appointments available!",
    )
    
    print("All notifications sent!")

if __name__ == "__main__":
    asyncio.run(test_notifications())
