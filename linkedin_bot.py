"""
LinkedIn Easy Apply Bot
Automates job searching and applying on LinkedIn based on user education/skills.
"""

import time
import random
import logging
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.common.exceptions import (
    NoSuchElementException, TimeoutException,
    ElementClickInterceptedException, StaleElementReferenceException
)
from webdriver_manager.chrome import ChromeDriverManager

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("apply_log.txt", encoding="utf-8"),
        logging.StreamHandler()
    ]
)
log = logging.getLogger(__name__)


class LinkedInBot:
    def __init__(self, email: str, password: str, profile: dict, headless: bool = False):
        self.email = email
        self.password = password
        self.profile = profile
        self.headless = headless
        self.driver = None
        self.wait = None
        self.applied_jobs = []
        self.failed_jobs = []
        self.skipped_jobs = []

    # ── Browser Setup ──────────────────────────────────────────────────────────
    def start_browser(self):
        options = webdriver.ChromeOptions()
        if self.headless:
            options.add_argument("--headless=new")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option("useAutomationExtension", False)
        options.add_argument("--window-size=1366,768")
        options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=options)
        self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        self.wait = WebDriverWait(self.driver, 15)
        log.info("Browser started.")

    def quit(self):
        if self.driver:
            self.driver.quit()
            log.info("Browser closed.")

    def _sleep(self, min_s=1.5, max_s=3.5):
        time.sleep(random.uniform(min_s, max_s))

    # ── Login ──────────────────────────────────────────────────────────────────
    def login(self) -> bool:
        try:
            self.driver.get("https://www.linkedin.com/login")
            self._sleep(2, 3)

            email_field = self.wait.until(EC.presence_of_element_located((By.ID, "username")))
            email_field.clear()
            email_field.send_keys(self.email)
            self._sleep(0.5, 1)

            pass_field = self.driver.find_element(By.ID, "password")
            pass_field.clear()
            pass_field.send_keys(self.password)
            self._sleep(0.5, 1)

            pass_field.send_keys(Keys.RETURN)
            self._sleep(3, 5)

            # Check login success
            if "feed" in self.driver.current_url or "mynetwork" in self.driver.current_url:
                log.info("✅ Logged in successfully.")
                return True
            elif "checkpoint" in self.driver.current_url or "challenge" in self.driver.current_url:
                log.warning("⚠️ LinkedIn security check detected. Please solve it manually in the browser.")
                input("Press ENTER after solving the security check...")
                return True
            else:
                log.error("❌ Login failed. Check credentials.")
                return False

        except Exception as e:
            log.error(f"Login error: {e}")
            return False

    # ── Job Search ─────────────────────────────────────────────────────────────
    def search_jobs(self, job_title: str, location: str = "India", easy_apply_only: bool = True) -> list:
        try:
            search_url = (
                f"https://www.linkedin.com/jobs/search/?"
                f"keywords={job_title.replace(' ', '%20')}"
                f"&location={location.replace(' ', '%20')}"
                f"&f_LF=f_AL"  # Easy Apply filter
                if easy_apply_only else
                f"https://www.linkedin.com/jobs/search/?"
                f"keywords={job_title.replace(' ', '%20')}"
                f"&location={location.replace(' ', '%20')}"
            )

            self.driver.get(search_url)
            self._sleep(3, 5)

            # Scroll to load more jobs
            for _ in range(3):
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                self._sleep(1.5, 2.5)

            job_cards = self.driver.find_elements(
                By.CSS_SELECTOR,
                "li.scaffold-layout__list-item, .jobs-search-results__list-item"
            )

            jobs = []
            for card in job_cards[:20]:  # Limit to 20 per search
                try:
                    title_el = card.find_element(By.CSS_SELECTOR, ".job-card-list__title, .job-card-container__link")
                    company_el = card.find_element(By.CSS_SELECTOR, ".job-card-container__primary-description, .artdeco-entity-lockup__subtitle")
                    location_el = card.find_element(By.CSS_SELECTOR, ".job-card-container__metadata-item, .artdeco-entity-lockup__caption")

                    jobs.append({
                        "title": title_el.text.strip(),
                        "company": company_el.text.strip(),
                        "location": location_el.text.strip(),
                        "element": card,
                        "link": title_el.get_attribute("href") or "",
                    })
                except Exception:
                    continue

            log.info(f"Found {len(jobs)} jobs for '{job_title}' in '{location}'.")
            return jobs

        except Exception as e:
            log.error(f"Search error: {e}")
            return []

    # ── Easy Apply ─────────────────────────────────────────────────────────────
    def apply_to_job(self, job: dict) -> str:
        """
        Returns: 'applied', 'skipped', 'failed'
        """
        try:
            # Click the job card
            self.driver.execute_script("arguments[0].click();", job["element"])
            self._sleep(2, 3)

            # Look for Easy Apply button
            try:
                easy_apply_btn = self.wait.until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR,
                        "button.jobs-apply-button, .jobs-s-apply button"
                    ))
                )
                btn_text = easy_apply_btn.text.strip().lower()
                if "easy apply" not in btn_text and "apply" not in btn_text:
                    log.info(f"⏭️ Skipped (no Easy Apply): {job['title']} @ {job['company']}")
                    self.skipped_jobs.append(job)
                    return "skipped"

                easy_apply_btn.click()
                self._sleep(2, 3)

            except TimeoutException:
                log.info(f"⏭️ Skipped (button not found): {job['title']} @ {job['company']}")
                self.skipped_jobs.append(job)
                return "skipped"

            # Walk through application steps
            max_steps = 8
            step = 0

            while step < max_steps:
                self._sleep(1.5, 2.5)

                # Fill form fields on current page
                self._fill_form_fields()

                # Check for Submit button
                try:
                    submit_btn = self.driver.find_element(
                        By.CSS_SELECTOR,
                        "button[aria-label='Submit application'], button.artdeco-button--primary[type='button']"
                    )
                    if "submit" in submit_btn.text.lower():
                        submit_btn.click()
                        self._sleep(2, 3)
                        log.info(f"✅ Applied: {job['title']} @ {job['company']}")
                        self.applied_jobs.append(job)
                        self._close_modal()
                        return "applied"
                except NoSuchElementException:
                    pass

                # Check for Next / Review button
                try:
                    next_btn = self.driver.find_element(
                        By.CSS_SELECTOR,
                        "button[aria-label='Continue to next step'], "
                        "button[aria-label='Review your application'], "
                        "button.artdeco-button--primary"
                    )
                    if any(word in next_btn.text.lower() for word in ["next", "continue", "review"]):
                        next_btn.click()
                        step += 1
                        continue
                except NoSuchElementException:
                    pass

                # Check for Dismiss / Already Applied
                try:
                    dismiss = self.driver.find_element(
                        By.CSS_SELECTOR,
                        "button[aria-label='Dismiss'], button[data-test-modal-close-btn]"
                    )
                    dismiss.click()
                    log.info(f"⏭️ Skipped (already applied / dismissed): {job['title']} @ {job['company']}")
                    self.skipped_jobs.append(job)
                    return "skipped"
                except NoSuchElementException:
                    pass

                step += 1

            log.warning(f"⚠️ Could not complete: {job['title']} @ {job['company']}")
            self._close_modal()
            self.failed_jobs.append(job)
            return "failed"

        except Exception as e:
            log.error(f"Apply error for {job.get('title', 'unknown')}: {e}")
            self._close_modal()
            self.failed_jobs.append(job)
            return "failed"

    def _fill_form_fields(self):
        """Auto-fill common Easy Apply form fields."""
        p = self.profile

        field_map = {
            "phone": p.get("phone", ""),
            "mobile": p.get("phone", ""),
            "city": p.get("city", ""),
            "location": p.get("city", ""),
            "experience": p.get("years_experience", "0"),
            "salary": p.get("expected_salary", ""),
            "notice": p.get("notice_period", "Immediate"),
        }

        # Fill text inputs
        try:
            inputs = self.driver.find_elements(By.CSS_SELECTOR, "input[type='text'], input[type='tel'], input[type='number']")
            for inp in inputs:
                try:
                    label = ""
                    try:
                        label_id = inp.get_attribute("id")
                        if label_id:
                            label_el = self.driver.find_element(By.CSS_SELECTOR, f"label[for='{label_id}']")
                            label = label_el.text.lower()
                    except Exception:
                        label = inp.get_attribute("placeholder", "").lower()

                    for key, val in field_map.items():
                        if key in label and val and not inp.get_attribute("value"):
                            inp.clear()
                            inp.send_keys(val)
                            self._sleep(0.3, 0.6)
                            break
                except Exception:
                    continue
        except Exception:
            pass

        # Handle radio buttons (Yes/No questions — default to "Yes")
        try:
            radios = self.driver.find_elements(By.CSS_SELECTOR, "input[type='radio']")
            for radio in radios:
                try:
                    val = radio.get_attribute("value", "").lower()
                    if val in ["yes", "true", "1"] and not radio.is_selected():
                        self.driver.execute_script("arguments[0].click();", radio)
                        self._sleep(0.2, 0.4)
                except Exception:
                    continue
        except Exception:
            pass

        # Handle select dropdowns
        try:
            from selenium.webdriver.support.ui import Select
            selects = self.driver.find_elements(By.TAG_NAME, "select")
            for sel in selects:
                try:
                    s = Select(sel)
                    if s.first_selected_option.text.strip() in ["Select an option", "Please select", ""]:
                        options = [o for o in s.options if o.get_attribute("value")]
                        if options:
                            s.select_by_index(1)
                            self._sleep(0.2, 0.4)
                except Exception:
                    continue
        except Exception:
            pass

    def _close_modal(self):
        try:
            dismiss = self.driver.find_element(
                By.CSS_SELECTOR,
                "button[aria-label='Dismiss'], button[data-test-modal-close-btn], "
                "button[aria-label='Cancel'], .artdeco-modal__dismiss"
            )
            dismiss.click()
            self._sleep(1, 1.5)
            # Confirm discard if prompted
            try:
                discard = self.driver.find_element(
                    By.CSS_SELECTOR,
                    "button[data-test-dialog-primary-btn], button[aria-label='Discard']"
                )
                discard.click()
            except Exception:
                pass
        except Exception:
            pass

    # ── Summary ────────────────────────────────────────────────────────────────
    def print_summary(self):
        log.info("\n" + "="*50)
        log.info(f"📊 APPLICATION SUMMARY")
        log.info(f"✅ Applied:  {len(self.applied_jobs)}")
        log.info(f"⏭️  Skipped:  {len(self.skipped_jobs)}")
        log.info(f"❌ Failed:   {len(self.failed_jobs)}")
        log.info("="*50)

        if self.applied_jobs:
            log.info("\n✅ Successfully Applied To:")
            for j in self.applied_jobs:
                log.info(f"   • {j['title']} @ {j['company']} ({j['location']})")
