"""
Twitter/X Lead Scraper & DM Automation Tool
Single-file Python script with Playwright

Requirements:
pip install playwright pandas
playwright install chromium

Usage:
python script.py
"""

import asyncio
import csv
import json
import random
import time
from datetime import datetime, timedelta
from pathlib import Path
from playwright.async_api import async_playwright
import pandas as pd

# Configuration
CONFIG = {
    "COOKIES_FILE": "twitter_cookies.json",
    "LEADS_FILE": "leads_{timestamp}.csv",
    "DM_LOG_FILE": "dm_log_{timestamp}.csv",
    "MIN_DELAY": 3,
    "MAX_DELAY": 8,
    "DM_DELAY_MIN": 30,
    "DM_DELAY_MAX": 60,
    "RATE_LIMIT_WAIT_MIN": 900,
    "RATE_LIMIT_WAIT_MAX": 3600,
    "SOFT_BLOCK_WAIT": 1800,
    "MAX_CONCURRENT_SCRAPERS": 3,
    "USE_PROXY": False,
    "PROXY_LIST": []
}

class TwitterAutomation:
    def __init__(self):
        self.page = None
        self.context = None
        self.browser = None
        self.playwright = None
        self.headless_mode = False
        self.is_logged_in = False
        
    async def human_delay(self, min_sec=None, max_sec=None):
        """Simulate human-like delay"""
        min_sec = min_sec or CONFIG["MIN_DELAY"]
        max_sec = max_sec or CONFIG["MAX_DELAY"]
        await asyncio.sleep(random.uniform(min_sec, max_sec))
    
    async def human_type(self, selector, text):
        """Type like a human with random delays"""
        await self.page.fill(selector, "")
        for char in text:
            await self.page.type(selector, char, delay=random.randint(50, 150))
            
    async def random_mouse_movement(self):
        """Simulate random mouse movements"""
        try:
            await self.page.mouse.move(
                random.randint(100, 800),
                random.randint(100, 600)
            )
        except:
            pass
    
    async def save_cookies(self):
        """Save session cookies"""
        cookies = await self.context.cookies()
        with open(CONFIG["COOKIES_FILE"], "w") as f:
            json.dump(cookies, f)
        print("✓ Cookies saved")
    
    async def load_cookies(self):
        """Load saved cookies"""
        cookie_file = Path(CONFIG["COOKIES_FILE"])
        if cookie_file.exists():
            with open(cookie_file, "r") as f:
                cookies = json.load(f)
            await self.context.add_cookies(cookies)
            print("✓ Cookies loaded")
            return True
        return False
    
    def cookies_exist(self):
        """Check if cookies file exists"""
        return Path(CONFIG["COOKIES_FILE"]).exists()
    
    def get_proxy(self):
        """Get a random proxy from the list"""
        if CONFIG["USE_PROXY"] and CONFIG["PROXY_LIST"]:
            return random.choice(CONFIG["PROXY_LIST"])
        return None
    
    async def init_browser(self, headless=False, use_proxy=False):
        """Initialize Playwright browser with anti-detection"""
        self.headless_mode = headless
        self.playwright = await async_playwright().start()
        
        # Proxy configuration
        proxy_config = None
        if use_proxy and CONFIG["USE_PROXY"]:
            proxy_url = self.get_proxy()
            if proxy_url:
                proxy_config = {"server": proxy_url}
                print(f"✓ Using proxy: {proxy_url}")
        
        # Launch browser with stealth settings
        self.browser = await self.playwright.chromium.launch(
            headless=headless,
            proxy=proxy_config,
            args=[
                '--disable-blink-features=AutomationControlled',
                '--disable-dev-shm-usage',
                '--no-sandbox',
                '--disable-setuid-sandbox',
                '--disable-web-security',
                '--disable-features=IsolateOrigins,site-per-process'
            ]
        )
        
        # Create context with realistic settings
        self.context = await self.browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            locale='en-US',
            timezone_id='America/New_York',
            permissions=['geolocation'],
            color_scheme='dark',
            device_scale_factor=1,
            has_touch=False,
            is_mobile=False,
        )
        
        # Add extra headers
        await self.context.set_extra_http_headers({
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        })
        
        self.page = await self.context.new_page()
        
        # Inject scripts to hide automation
        await self.page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
            
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5]
            });
            
            Object.defineProperty(navigator, 'languages', {
                get: () => ['en-US', 'en']
            });
            
            window.chrome = {
                runtime: {}
            };
            
            Object.defineProperty(navigator, 'permissions', {
                get: () => ({
                    query: () => Promise.resolve({ state: 'granted' })
                })
            });
        """)
        
        mode_text = "headless" if headless else "visible"
        print(f"✓ Browser initialized ({mode_text} mode) with anti-detection")
    
    async def ensure_logged_in(self):
        """Centralized login logic"""
        if self.is_logged_in:
            return True
        
        has_cookies = self.cookies_exist()
        
        if has_cookies:
            print("\n✓ Found existing session cookies")
            
            if not self.browser:
                print("🔄 Starting in headless mode...")
                await self.init_browser(headless=True, use_proxy=False)
            
            await self.load_cookies()
            logged_in = await self.check_login_status()
            
            if not logged_in:
                print("\n⚠️  Cookies expired or invalid")
                print("🔄 Restarting with visible browser for login...")
                await self.close()
                await self.init_browser(headless=False, use_proxy=False)
                await self.manual_login()
            else:
                self.is_logged_in = True
        else:
            print("\n⚠️  No existing session found")
            print("🔄 Starting with visible browser for login...")
            
            if not self.browser:
                await self.init_browser(headless=False, use_proxy=False)
            await self.manual_login()
        
        return self.is_logged_in
    
    async def manual_login(self):
        """Open Twitter and wait for manual login"""
        print("\n🔐 Opening Twitter login page...")
        print("=" * 60)
        print("PLEASE LOGIN MANUALLY IN THE BROWSER")
        print("Once logged in, return here and press ENTER to continue")
        print("=" * 60)
        
        try:
            await self.page.goto("https://twitter.com/home", wait_until="domcontentloaded", timeout=60000)
        except Exception as e:
            print(f"⚠️ Page load warning (this is normal): {e}")
            # Continue anyway - page likely loaded enough to work with
        await self.human_delay(2, 3)
        
        input("\n👉 Press ENTER after you've logged in... ")
        
        try:
            await self.page.wait_for_selector('[data-testid="SideNav_AccountSwitcher_Button"]', timeout=5000)
            print("✓ Login verified!")
            await self.save_cookies()
            self.is_logged_in = True
            return True
        except:
            print("⚠️  Could not verify login. Make sure you're logged in.")
            retry = input("Try again? (yes/no): ").strip().lower()
            if retry == "yes":
                return await self.manual_login()
            return False
    
    async def check_login_status(self):
        """Check if already logged in"""
        try:
            await self.page.goto("https://twitter.com/home", wait_until="domcontentloaded", timeout=30000)
            await self.human_delay(2, 3)
            
            await self.page.wait_for_selector('[data-testid="SideNav_AccountSwitcher_Button"]', timeout=10000)
            print("✓ Already logged in")
            return True
        except Exception as e:
            print(f"⚠️ Login check failed: {e}")
            return False
    
    async def detect_rate_limit(self):
        """Detect if rate limited by Twitter"""
        try:
            error_text = await self.page.query_selector("text=Something went wrong")
            if error_text:
                return True
            
            rate_limit_text = await self.page.query_selector("text=Rate limit exceeded")
            if rate_limit_text:
                return True
            
            return False
        except:
            return False
    
    async def detect_soft_block(self):
        """Detect soft block modal"""
        try:
            error_modal = await self.page.query_selector('[role="alertdialog"]')
            if error_modal:
                modal_text = await error_modal.inner_text()
                if "try again later" in modal_text.lower() or "something went wrong" in modal_text.lower():
                    return True
            return False
        except:
            return False
    
    async def handle_rate_limit(self):
        """Handle rate limit by waiting"""
        wait_time = random.randint(CONFIG["RATE_LIMIT_WAIT_MIN"], CONFIG["RATE_LIMIT_WAIT_MAX"])
        wait_minutes = wait_time / 60
        
        print(f"\n⚠️  RATE LIMIT DETECTED!")
        print(f"⏳ Pausing for {wait_minutes:.1f} minutes...")
        print(f"Will resume at: {(datetime.now() + timedelta(seconds=wait_time)).strftime('%H:%M:%S')}")
        
        await asyncio.sleep(wait_time)
        print("✓ Resuming operations...")
    
    async def handle_soft_block(self):
        """Handle soft block by waiting"""
        wait_time = CONFIG["SOFT_BLOCK_WAIT"]
        wait_minutes = wait_time / 60
        
        print(f"\n⚠️  SOFT BLOCK DETECTED")
        print(f"⏳ Pausing for {wait_minutes:.1f} minutes...")
        
        try:
            close_button = await self.page.query_selector('[aria-label="Close"]')
            if close_button:
                await close_button.click()
        except:
            pass
        
        await asyncio.sleep(wait_time)
        print("✓ Resuming operations...")
    
    async def scrape_leads(self, keyword, num_leads, use_concurrent=False):
        """Scrape leads from Twitter search"""
        if not await self.ensure_logged_in():
            print("✗ Could not establish login. Aborting scrape.")
            return None
        
        print(f"\n🔍 Scraping leads for: '{keyword}'")
        print(f"Target: {num_leads} leads")
        
        leads = []
        search_url = f"https://twitter.com/search?q={keyword.replace(' ', '%20')}&src=typed_query&f=user"
        
        try:
            await self.page.goto(search_url, wait_until="domcontentloaded", timeout=60000)
        except Exception as e:
            print(f"⚠️ Page load warning: {e}")
        await self.human_delay(3, 5)
        
        scroll_attempts = 0
        max_scrolls = 50
        
        while len(leads) < num_leads and scroll_attempts < max_scrolls:
            if await self.detect_rate_limit():
                await self.handle_rate_limit()
                continue
            
            await self.page.evaluate("window.scrollBy(0, window.innerHeight)")
            await self.human_delay(2, 4)
            await self.random_mouse_movement()
            
            user_cells = await self.page.query_selector_all('[data-testid="UserCell"]')
            
            for cell in user_cells:
                if len(leads) >= num_leads:
                    break
                
                try:
                    username_elem = await cell.query_selector('[href^="/"]')
                    username = await username_elem.get_attribute('href')
                    username = username.strip('/') if username else None
                    
                    if not username or username in [lead['username'] for lead in leads]:
                        continue
                    
                    name_elem = await cell.query_selector('[dir="ltr"] span')
                    name = await name_elem.inner_text() if name_elem else "N/A"
                    
                    bio_elem = await cell.query_selector('[data-testid="UserDescription"]')
                    bio = await bio_elem.inner_text() if bio_elem else "N/A"
                    
                    followers = "N/A"
                    try:
                        follower_elem = await cell.query_selector('a[href$="/verified_followers"] span')
                        if follower_elem:
                            followers = await follower_elem.inner_text()
                    except:
                        pass
                    
                    lead = {
                        "username": username,
                        "name": name,
                        "bio": bio,
                        "followers": followers,
                        "profile_url": f"https://twitter.com/{username}",
                        "scraped_at": datetime.now().isoformat()
                    }
                    
                    leads.append(lead)
                    print(f"✓ Scraped: @{username} ({len(leads)}/{num_leads})")
                    
                except Exception as e:
                    continue
            
            scroll_attempts += 1
            
            if scroll_attempts % 5 == 0:
                print(f"📊 Progress: {len(leads)}/{num_leads} leads scraped")
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = CONFIG["LEADS_FILE"].replace("{timestamp}", timestamp)
        
        df = pd.DataFrame(leads)
        df.to_csv(filename, index=False)
        
        print(f"\n✓ Scraping complete!")
        print(f"✓ Total leads: {len(leads)}")
        print(f"✓ Saved to: {filename}")
        
        return filename
    
    async def send_dms(self, csv_file, message_template):
        """Send DMs to leads from CSV"""
        if not await self.ensure_logged_in():
            print("✗ Could not establish login. Aborting DM campaign.")
            return
        
        print(f"\n📨 Starting DM campaign")
        print(f"CSV: {csv_file}")
        
        df = pd.read_csv(csv_file)
        total_leads = len(df)
        
        print(f"Total leads: {total_leads}")
        
        dm_log = []
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_filename = CONFIG["DM_LOG_FILE"].replace("{timestamp}", timestamp)
        
        for idx, row in df.iterrows():
            username = row['username']
            name = row.get('name', 'there')
            
            message = message_template.replace("{name}", name).replace("{username}", username)
            
            print(f"\n[{idx + 1}/{total_leads}] Sending DM to @{username}")
            
            try:
                await self.page.goto(f"https://twitter.com/{username}", wait_until="domcontentloaded", timeout=30000)
                await self.human_delay(2, 4)
                
                if await self.detect_soft_block():
                    await self.handle_soft_block()
                    await self.page.goto(f"https://twitter.com/{username}", wait_until="domcontentloaded", timeout=30000)
                    await self.human_delay(2, 4)
                
                message_button = await self.page.query_selector('[data-testid="sendDMFromProfile"]')
                if not message_button:
                    print(f"✗ Cannot send DM to @{username}")
                    dm_log.append({
                        "username": username,
                        "status": "failed",
                        "reason": "DM button not found",
                        "timestamp": datetime.now().isoformat()
                    })
                    continue
                
                await message_button.click()
                await self.human_delay(2, 3)
                
                if await self.detect_soft_block():
                    await self.handle_soft_block()
                    dm_log.append({
                        "username": username,
                        "status": "blocked",
                        "reason": "Soft block detected",
                        "timestamp": datetime.now().isoformat()
                    })
                    continue
                
                message_box = await self.page.wait_for_selector('[data-testid="dmComposerTextInput"]', timeout=10000)
                await self.human_type('[data-testid="dmComposerTextInput"]', message)
                await self.human_delay(1, 2)
                
                send_button = await self.page.query_selector('[data-testid="dmComposerSendButton"]')
                await send_button.click()
                await self.human_delay(2, 3)
                
                if await self.detect_soft_block():
                    await self.handle_soft_block()
                    dm_log.append({
                        "username": username,
                        "status": "blocked",
                        "reason": "Soft block after send",
                        "timestamp": datetime.now().isoformat()
                    })
                    continue
                
                print(f"✓ DM sent successfully!")
                dm_log.append({
                    "username": username,
                    "status": "success",
                    "message": message,
                    "timestamp": datetime.now().isoformat()
                })
                
                delay = random.randint(CONFIG["DM_DELAY_MIN"], CONFIG["DM_DELAY_MAX"])
                print(f"⏳ Waiting {delay}s before next DM...")
                await asyncio.sleep(delay)
                
            except Exception as e:
                print(f"✗ Failed to send DM: {str(e)}")
                dm_log.append({
                    "username": username,
                    "status": "failed",
                    "reason": str(e),
                    "timestamp": datetime.now().isoformat()
                })
        
        log_df = pd.DataFrame(dm_log)
        log_df.to_csv(log_filename, index=False)
        
        success_count = len([log for log in dm_log if log['status'] == 'success'])
        
        print(f"\n✓ DM campaign complete!")
        print(f"✓ Success: {success_count}/{total_leads}")
        print(f"✓ Log saved to: {log_filename}")
    
    async def close(self):
        """Close browser"""
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
        self.is_logged_in = False

async def main():
    print("=" * 60)
    print("Twitter/X Lead Scraper & DM Automation")
    print("=" * 60)
    
    bot = TwitterAutomation()
    
    try:
        while True:
            print("\n" + "=" * 60)
            print("MENU:")
            print("1. Scrape Leads")
            print("2. Send DMs")
            print("3. Exit")
            print("=" * 60)
            
            choice = input("\nSelect option (1-3): ").strip()
            
            if choice == "1":
                keyword = input("\nEnter search keyword: ").strip()
                num_leads = int(input("Number of leads to scrape: ").strip())
                await bot.scrape_leads(keyword, num_leads, use_concurrent=False)
                
            elif choice == "2":
                csv_file = input("\nEnter CSV file path: ").strip()
                print("\nEnter message template (use {name} and {username} as variables):")
                message = input("> ").strip()
                
                confirm = input(f"\nSend DMs to leads in {csv_file}? (yes/no): ").strip().lower()
                if confirm == "yes":
                    await bot.send_dms(csv_file, message)
                else:
                    print("Cancelled.")
                    
            elif choice == "3":
                print("\n👋 Exiting...")
                break
            else:
                print("Invalid option. Try again.")
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user")
    except Exception as e:
        print(f"\n✗ Error: {str(e)}")
        import traceback
        traceback.print_exc()
    finally:
        await bot.close()

if __name__ == "__main__":
    asyncio.run(main())