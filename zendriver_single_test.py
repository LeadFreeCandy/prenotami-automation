#!/usr/bin/env python3
"""
Standalone single-run visa monitor using zendriver
Modern undetected browser automation for prenotami.esteri.it
"""

import asyncio
import os
import random
import logging
import shutil
import sys
from datetime import datetime

import zendriver as zd
from zendriver import Tab
from dotenv import load_dotenv
from desktop_notifier import DesktopNotifier, DEFAULT_SOUND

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
        self.notifier = DesktopNotifier()
        
        # Load form data from environment (only fields from image)
        self.form_data = {
            "Booking Type": os.getenv('BOOKING_TYPE', 'Individual booking'),
            "Passport number": os.getenv('PASSPORT_NUMBER', ''),
            "Passport type": os.getenv('PASSPORT_TYPE', 'Ordinary'),
            "Passport-issuing authority": os.getenv('PASSPORT_AUTHORITY', ''),
            "Passport expiry date (dd/mm/yyyy)": os.getenv('PASSPORT_EXPIRY', ''),
            "Full residence address": os.getenv('RESIDENCE_ADDRESS', ''),
            "Reason for visit": os.getenv('REASON_VISIT', 'Study'),
        }
        
        if not self.email or not self.password:
            raise ValueError("EMAIL and PASSWORD must be set in .env file")
    
    async def random_delay(self, min_seconds=1.0, max_seconds=3.0):
        """Human-like random delay."""
        delay = random.uniform(min_seconds, max_seconds)
        logger.debug(f"Waiting {delay:.2f} seconds...")
        await asyncio.sleep(delay)
    
    async def type_like_human(self, element, text: str, key_delay=0.05):
        """Type text character by character with human-like timing."""
        # Clear the field using JavaScript
        await element.page.evaluate('(el) => { el.value = ""; el.focus(); }', element)
        await asyncio.sleep(0.1)
        
        # Type character by character
        for char in str(text):
            await element.send_keys(char)
            await asyncio.sleep(random.uniform(key_delay, key_delay * 2))
    
    async def get_label_text(self, page: Tab, element) -> str:
        """Get the label text associated with an element."""
        try:
            # Try to get label text using JavaScript
            label_text = await page.evaluate('''
            (element) => {
                // Try by ID
                if (element.id) {
                    const label = document.querySelector(`label[for="${element.id}"]`);
                    if (label) return label.innerText.trim();
                }
                
                // Try aria-labelledby
                const labelledby = element.getAttribute("aria-labelledby");
                if (labelledby) {
                    return labelledby.split(/\\s+/)
                        .map(id => (document.getElementById(id) || {}).innerText || "")
                        .join(" ").trim();
                }
                
                // Try aria-label
                const ariaLabel = element.getAttribute("aria-label");
                if (ariaLabel) return ariaLabel.trim();
                
                // Try closest container label
                const container = element.closest("div, fieldset, .form-group, .row, .input-group") || element.parentElement;
                const nearLabel = container && container.querySelector("label");
                if (nearLabel) return nearLabel.innerText.trim();
                
                // Try previous sibling labels
                let prev = element.previousElementSibling;
                while (prev) {
                    if (prev.tagName === "LABEL") return prev.innerText.trim();
                    prev = prev.previousElementSibling;
                }
                
                return "";
            }
            ''', element)
            return label_text or ""
        except:
            return ""
    
    async def set_select_option(self, page: Tab, select_element, option_text: str):
        """Set a select element to the option matching the given text."""
        try:
            success = await page.evaluate('''
            (selectEl, wantedText) => {
                const normalized = (s) => (s || "").replace(/\\s+/g, " ").replace(/\\*/g, "").trim().toLowerCase();
                const options = [...selectEl.options];
                
                // Try exact match first
                const exactMatch = options.find(o => normalized(o.text) === normalized(wantedText));
                if (exactMatch) {
                    selectEl.value = exactMatch.value;
                    selectEl.dispatchEvent(new Event("change", { bubbles: true }));
                    return true;
                }
                
                // Try partial match
                const partialMatch = options.find(o => normalized(o.text).includes(normalized(wantedText)));
                if (partialMatch) {
                    selectEl.value = partialMatch.value;
                    selectEl.dispatchEvent(new Event("change", { bubbles: true }));
                    return true;
                }
                
                return false;
            }
            ''', select_element, option_text)
            return success
        except:
            return False
    
    async def autofill_booking_form(self, page: Tab):
        """Autofill the booking form using the exact JavaScript code provided."""
        try:
            logger.info("🔍 Starting form autofill...")
            
            # Wait for all dynamic content and JavaScript to finish loading
            logger.info("⏳ Ensuring page is fully loaded and idle...")
            await asyncio.sleep(3)  # Allow any dynamic content to load
            
            # Wait for document ready and any pending JavaScript
            await page.evaluate('new Promise(resolve => { if (document.readyState === "complete") resolve(); else window.addEventListener("load", resolve); })')
            await self.random_delay(2, 3)
            
            # Build data object from environment variables (only fields from image)
            data_obj = {
                "Booking Type": {"selectText": self.form_data["Booking Type"]},
                "Passport number": self.form_data["Passport number"],
                "Passport type": {"selectText": self.form_data["Passport type"]},
                "Passport-issuing authority": self.form_data["Passport-issuing authority"],
                "Passport expiry date (dd/mm/yyyy)": self.form_data["Passport expiry date (dd/mm/yyyy)"],
                "Full residence address": self.form_data["Full residence address"],
                "Reason for visit": {"selectText": self.form_data["Reason for visit"]},
            }
            
            # First, let's debug what elements are actually on the page
            debug_info = await page.evaluate('''
            (() => {
              const elements = [];
              const inputs = document.querySelectorAll('input, select, textarea');
              
              for (let el of inputs) {
                const r = el.getBoundingClientRect();
                const s = getComputedStyle(el);
                const isVisible = !!(r.width || r.height) && s.visibility !== "hidden" && s.display !== "none";
                
                if (isVisible) {
                  // Get label text
                  let labelText = "";
                  if (el.id) {
                    const lbl = document.querySelector(`label[for="${el.id}"]`);
                    if (lbl) labelText = lbl.innerText.trim();
                  }
                  if (!labelText) {
                    const ab = el.getAttribute("aria-labelledby");
                    if (ab) {
                      labelText = ab.split(/\\s+/).map(id => (document.getElementById(id)||{}).innerText || "").join(" ").trim();
                    }
                  }
                  if (!labelText) {
                    const al = el.getAttribute("aria-label");
                    if (al) labelText = al.trim();
                  }
                  if (!labelText) {
                    const c = el.closest("div, fieldset, .form-group, .row, .input-group") || el.parentElement;
                    const near = c && c.querySelector("label");
                    if (near) labelText = near.innerText.trim();
                  }
                  
                  elements.push({
                    id: el.id || '',
                    name: el.name || '',
                    type: el.type || el.tagName.toLowerCase(),
                    tagName: el.tagName.toLowerCase(),
                    labelText: labelText,
                    placeholder: el.placeholder || '',
                    value: el.value || ''
                  });
                }
              }
              
              return elements;
            })();
            ''')
            
            logger.info(f"📋 Found {len(debug_info)} visible form elements:")
            for i, elem in enumerate(debug_info):
                logger.info(f"  {i+1}: {elem['tagName']} - ID: '{elem['id']}' - Name: '{elem['name']}' - Label: '{elem['labelText']}' - Placeholder: '{elem['placeholder']}'")
            
            # Execute the exact JavaScript code from the userscript
            import json
            data_json = json.dumps(data_obj)
            
            filled_count = await page.evaluate(f'''
            (() => {{
              const DATA = {data_json};
              
              const normalize = (s) => (s || "").replace(/\\s+/g, " ").replace(/\\*/g, "").trim().toLowerCase();
              const isVisible = (el) => {{
                if (!el) return false;
                const r = el.getBoundingClientRect();
                const s = getComputedStyle(el);
                return !!(r.width || r.height) && s.visibility !== "hidden" && s.display !== "none";
              }};
              const nativeSetValue = (el, val) => {{
                const proto =
                  el instanceof HTMLTextAreaElement ? HTMLTextAreaElement.prototype :
                  el instanceof HTMLInputElement     ? HTMLInputElement.prototype     :
                  HTMLSelectElement.prototype;
                const desc = Object.getOwnPropertyDescriptor(proto, "value");
                desc && desc.set ? desc.set.call(el, val) : (el.value = val);
              }};
              
              function setSelect(el, wanted) {{
                if (!wanted) return false;
                const byTextExact = wanted.selectText && [...el.options].find(o => normalize(o.text) === normalize(wanted.selectText));
                if (byTextExact) {{ el.value = byTextExact.value; el.dispatchEvent(new Event("change", {{ bubbles: true }})); return true; }}
                if (wanted.selectValue != null) {{
                  const byVal = [...el.options].find(o => o.value === String(wanted.selectValue));
                  if (byVal) {{ el.value = byVal.value; el.dispatchEvent(new Event("change", {{ bubbles: true }})); return true; }}
                }}
                if (wanted.selectText) {{
                  const byTextContains = [...el.options].find(o => normalize(o.text).includes(normalize(wanted.selectText)));
                  if (byTextContains) {{ el.value = byTextContains.value; el.dispatchEvent(new Event("change", {{ bubbles: true }})); return true; }}
                }}
                return false;
              }}
              
              function getLabelText(el) {{
                if (el.id) {{
                  const lbl = document.querySelector(`label[for="${{CSS.escape(el.id)}}"]`);
                  if (lbl) return lbl.innerText.trim();
                }}
                const ab = el.getAttribute("aria-labelledby");
                if (ab) {{
                  return ab.split(/\\s+/).map(id => (document.getElementById(id)||{{}}).innerText || "")
                           .join(" ").trim();
                }}
                const al = el.getAttribute("aria-label");
                if (al) return al.trim();
                const c = el.closest("div, fieldset, .form-group, .row, .input-group") || el.parentElement;
                const near = c && c.querySelector("label");
                if (near) return near.innerText.trim();
                let p = el.previousElementSibling;
                while (p) {{ if (p.tagName === "LABEL") return p.innerText.trim(); p = p.previousElementSibling; }}
                return "";
              }}
              
              const entries = Object.entries(DATA).filter(([, v]) => v !== null && v !== undefined);
              const resolveValueFor = (el) => {{
                const byId = entries.find(([k]) => k === el.id);
                if (byId) return byId[1];
                const byName = entries.find(([k]) => k === el.name);
                if (byName) return byName[1];
                const lblText = getLabelText(el);
                if (!lblText) return null;
                const lblNorm = normalize(lblText);
                return entries.find(([k]) => normalize(k) === lblNorm)?.[1] || 
                       entries.find(([k]) => lblNorm.includes(normalize(k)))?.[1] ||
                       entries.find(([k]) => normalize(k).includes(lblNorm))?.[1] || null;
              }};
              
              let filled = 0;
              for (const el of document.querySelectorAll("input, select, textarea")) {{
                if (!isVisible(el)) continue;
                const val = resolveValueFor(el);
                if (!val) continue;
                
                if (el.tagName === "SELECT") {{
                  if (setSelect(el, typeof val === "object" ? val : {{ selectText: String(val) }})) filled++;
                  continue;
                }}
                
                if (el.type === "checkbox") {{
                  const want = typeof val === "object" && "check" in val ? !!val.check : !!val;
                  if (el.checked !== want) el.click();
                  filled++;
                  continue;
                }}
                
                if (el.type === "date") {{
                  nativeSetValue(el, String(val));
                  el.dispatchEvent(new Event("input", {{ bubbles: true }}));
                  el.dispatchEvent(new Event("change", {{ bubbles: true }}));
                  filled++;
                  continue;
                }}
                
                // Regular text input
                nativeSetValue(el, typeof val === "object" ? (val.text || "") : String(val));
                el.dispatchEvent(new Event("input", {{ bubbles: true }}));
                el.dispatchEvent(new Event("change", {{ bubbles: true }}));
                filled++;
              }}
              
              return filled;
            }})();
            ''')
            
            if filled_count is None:
                filled_count = 0
            
            logger.info(f"📝 Autofill completed - filled {filled_count} fields")
            return filled_count > 0
            
        except Exception as e:
            logger.error(f"❌ Autofill failed: {e}")
            return False
    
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
            
            # Fill email and password using JavaScript to avoid detection
            await page.evaluate(f'''
                document.getElementById('login-email').value = '{self.email}';
                document.getElementById('login-email').dispatchEvent(new Event('input', {{ bubbles: true }}));
                document.getElementById('login-password').value = '{self.password}';
                document.getElementById('login-password').dispatchEvent(new Event('input', {{ bubbles: true }}));
            ''')
            
            logger.info("✅ Email and password entered")
            await self.random_delay(2, 4)
            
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
    
    async def intentional_profile_fail(self) -> bool:
        """Intentionally fail login with profile to establish session state."""
        browser = None
        try:
            logger.info("🔑 Phase 1: Intentional profile login (expected to fail)...")
            profile_dir = "/tmp/zendriver_profile"
            browser = await zd.start(
                # user_data_dir=profile_dir,
                headless=False
            )
            
            # Navigate and attempt login (will likely hit CAPTCHA/error)
            page = await browser.get('https://prenotami.esteri.it/Home')
            await asyncio.sleep(2)
            
            # Attempt login (expect this to fail with CAPTCHA)
            login_success = await self.login(page)
            
            # Check post-login URL
            current_url = await page.evaluate('window.location.href')
            logger.info(f"📍 Profile attempt result: {current_url}")
            
            if 'Error' in current_url:
                logger.info("✅ Phase 1 complete - failed as expected (CAPTCHA triggered)")
                return True  # This is what we want - the failure establishes session state
            elif 'UserArea' in current_url:
                logger.info("✅ Phase 1 complete - unexpectedly succeeded")
                return True  # If it works, that's fine too
            else:
                logger.info("✅ Phase 1 complete - session state established")
                return True  # Any result is fine, we just want to establish state
            
        except Exception as e:
            logger.info(f"✅ Phase 1 complete - error as expected: {e}")
            return True  # Errors are expected and fine
        finally:
            if browser:
                logger.info("🧹 Closing profile browser...")
                await browser.stop()

    async def test_visa_availability(self) -> bool:
        """Main test function using zendriver."""
        browser = None
        
        try:
            logger.info("🚀 Starting zendriver visa availability test...")
            
            # Phase 1: Intentionally fail with profile to establish session state
            await self.intentional_profile_fail()
            
            logger.info("✅ Phase 1 complete, waiting before Phase 2...")
            await asyncio.sleep(15)  # Wait longer for session state to propagate
            
            # Phase 2: Use fresh browser without profile
            logger.info("🆕 Phase 2: Starting fresh browser session...")
            browser = await zd.start(headless=False)
            
            # Navigate to prenotami home page with fresh session
            logger.info("📍 Navigating to prenotami.esteri.it with fresh session...")
            page = await browser.get('https://prenotami.esteri.it')
            await asyncio.sleep(3)
            
            # Check if fresh session has inherited login status
            current_url = await page.evaluate('window.location.href')
            logger.info(f"📍 Fresh session URL: {current_url}")
            
            # Try to login with fresh session (should work after profile session)
            if 'UserArea' not in current_url:
                logger.info("🔐 Attempting login with fresh session...")
                page = await browser.get('https://prenotami.esteri.it/Home')
                await asyncio.sleep(2)
                
                login_success = await self.login(page)
                if not login_success:
                    logger.error("❌ Fresh session login failed")
                    return False
                
                # Check post-login
                current_url = await page.evaluate('window.location.href')
                logger.info(f"📍 Fresh session post-login URL: {current_url}")
                
                if 'Error' in current_url:
                    logger.error("❌ Fresh session login failed with error page")
                    return False
            
            # Change language to English
            if 'UserArea' in current_url or 'Home' in current_url:
                logger.info("🌐 Changing language to English...")
                await page.get('https://prenotami.esteri.it/Language/ChangeLanguage?lang=2')
                await self.random_delay(2, 3)
                logger.info("✅ Language changed to English")
            
            # Navigate to UserArea (critical step from our research)
            logger.info("🏠 Navigating to UserArea...")
            page = await browser.get('https://prenotami.esteri.it/UserArea')
            await self.random_delay(3, 5)
            
            user_area_url = await page.evaluate('window.location.href')
            logger.info(f"📍 UserArea URL: {user_area_url}")
            
            # Check authentication status
            if 'login' in user_area_url.lower() or 'ReturnUrl' in user_area_url:
                logger.error("❌ Authentication failed - redirected to login")
                return False
            
            # Navigate directly to the booking page
            booking_url = f"https://prenotami.esteri.it/Services/Booking/{self.booking_id}"
            logger.info(f"🎯 Navigating directly to booking page: {booking_url}")
            page = await browser.get(booking_url)
            
            # Wait for page to be fully loaded and idle
            logger.info("⏳ Waiting for page to fully load...")
            await asyncio.sleep(5)  # Wait for initial load
            
            # Wait for document ready state
            await page.evaluate('new Promise(resolve => { if (document.readyState === "complete") resolve(); else window.addEventListener("load", resolve); })')
            await self.random_delay(3, 5)
            
            # Check what happened
            current_url = await page.evaluate('window.location.href')
            current_title = await page.evaluate('document.title')
            logger.info(f"📍 Booking page URL: {current_url}")
            logger.info(f"📄 Booking page Title: {current_title}")
            
            # Check if we successfully reached the booking page
            if 'login' in current_url.lower() or 'ReturnUrl' in current_url:
                logger.error("❌ Redirected to login - authentication failed")
                return False
            
            if 'booking' in current_url.lower():
                logger.info("✅ Successfully reached booking page!")
                
                # Send desktop notification for reaching booking page
                try:
                    await self.notifier.send(
                        title="Booking Page Reached",
                        message="Successfully reached booking page - starting autofill!",
                    )
                except Exception as e:
                    logger.info(f"📢 Desktop notification not available: {e}")
                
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
                    
                    # Send additional success notification
                    try:
                        await self.notifier.send(
                            title="Visa Monitor SUCCESS",
                            message="Schengen visa appointments available!",
                            sound=DEFAULT_SOUND
                        )
                    except Exception as e:
                        logger.info(f"📢 Desktop notification not available: {e}")
                    
                    # Attempt to autofill the booking form
                    logger.info("📝 Attempting to autofill booking form...")
                    autofill_success = await self.autofill_booking_form(page)
                    
                    if autofill_success:
                        logger.info("✅ Form autofill completed successfully")
                        
                        # Look for submit/continue button
                        try:
                            submit_button = await page.find(text="Submit", best_match=True)
                            if not submit_button:
                                submit_button = await page.find(text="Continue", best_match=True)
                            if not submit_button:
                                submit_button = await page.find(text="Next", best_match=True)
                            
                            if submit_button:
                                logger.info("🎯 Found submit button - ready to proceed")
                                # Note: Not clicking automatically to allow manual review
                                logger.info("⏸️ Form filled - manual review recommended before submission")
                            else:
                                logger.info("⚠️ Submit button not found - form may need manual submission")
                        except:
                            logger.info("⚠️ Could not locate submit button")
                        
                        logger.info("🔍 Browser will remain open for manual review and submission")
                        logger.info("⏳ Press Ctrl+C when you want to close the browser")
                        
                        # Keep browser open for manual interaction
                        try:
                            while True:
                                await asyncio.sleep(5)
                        except KeyboardInterrupt:
                            logger.info("👋 User requested browser closure")
                    else:
                        logger.warning("⚠️ Form autofill failed - manual filling required")
                        logger.info("🔍 Browser will remain open for manual form filling")
                        logger.info("⏳ Press Ctrl+C when you want to close the browser")
                        
                        # Keep browser open for manual interaction
                        try:
                            while True:
                                await asyncio.sleep(5)
                        except KeyboardInterrupt:
                            logger.info("👋 User requested browser closure")
                    
                    return True
                
                elif found_failure:
                    logger.info("📋 No appointments available")
                    logger.info(f"❌ Found no-appointment indicators: {found_failure}")
                    return False
                
                else:
                    logger.info("✅ Reached booking page - checking for any appointment options...")
                    
                    # Try autofill even if indicators are unclear
                    logger.info("📝 Attempting to autofill booking form...")
                    autofill_success = await self.autofill_booking_form(page)
                    
                    if autofill_success:
                        logger.info("✅ Form autofill completed - booking page accessible")
                        logger.info("🔍 Browser will remain open for manual review and submission")
                        logger.info("⏳ Press Ctrl+C when you want to close the browser")
                        
                        # Keep browser open for manual interaction
                        try:
                            while True:
                                await asyncio.sleep(5)
                        except KeyboardInterrupt:
                            logger.info("👋 User requested browser closure")
                        return True
                    else:
                        logger.info("⚠️ Could not autofill - may need manual intervention")
                        logger.info("🔍 Browser will remain open for manual form filling")
                        logger.info("⏳ Press Ctrl+C when you want to close the browser")
                        
                        # Keep browser open for manual interaction
                        try:
                            while True:
                                await asyncio.sleep(5)
                        except KeyboardInterrupt:
                            logger.info("👋 User requested browser closure")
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

def clear_profile():
    """Clear the persistent browser profile."""
    profile_dir = "/tmp/zendriver_profile"
    if os.path.exists(profile_dir):
        shutil.rmtree(profile_dir)
        print("🧹 Cleared browser profile")
    else:
        print("ℹ️ No profile to clear")

async def main():
    """Main entry point."""
    # Check for clear profile argument
    if len(sys.argv) > 1 and sys.argv[1] == "--clear-profile":
        clear_profile()
        return
    
    tester = ZendriverVisaTest()
    await tester.run_test()

if __name__ == "__main__":
    asyncio.run(main())
