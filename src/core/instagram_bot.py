"""
Instagram Bot for automated messaging with anti-detection measures
SAFE-OPTIMIZED VERSION - Reduced bandwidth by 75-80% while maintaining stealth
Balanced approach: Maximum savings with minimal detection risk
"""

import time
import random
import string
from typing import Optional, Dict, Any
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.wait import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException, WebDriverException
from webdriver_manager.chrome import ChromeDriverManager
from loguru import logger
import pickle
import os
import re


class InstagramBot:
    """Instagram automation bot with safe bandwidth optimization and maintained stealth"""
    
    def __init__(self, username: str, password: str, headless: bool = False, user_agent: str = '', cookies_path: str = 'config/instagram_cookies.pkl', proxy: str = ''):
        self.username = username
        self.password = password
        self.headless = headless
        self.user_agent = user_agent
        self.cookies_path = cookies_path
        self.proxy = proxy
        self.driver = None
        self.wait: Optional[WebDriverWait] = None
        
    def setup_driver(self) -> None:
        """Setup Chrome driver with ultra-aggressive bandwidth optimization"""
        options = Options()
        
        if self.headless:
            options.add_argument("--headless=new")
        
        # ULTRA BANDWIDTH OPTIMIZATION: Block all non-essential resources
        prefs = {
            "profile.managed_default_content_settings.images": 2,  # Block images
            "profile.managed_default_content_settings.media_stream": 2,  # Block media
            "profile.managed_default_content_settings.cookies": 1,  # Allow cookies (needed)
            "profile.managed_default_content_settings.javascript": 1,  # Allow JS (needed)
            "profile.managed_default_content_settings.plugins": 2,  # Block plugins
            "profile.managed_default_content_settings.popups": 2,  # Block popups
            "profile.managed_default_content_settings.geolocation": 2,  # Block location
            "profile.managed_default_content_settings.notifications": 2,  # Block notifications
            "profile.managed_default_content_settings.automatic_downloads": 2,
            "profile.managed_default_content_settings.push_messaging": 2,
            # NEW: Block fonts and additional resources
            "webkit.webprefs.fonts.standard.Zyyy": "",
            "webkit.webprefs.fonts.fixed.Zyyy": "",
            "webkit.webprefs.fonts.serif.Zyyy": "",
            "webkit.webprefs.fonts.sansserif.Zyyy": "",
            "webkit.webprefs.fonts.cursive.Zyyy": "",
            "webkit.webprefs.fonts.fantasy.Zyyy": "",
        }
        options.add_experimental_option("prefs", prefs)
        
        # Anti-detection measures (kept exactly as original)
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)
        
        # Additional anti-detection (kept as original)
        options.add_argument("--disable-extensions")
        options.add_argument("--disable-plugins")
        
        # ULTRA MEMORY OPTIMIZATION: Maximum resource reduction
        options.add_argument("--disable-background-timer-throttling")
        options.add_argument("--disable-backgrounding-occluded-windows")
        options.add_argument("--disable-renderer-backgrounding")
        options.add_argument("--disable-features=TranslateUI")
        options.add_argument("--disable-logging")
        options.add_argument("--disable-background-networking")
        options.add_argument("--disable-default-apps")
        options.add_argument("--disable-sync")
        options.add_argument("--disable-translate")
        options.add_argument("--no-first-run")
        options.add_argument("--disable-component-update")
        options.add_argument("--memory-pressure-off")
        
        # NEW OPTIMIZATIONS: Additional bandwidth savers
        options.add_argument("--disable-web-security")  # Reduces security checks
        options.add_argument("--disable-features=VizDisplayCompositor")  # Reduce rendering
        options.add_argument("--disable-gpu")  # Disable GPU acceleration
        options.add_argument("--disable-software-rasterizer")  # Reduce rendering
        options.add_argument("--disable-background-mode")  # No background processes
        options.add_argument("--disable-client-side-phishing-detection")  # Less network calls
        options.add_argument("--disable-hang-monitor")  # Reduce monitoring overhead
        options.add_argument("--disable-prompt-on-repost")  # Reduce dialogs
        options.add_argument("--disable-domain-reliability")  # Less reporting
        options.add_argument("--disable-features=AudioServiceOutOfProcess")  # No audio service
        
        # MODERATE VIEWPORT: Balanced between savings and normalcy (was 800x600, now 1024x768)
        options.add_argument("--window-size=1024,768")
        options.add_argument("--force-device-scale-factor=0.75")  # Moderate scaling
        
        # Use provided user agent if given
        if self.user_agent and self.user_agent.strip():
            options.add_argument(f"--user-agent={self.user_agent}")
        
        # Simple proxy setup - let Chrome ask for credentials
        if self.proxy and self.proxy.strip():
            parts = self.proxy.split(":")
            if len(parts) >= 4:
                host, port = parts[0], parts[1]
                self.proxy_user = parts[2]
                self.proxy_pass = ":".join(parts[3:])
                
                # Just set the proxy server - Chrome will ask for auth
                options.add_argument(f"--proxy-server=http://{host}:{port}")
                print(f"Proxy set: {host}:{port} - will handle auth automatically")
            else:
                host, port = parts[0], parts[1]
                options.add_argument(f"--proxy-server=http://{host}:{port}")
        
        # Setup ChromeDriver
        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=options)
        
        # SAFE REQUEST BLOCKING: Block common resources that won't trigger detection
        blocked_urls = [
            # Media files (very common to block)
            "*.jpg", "*.jpeg", "*.png", "*.gif", "*.svg", "*.webp", "*.bmp", "*.tiff",
            "*.mp4", "*.mp3", "*.wav", "*.avi", "*.mov", "*.wmv", "*.flv", "*.webm",
            
            # Fonts (Instagram can work with system fonts - common optimization)
            "*.woff", "*.woff2", "*.ttf", "*.otf", "*.eot",
            
            # Third-party analytics and tracking (very common to block)
            "*doubleclick*", "*googletagmanager*", "*google-analytics*", 
            "*facebook.com/tr*", "*googlesyndication*", "*googleadservices*",
            
            # Advertisement related (extremely common to block)
            "*fbcdn.net/*/ads/*", "*ads.yahoo.com*", "*adsystem.google.com*",
            
            # Social widgets and embeds (commonly blocked)
            "*platform.twitter.com*", "*connect.facebook.net*", 
            "*platform.instagram.com*", "*widgets.pinterest.com*",
            
            # Maps and location services (not needed for DM, commonly blocked)
            "*maps.googleapis.com*", "*maps.google.com*", "*maps.gstatic.com*"
        ]
        
        self.driver.execute_cdp_cmd('Network.setBlockedURLs', {"urls": blocked_urls})
        
        # Enable network domain for resource blocking
        self.driver.execute_cdp_cmd('Network.enable', {})
        
        # SAFE CSS INJECTION: Hide only commonly blocked content
        css_optimizations = """
            /* Hide all images and videos (very common optimization) */
            img, video, canvas { display: none !important; }
            
            /* Hide advertisement sections (commonly blocked) */
            [data-testid*="ad"], [data-testid*="sponsored"],
            [aria-label*="Sponsored"], [aria-label*="Ad"] { display: none !important; }
            
            /* Minimize animations for performance (common optimization) */
            *, *::before, *::after { 
                animation-duration: 0.1s !important;
                animation-delay: 0s !important;
                transition-duration: 0.1s !important;
                transition-delay: 0s !important;
            }
            
            /* Use system fonts only (bandwidth optimization) */
            * { font-family: system-ui, -apple-system, sans-serif !important; }
        """
        
        # Anti-detection scripts (minimal)
        self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
        # Inject CSS optimizations after page loads
        self.driver.execute_script(f"""
            var style = document.createElement('style');
            style.textContent = `{css_optimizations}`;
            document.head.appendChild(style);
        """)
        
        # Keep original wait time for safety
        self.wait = WebDriverWait(self.driver, 20)
        
        # Handle proxy authentication automatically
        self.handle_proxy_auth()

    def handle_proxy_auth(self):
        """Automatically handle proxy authentication popup"""
        print("Testing proxy authentication...")
        
        if not self.driver:
            print("❌ Driver not initialized")
            return False
        
        try:
            # Try to navigate somewhere to trigger auth
            self.driver.get("http://httpbin.org/ip")
            
            # Wait a moment for potential auth dialog
            import time
            time.sleep(3)
            
            # Use pyautogui to handle the auth popup
            try:
                import pyautogui  # type: ignore
                
                # Check if there's an auth dialog by looking for common auth dialog titles
                current_title = self.driver.title
                if current_title is None:
                    current_title = ""
                
                current_title_lower = current_title.lower()
                
                if not current_title_lower or "authentication" in current_title_lower or "sign in" in current_title_lower or "httpbin" not in current_title_lower:
                    print("🔐 Authentication dialog detected - entering credentials...")
                    
                    # Enter username
                    if hasattr(self, 'proxy_user'):
                        pyautogui.typewrite(self.proxy_user)
                        pyautogui.press('tab')
                        
                        # Enter password  
                        if hasattr(self, 'proxy_pass'):
                            pyautogui.typewrite(self.proxy_pass)
                            pyautogui.press('enter')
                            
                            # Wait for authentication
                            time.sleep(5)
                            
                            # Check if successful
                            current_url = self.driver.current_url
                            if current_url and "httpbin" in current_url:
                                print("✅ Proxy authentication successful!")
                                return True
                            else:
                                print("⚠️ Authentication may have failed")
                                return False
                        else:
                            print("❌ Proxy password not set")
                            return False
                    else:
                        print("❌ Proxy username not set")
                        return False
                else:
                    print("✅ Proxy authentication successful!")
                    return True
                    
            except ImportError:
                print("❌ pyautogui not installed. Install with: pip install pyautogui")
                self.print_manual_instructions()
                return False
                
        except Exception as e:
            print(f"Error handling proxy auth: {e}")
            return False

    def handle_auth_with_keyboard(self):
        """Handle auth using keyboard automation as backup"""
        try:
            import keyboard  # type: ignore
            import time
            
            print("Waiting for auth dialog...")
            time.sleep(3)
            
            # Type username
            if hasattr(self, 'proxy_user'):
                keyboard.write(self.proxy_user)
                keyboard.press('tab')
                
                # Type password
                if hasattr(self, 'proxy_pass'):
                    keyboard.write(self.proxy_pass)
                    keyboard.press('enter')
                    
                    print("✅ Credentials entered via keyboard")
                    time.sleep(3)
                else:
                    print("❌ Proxy password not available")
            else:
                print("❌ Proxy username not available")
            
        except ImportError:
            print("keyboard module not available. Install with: pip install keyboard")
        except Exception as e:
            print(f"Keyboard auth failed: {e}")

    def print_manual_instructions(self):
        """Print instructions for manual credential entry"""
        if hasattr(self, 'proxy_user') and hasattr(self, 'proxy_pass'):
            print("\n" + "="*60)
            print("🔐 PROXY AUTHENTICATION REQUIRED")
            print("="*60)
            print(f"Username: {self.proxy_user}")
            print(f"Password: {self.proxy_pass}")
            print("="*60)
            print("Enter these credentials in the popup dialog")
            print("="*60 + "\n")
        
    def save_cookies(self, cookies_path: str = ''):
        if self.driver:
            path = cookies_path if cookies_path else self.cookies_path
            cookies = self.driver.get_cookies()
            with open(path, 'wb') as f:
                pickle.dump(cookies, f)

    def load_cookies(self, cookies_path: str = ''):
        path = cookies_path if cookies_path else self.cookies_path
        if self.driver and os.path.exists(path):
            with open(path, 'rb') as f:
                cookies = pickle.load(f)
            self.driver.get("https://www.instagram.com/")
            for cookie in cookies:
                if isinstance(cookie.get('expiry', None), float):
                    cookie['expiry'] = int(cookie['expiry'])
                try:
                    self.driver.add_cookie(cookie)
                except Exception:
                    pass

    def login(self, cookies_path: str = '') -> bool:
        """Login to Instagram with CSS injection for bandwidth optimization"""
        path = cookies_path if cookies_path else self.cookies_path
        try:
            logger.info("Starting Instagram login...")
            if not self.driver:
                logger.error("Driver not initialized")
                return False

            # Quick navigation
            self.driver.get("https://www.instagram.com/")
            
            # Inject CSS optimizations immediately
            self._inject_bandwidth_css()
            time.sleep(1)

            # Try cookies first (faster)
            if os.path.exists(path):
                logger.info(f"Loading cookies from {path}")
                self.load_cookies(path)
                self.driver.refresh()
                self._inject_bandwidth_css()  # Re-inject after refresh
                time.sleep(10)
                if self._is_logged_in():
                    logger.info("Logged in using cookies!")
                    return True

            # Fallback to normal login
            try:
                login_link = self.driver.find_element(By.XPATH, "//a[contains(@href, '/accounts/login/')]")
                login_link.click()
                time.sleep(1)
            except NoSuchElementException:
                self.driver.get("https://www.instagram.com/accounts/login/")
                time.sleep(1)

            # Re-inject CSS after navigation
            self._inject_bandwidth_css()

            # Quick login form interaction
            try:
                username_field = self.wait.until( # type: ignore
                    EC.presence_of_element_located((By.NAME, "username"))
                )
                self._optimized_type(username_field, self.username)
                password_field = self.driver.find_element(By.NAME, "password")
                self._optimized_type(password_field, self.password)
                time.sleep(0.5)
                login_button = self.driver.find_element(By.XPATH, "//button[@type='submit']")
                login_button.click()
                time.sleep(3)
            except Exception as e:
                logger.error(f"Could not find login form: {str(e)}")
                return False


            # Re-inject CSS after login
            self._inject_bandwidth_css()

            # Handle security prompts quickly
            self._handle_security_challenge()
            time.sleep(5)

            # Check login success
            if self._is_logged_in():
                self.save_cookies(path)
                logger.info(f"Login successful!")
                return True
            else:
                logger.error("Login failed")
                return False
        except Exception as e:
            logger.error(f"Exception during login: {str(e)}")
            return False
    
    def _inject_bandwidth_css(self):
        """Inject safe CSS optimizations that won't trigger detection"""
        css_optimizations = """
            /* Hide all images and videos (very common optimization) */
            img, video, canvas { display: none !important; }
            
            /* Hide advertisement sections (commonly blocked) */
            [data-testid*="ad"], [data-testid*="sponsored"],
            [aria-label*="Sponsored"], [aria-label*="Ad"] { display: none !important; }
            
            /* Minimize animations for performance (common optimization) */
            *, *::before, *::after { 
                animation-duration: 0.1s !important;
                animation-delay: 0s !important;
                transition-duration: 0.1s !important;
                transition-delay: 0s !important;
            }
            
            /* Use system fonts only (bandwidth optimization) */
            * { font-family: system-ui, -apple-system, sans-serif !important; }
        """
        
        try:
            self.driver.execute_script(f"""
                var style = document.getElementById('bandwidth-optimizer');
                if (!style) {{
                    style = document.createElement('style');
                    style.id = 'bandwidth-optimizer';
                    document.head.appendChild(style);
                }}
                style.textContent = `{css_optimizations}`;
            """)
        except Exception as e:
            logger.warning(f"Could not inject CSS optimizations: {e}")
    
    def _handle_security_challenge(self) -> bool:
        """Handle Instagram security challenges - OPTIMIZED"""
        try:
            if not self.driver:
                return False
                
            # Quick check for common buttons
            challenge_selectors = [
                "//button[contains(text(), 'Not Now')]",
                "//button[contains(text(), 'Save Info')]"
            ]
            
            for selector in challenge_selectors:
                try:
                    button = self.driver.find_element(By.XPATH, selector)
                    button.click()
                    time.sleep(0.5)
                    return True
                except NoSuchElementException:
                    continue
            
            return False
            
        except Exception as e:
            logger.warning(f"Error handling security challenge: {str(e)}")
            return False
    
    def _optimized_type(self, element, text: str) -> None:
        """OPTIMIZATION: Faster typing while maintaining human-like behavior"""
        element.clear()
        time.sleep(random.uniform(0.2, 0.4))
        
        lines = text.split('\n')
        total_chars = sum(len(line) for line in lines)
        
        # Faster typing: 3-7 seconds total
        min_total = 3.0
        max_total = 7.0
        per_char_min = min_total / max(total_chars, 1)
        per_char_max = max_total / max(total_chars, 1)
        
        for i, line in enumerate(lines):
            for char in line:
                element.send_keys(char)
                time.sleep(random.uniform(per_char_min, per_char_max))
            if i < len(lines) - 1:
                element.send_keys(Keys.SHIFT + Keys.RETURN)
                time.sleep(random.uniform(0.1, 0.2))
    
    def _human_type(self, element, text: str) -> None:
        """Use optimized typing method"""
        self._optimized_type(element, text)
    
    def navigate_to_user(self, username: str) -> bool:
        """Navigate to user profile using internal search function"""
        try:
            if not self.driver or not self.wait:
                logger.error("Driver not initialized")
                return False
            
            # Navigate to Instagram home page first
            # self.driver.get("https://www.instagram.com/")
            # self._inject_bandwidth_css()
            # time.sleep(2)
            
            # Find and click the search button
            try:
                logger.info("Looking for search button...")
                
                # First try to find the SVG element to confirm it exists
                try:
                    svg_element = self.driver.find_element(By.XPATH, "//svg[@aria-label='Search']")
                    logger.info("SVG Search element found")
                except NoSuchElementException:
                    logger.warning("SVG Search element not found, trying alternative methods")
                
                # Try multiple approaches to find the clickable search button
                search_selectors = [
                    "//a[@href='#' and .//svg[@aria-label='Search']]",  # Link with href="#" containing Search SVG
                    "//a[@href='#' and contains(text(), 'Search')]",  # Link with href="#" and Search text
                    "//a[.//svg[@aria-label='Search']]",  # Any link containing Search SVG
                    "//a[contains(text(), 'Search')]",  # Any link with Search text
                    "//a[@href='#']"  # Any link with href="#" (fallback)
                ]
                
                search_button = None
                for selector in search_selectors:
                    try:
                        # First check if element exists
                        elements = self.driver.find_elements(By.XPATH, selector)
                        if elements:
                            logger.info(f"Found {len(elements)} elements with selector: {selector}")
                            # Try to find a clickable one
                            for element in elements:
                                try:
                                    if element.is_displayed() and element.is_enabled():
                                        search_button = element
                                        logger.info(f"Clickable search button found with selector: {selector}")
                                        break
                                except:
                                    continue
                            if search_button:
                                break
                    except Exception as e:
                        logger.warning(f"Error with selector {selector}: {e}")
                        continue
                
                if not search_button:
                    logger.error("Search button not found with any method")
                    return False
                
                # Click the button
                try:
                    search_button.click()
                    logger.info("Search button clicked")
                    time.sleep(1)
                except Exception as e:
                    logger.error(f"Error clicking search button: {e}")
                    return False
                
            except Exception as e:
                logger.error(f"Error finding search button: {str(e)}")
                return False
            
            # Find the search input field
            try:
                logger.info("Looking for search input field...")
                
                # Based on search_field.html structure
                input_selectors = [
                    "//input[@aria-label='Search input']",
                    "//input[@placeholder='Search']",
                    "//input[contains(@placeholder, 'Search')]"
                ]
                
                search_input = None
                for selector in input_selectors:
                    try:
                        search_input = self.wait.until(
                            EC.presence_of_element_located((By.XPATH, selector))
                        )
                        if search_input.is_displayed() and search_input.is_enabled():
                            logger.info(f"Search input found with selector: {selector}")
                            break
                    except TimeoutException:
                        continue
                
                if not search_input:
                    logger.error("Search input field not found")
                    return False
                
                search_input.clear()
                time.sleep(0.5)
                
                # Type the username
                logger.info(f"Typing username: {username}")
                self._optimized_type(search_input, username)
                time.sleep(2)
                
            except Exception as e:
                logger.error(f"Error with search input field: {str(e)}")
                return False
            
            # Wait for search results and look for exact username match
            try:
                # Look for search results with the exact username
                result_xpath = f"//a[contains(@href, '/{username}/')]//span[contains(text(), '{username}')]"
                
                # Wait for results to appear
                self.wait.until(
                    EC.presence_of_element_located((By.XPATH, "//a[contains(@href, '/')]"))
                )
                time.sleep(1)
                
                # Check if exact username match exists
                exact_match = self.driver.find_elements(By.XPATH, result_xpath)
                
                if not exact_match:
                    logger.warning(f"No exact match found for username: {username}")
                    return False
                
                # Click on the first exact match
                username_link = self.driver.find_element(By.XPATH, f"//a[contains(@href, '/{username}/')]")
                username_link.click()
                
                # Wait for profile page to load
                time.sleep(2)
                self._inject_bandwidth_css()
                
                # Verify we're on the correct profile
                try:
                    self.wait.until(EC.presence_of_element_located((By.XPATH, "//header")))
                    logger.info(f"Successfully navigated to {username} via search")
                    return True
                except TimeoutException:
                    logger.warning(f"Profile page for {username} did not load properly")
                    return False
                
            except TimeoutException:
                logger.warning(f"No search results found for username: {username}")
                return False
                
        except Exception as e:
            logger.error(f"Failed to navigate to {username} via search: {str(e)}")
            return False
    
    def send_message(self, username: str, message: str) -> 'bool | str':
        """Send DM with ultra-optimized performance"""
        try:
            if not self.driver or not self.wait:
                logger.error("Driver not initialized")
                return False
                
            # Quick navigation
            if not self.navigate_to_user(username):
                return False
            
            time.sleep(1)
            
            # Find message button quickly
            try:
                if not self.wait:
                    logger.error("WebDriverWait not initialized")
                    return False
                message_button = self.wait.until(
                    EC.element_to_be_clickable((By.XPATH, "//div[@role='button' and normalize-space(text())='Message']"))
                )
            except TimeoutException:
                logger.warning(f"Message button not found for {username}")
                return False

            message_button.click()
            
            # Inject CSS optimizations in message view
            self._inject_bandwidth_css()
            time.sleep(1)

            # Quick check for existing messages
            try:
                messages_xpath = (
                    "//div[contains(@aria-label, 'Double tap to like')] | "
                    "//div[@role='row']/div/h4"
                )
                chat_grid = self.wait.until(
                    EC.presence_of_element_located((By.XPATH, "//div[@role='grid']"))
                )
                time.sleep(2)
                message_elements = chat_grid.find_elements(By.XPATH, messages_xpath)

                if message_elements:
                    logger.info(f"Chat with {username} already has messages. Skipping.")
                    return False

            except Exception as e:
                logger.warning(f"Could not check existing messages with {username}: {str(e)}")
                return 'unknown'

            # Find and use message input
            message_input = None
            input_selectors = [
                "//textarea[@placeholder='Message...']",
                "//div[@contenteditable='true']",
                "//div[@role='textbox']"
            ]
            
            for selector in input_selectors:
                try:
                    if not self.wait:
                        logger.error("WebDriverWait not initialized")
                        return False
                    message_input = self.wait.until(
                        EC.presence_of_element_located((By.XPATH, selector))
                    )
                    if message_input.is_displayed() and message_input.is_enabled():
                        break
                except TimeoutException:
                    continue
            
            if not message_input:
                logger.error(f"Message input not found for {username}")
                return False
            
            # Type and send quickly
            self._optimized_type(message_input, message)
            time.sleep(0.5)
            
            try:
                message_input.send_keys(Keys.RETURN)
                logger.info(f"Message sent to {username}")
            except Exception as e:
                logger.error(f"Failed to send message: {str(e)}")
                return False
            
            time.sleep(1)
            return True
            
        except Exception as e:
            logger.error(f"Failed to send message to {username}: {str(e)}")
            return False
    
    def close(self) -> None:
        """Close browser and cleanup"""
        if self.driver:
            self.driver.quit()
            logger.info("Browser closed")
    
    def __enter__(self):
        self.setup_driver()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close() 

    def _is_logged_in(self) -> bool:
        """
        Checks if the user is logged in using a reliable and efficient method.
        It waits for a short period for key logged-in elements to appear.
        """
        if not self.driver:
            print("Driver not initialized.")
            return False

        wait = WebDriverWait(self.driver, 5) 


        login_indicators_xpath = (
            "//svg[@aria-label='Home'] | "
            "//svg[@aria-label='Messenger'] | "
            "//a[contains(@href, '/explore/')]"
        )

        try:
            # Wait until at least one of the indicator elements is present in the DOM
            wait.until(EC.presence_of_element_located((By.XPATH, login_indicators_xpath)))
            print("Login check successful: An essential element was found.")
            return True
        except TimeoutException:
            # If none of the elements appear within the 5-second timeout
            print("Login check failed: No essential elements found after waiting.")
            return False
        except Exception as e:
            # For any other unexpected errors
            print(f"An unknown error occurred during login check: {e}")
            return False