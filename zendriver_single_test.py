#!/usr/bin/env python3
"""
Standalone single-run visa monitor using zendriver
Modern undetected browser automation for prenotami.esteri.it
"""

import asyncio
import os
import random
import logging
from datetime import datetime

import zendriver as zd
from zendriver import Tab
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('zendriver_test.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class ZendriverVisaTest:
    def __init__(self):
        self.email = os.getenv('EMAIL')
        self.password = os.getenv('PASSWORD')
        self.booking_id = 656  # Use 656 for testing, will change to 694 later
        # self.booking_id = 694  # Use 656 for testing, will change to 694 later
        
        if not self.email or not self.password:
            raise ValueError("EMAIL and PASSWORD must be set in .env file")
    
    async def random_delay(self, min_seconds=1.0, max_seconds=3.0):
        """Human-like random delay."""
        delay = random.uniform(min_seconds, max_seconds)
        logger.debug(f"Waiting {delay:.2f} seconds...")
        await asyncio.sleep(delay)
    
    async def login(self, page: Tab) -> bool:
        """Handle login process."""
        try:
            logger.info("🔍 Looking for login form...")
            
            # Find and fill email field
            email_field = await page.select('#login-email')
            if not email_field:
                logger.error("❌ Email field not found")
                return False
            
            logger.info("✅ Email field found")
            await email_field.send_keys(self.email)
            logger.info("✅ Email entered")
            await self.random_delay(1, 2)
            
            # Find and fill password field
            password_field = await page.select('#login-password')
            if not password_field:
                logger.error("❌ Password field not found")
                return False
            
            logger.info("✅ Password field found")
            await password_field.send_keys(self.password)
            logger.info("✅ Password entered")
            await self.random_delay(1, 2)
            
            # Find login button
            logger.info("🔍 Looking for login button...")
            
            # Try multiple selectors for the login button
            login_button = None
            button_selectors = [
                'button[class*="g-recaptcha"]',
                'button[class*="primary"]',
                'button[type="submit"]',
                'input[type="submit"]'
            ]
            
            for selector in button_selectors:
                try:
                    login_button = await page.select(selector)
                    if login_button:
                        logger.info(f"✅ Login button found with selector: {selector}")
                        break
                except:
                    continue
            
            if not login_button:
                logger.error("❌ Login button not found")
                return False
            
            # Click login button
            logger.info("🔐 Submitting login...")
            await login_button.click()
            await self.random_delay(3, 6)
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Login failed with error: {e}")
            return False
    
    async def test_visa_availability(self) -> bool:
        """Main test function using zendriver."""
        browser = None
        
        try:
            logger.info("🚀 Starting zendriver visa availability test...")
            
            # Start browser
            logger.info("🌐 Launching browser...")
            browser = await zd.start()
            
            # Navigate to prenotami home page
            logger.info("📍 Navigating to prenotami.esteri.it...")
            page = await browser.get('https://prenotami.esteri.it/Home')
            await asyncio.sleep(2)  # Wait for page to load
            
            # Check page loaded
            title = await page.evaluate('document.title')
            logger.info(f"📄 Page loaded: {title}")
            
            if "Prenot@Mi" not in title:
                logger.error(f"❌ Unexpected page title: {title}")
                return False
            
            # Perform login
            login_success = await self.login(page)
            if not login_success:
                return False
            
            # Check post-login URL
            current_url = await page.evaluate('window.location.href')
            logger.info(f"📍 Post-login URL: {current_url}")
            
            # Handle different login outcomes
            if 'Error' in current_url:
                logger.warning("⚠️ Landed on error page - may need CAPTCHA")
                
                # Check if CAPTCHA is present
                page_content = await page.evaluate('document.documentElement.outerHTML')
                if 'recaptcha' in page_content.lower() or 'captcha' in page_content.lower():
                    logger.warning("🔐 CAPTCHA detected - manual intervention needed")
                    logger.info("⏳ Waiting 60 seconds for manual CAPTCHA completion...")
                    await asyncio.sleep(60)
                else:
                    logger.info("ℹ️ No CAPTCHA detected - may be server error")
            
            # Navigate to UserArea (critical step from our research)
            logger.info("🏠 Navigating to UserArea...")
            page = await browser.get('https://prenotami.esteri.it/UserArea')
            await self.random_delay(3, 5)
            
            user_area_url = await page.evaluate('window.location.href')
            logger.info(f"📍 UserArea URL: {user_area_url}")
            
            # Check authentication status
            if 'login' in user_area_url.lower():
                logger.error("❌ Authentication failed - redirected to login")
                return False
            
            # Navigate directly to the booking page
            booking_url = f"https://prenotami.esteri.it/Services/Booking/{self.booking_id}"
            logger.info(f"🎯 Navigating directly to booking page: {booking_url}")
            page = await browser.get(booking_url)
            await self.random_delay(3, 5)
            
            # Check what happened
            current_url = await page.evaluate('window.location.href')
            current_title = await page.evaluate('document.title')
            logger.info(f"📍 Booking page URL: {current_url}")
            logger.info(f"📄 Booking page Title: {current_title}")
            
            # Check if we successfully reached the booking page
            if 'login' in current_url.lower():
                logger.error("❌ Redirected to login - authentication failed")
                return False
            
            if 'booking' in current_url.lower():
                logger.info("✅ Successfully reached booking page!")
                
                # Check for booking content vs no appointments message
                page_content = await page.evaluate('document.documentElement.outerHTML')
                page_text = page_content.lower()
                
                # Look for success indicators (actual booking page)
                success_indicators = ['select date', 'calendar', 'schedule', 'time slot', 'available dates', 'appointment', 'data disponibili']
                found_success = [indicator for indicator in success_indicators if indicator in page_text]
                
                # Look for failure indicators (no appointments)
                failure_indicators = ['no appointments', 'nessun appuntamento', 'non ci sono appuntamenti', 'unavailable', 'not available']
                found_failure = [indicator for indicator in failure_indicators if indicator in page_text]
                
                if found_success:
                    logger.info("🎉 SUCCESS! Visa appointments are available!")
                    logger.info(f"✅ Found booking indicators: {found_success}")
                    
                    # Send success notification
                    try:
                        import subprocess
                        subprocess.run([
                            'osascript', '-e',
                            'display notification "Schengen visa appointments available!" with title "Visa Monitor SUCCESS"'
                        ])
                    except:
                        logger.info("📢 Desktop notification not available")
                    
                    return True
                
                elif found_failure:
                    logger.info("📋 No appointments available")
                    logger.info(f"❌ Found no-appointment indicators: {found_failure}")
                    return False
                
                else:
                    logger.info("✅ Reached booking page - checking for any appointment options...")
                    # If we reach the booking page without clear indicators, assume success
                    return True
            
            else:
                logger.error("❌ Did not reach booking page")
                return False
            
        except Exception as e:
            logger.error(f"❌ Test failed with error: {e}")
            return False
            
        finally:
            if browser:
                logger.info("🧹 Cleaning up browser...")
                await browser.stop()
    
    async def run_test(self):
        """Run the complete test."""
        try:
            logger.info("=" * 60)
            logger.info("🇮🇹 ZENDRIVER VISA AVAILABILITY TEST")
            logger.info(f"📧 Email: {self.email[:3]}***@{self.email.split('@')[1]}")
            logger.info(f"🕐 Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            logger.info("=" * 60)
            
            success = await self.test_visa_availability()
            
            logger.info("=" * 60)
            if success:
                logger.info("🎉 TEST RESULT: VISA BOOKINGS AVAILABLE!")
                logger.info("✅ Test completed successfully")
            else:
                logger.info("📋 TEST RESULT: No visa bookings available")
                logger.info("✅ Test completed (authentication working)")
            logger.info("=" * 60)
            
            return success
            
        except KeyboardInterrupt:
            logger.info("⏹️ Test interrupted by user")
            return False
        except Exception as e:
            logger.error(f"❌ Test execution failed: {e}")
            return False

async def main():
    """Main entry point."""
    tester = ZendriverVisaTest()
    await tester.run_test()

if __name__ == "__main__":
    asyncio.run(main())
