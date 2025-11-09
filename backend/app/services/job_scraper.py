"""
Job scraping service for various job boards
"""
import json
import random
import re
import time
from datetime import datetime
from http.cookies import SimpleCookie
from pathlib import Path
from typing import Dict, List, Optional
from urllib.parse import quote_plus

import requests
from bs4 import BeautifulSoup
from loguru import logger
from requests import Session
from requests.exceptions import RequestException
from selenium import webdriver
from selenium.common.exceptions import NoSuchElementException, TimeoutException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from app.core.config import settings
from app.core.search_config import JOB_SEARCH_CONFIG
from app.services.keyword_matcher import KeywordMatcher
from app.services.skill_extractor import SkillExtractor


class JobScraperService:
    """Job scraping service"""
    
    def __init__(self):
        self.delay_min = settings.SCRAPING_DELAY_MIN
        self.delay_max = settings.SCRAPING_DELAY_MAX
        self.user_agents = settings.USER_AGENTS
        self.skill_extractor = SkillExtractor()
        self.enabled_platforms = {source.lower() for source in settings.SCRAPING_ENABLED_PLATFORMS}
        self.keyword_matcher = KeywordMatcher(JOB_SEARCH_CONFIG.keyword_rules)
        self.israeli_sources = {
            "alljobs",
            "drushim",
            "jobmaster",
            "comeet",
            "medulla",
            "startup_israel",
            "adzuna",
            "indeed",
        }
    
    def _get_driver(self) -> webdriver.Chrome:
        """Initialise Selenium Chrome driver with anti-bot measures."""
        chrome_options = Options()

        if settings.HEADLESS:
            chrome_options.add_argument("--headless=new")
            chrome_options.add_argument("--window-size=1280,800")
        else:
            chrome_options.add_argument("--start-maximized")

        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_argument("--disable-infobars")
        chrome_options.add_argument("--lang=en-US")

        user_agent = settings.USER_AGENT or random.choice(self.user_agents)
        chrome_options.add_argument(f"--user-agent={user_agent}")

        if settings.CHROME_PROFILE_PATH:
            chrome_options.add_argument(f"--user-data-dir={settings.CHROME_PROFILE_PATH}")

        if settings.USE_PROXY and settings.PROXY_URL:
            chrome_options.add_argument(f"--proxy-server={settings.PROXY_URL}")

        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option("useAutomationExtension", False)
        chrome_options.add_experimental_option(
            "prefs",
            {
                "profile.default_content_setting_values.notifications": 2,
                "intl.accept_languages": "en-US,en",
            },
        )

        driver = webdriver.Remote(
            command_executor=settings.SELENIUM_URL,
            options=chrome_options,
        )

        try:
            driver.set_page_load_timeout(settings.PAGE_LOAD_TIMEOUT)
            driver.execute_cdp_cmd(
                "Page.addScriptToEvaluateOnNewDocument",
                {
                    "source": """
                        Object.defineProperty(navigator, 'webdriver', {
                            get: () => undefined
                        });
                        window.chrome = {
                            runtime: {},
                        };
                        Object.defineProperty(navigator, 'languages', {
                            get: () => ['en-US', 'en']
                        });
                        Object.defineProperty(navigator, 'plugins', {
                            get: () => [1, 2, 3, 4, 5],
                        });
                    """
                },
            )
        except Exception as exc:  # noqa: BLE001
            logger.debug(f"Unable to apply anti-detection tweaks: {exc}")

        return driver
    
    def _random_delay(self):
        """Random delay between requests"""
        delay = random.uniform(self.delay_min, self.delay_max)
        time.sleep(delay)

    def _capture_screenshot(self, driver: webdriver.Chrome, name: str) -> None:
        """Capture a screenshot for debugging when enabled."""
        if not settings.SAVE_SCREENSHOTS:
            return
        try:
            Path(settings.SCREENSHOT_DIR).mkdir(parents=True, exist_ok=True)
            timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            filename = Path(settings.SCREENSHOT_DIR) / f"{name}_{timestamp}.png"
            driver.save_screenshot(str(filename))
            logger.info(f"Saved screenshot to {filename}")
        except Exception as exc:  # noqa: BLE001
            logger.debug(f"Failed to capture screenshot: {exc}")

    def _linkedin_login(self, driver: webdriver.Chrome, email: str, password: str) -> bool:
        """Perform LinkedIn login flow with basic challenge handling."""
        try:
            driver.get("https://www.linkedin.com/login")
            wait = WebDriverWait(driver, settings.ELEMENT_WAIT_TIMEOUT)
            wait.until(EC.presence_of_element_located((By.ID, "username"))).clear()
            driver.find_element(By.ID, "username").send_keys(email)
            self._random_delay()
            wait.until(EC.presence_of_element_located((By.ID, "password"))).clear()
            driver.find_element(By.ID, "password").send_keys(password)
            driver.find_element(By.CSS_SELECTOR, "button[type='submit']").click()
            self._random_delay()

            checkpoint_keywords = ("checkpoint", "challenge", "captcha")
            if any(keyword in driver.current_url.lower() for keyword in checkpoint_keywords):
                logger.warning(
                    "LinkedIn requires additional verification (captcha/2FA). "
                    "Complete it manually if the browser is visible."
                )
                self._capture_screenshot(driver, "linkedin_verification_required")
                if not settings.HEADLESS:
                    input("Complete the verification in the browser and press Enter to continue...")
                else:
                    return False

            if "feed" not in driver.current_url and "checkpoint" in driver.current_url.lower():
                logger.warning("LinkedIn login did not complete successfully.")
                return False

            return True
        except Exception as exc:  # noqa: BLE001
            logger.error(f"LinkedIn login failed: {exc}")
            self._capture_screenshot(driver, "linkedin_login_error")
            return False

    def _build_headers(self) -> Dict[str, str]:
        """Construct default HTTP headers for scraping requests."""
        return {
            "User-Agent": random.choice(self.user_agents),
            "Accept-Language": "en-US,en;q=0.9,he;q=0.8",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Connection": "keep-alive",
        }

    def _get_session(self) -> Session:
        """Create a configured requests session."""
        session = requests.Session()
        session.headers.update(self._build_headers())
        session.max_redirects = 5
        return session

    def _prepare_driver_with_cookies(self, driver: webdriver.Chrome, base_url: str, cookie_string: Optional[str]) -> None:
        """Inject cookies into a Selenium driver session when provided."""
        if not cookie_string:
            return
        try:
            driver.get(base_url)
            parsed = SimpleCookie()
            parsed.load(cookie_string)
            for morsel in parsed.values():
                cookie_dict = {"name": morsel.key, "value": morsel.value}
                if morsel["domain"]:
                    cookie_dict["domain"] = morsel["domain"]
                if morsel["path"]:
                    cookie_dict["path"] = morsel["path"]
                driver.add_cookie(cookie_dict)
        except Exception as exc:  # noqa: BLE001
            logger.warning(f"Failed to inject cookies for {base_url}: {exc}")

    def _apply_session_cookie(self, session: Session, cookie_string: Optional[str]) -> None:
        """Attach cookie header to requests session if provided."""
        if not cookie_string:
            return
        try:
            parsed = SimpleCookie()
            parsed.load(cookie_string)
            cookie_header = "; ".join(f"{morsel.key}={morsel.value}" for morsel in parsed.values())
            if cookie_header:
                session.headers["Cookie"] = cookie_header
        except Exception as exc:  # noqa: BLE001
            logger.warning(f"Failed to attach session cookies: {exc}")
    
    def _clean_text(self, text: Optional[str]) -> str:
        """Remove HTML tags and normalize whitespace."""
        if not text:
            return ""
        if "<" in text:
            return BeautifulSoup(text, "html.parser").get_text(separator="\n", strip=True)
        return " ".join(text.split())
    
    def scrape(
        self,
        source: str,
        search_query: str,
        location: Optional[str] = None,
        max_results: int = 50,
    ) -> List[Dict]:
        """Dispatch scraping based on source identifier."""
        source = (source or "").lower()
        location = location or "Israel"

        if self.enabled_platforms and source not in self.enabled_platforms:
            logger.info(f"Skipping scraping for disabled platform '{source}'.")
            return []

        if source == "linkedin":
            return self.scrape_linkedin(search_query, location, max_results)
        if source == "alljobs":
            return self.scrape_alljobs(search_query, max_results=max_results)
        if source == "drushim":
            return self.scrape_drushim(search_query, max_results=max_results)
        if source == "jobmaster":
            return self.scrape_jobmaster(search_query, max_results=max_results)
        if source == "comeet":
            return self.scrape_comeet(search_query, location=location, max_results=max_results)
        if source in {"indeed", "indeed_israel", "indeed-il", "indeed_il"}:
            return self.scrape_indeed(search_query, location=location, max_results=max_results)
        if source == "glassdoor":
            return self.scrape_glassdoor(search_query, location, max_results)
        if source == "remotive":
            return self.scrape_remotive(search_query, location=location, max_results=max_results)
        if source == "arbeitnow":
            return self.scrape_arbeitnow(search_query, location=location, max_results=max_results)
        if source == "remoteok":
            return self.scrape_remoteok(search_query, location=location, max_results=max_results)
        if source == "themuse":
            return self.scrape_themuse(search_query, location=location, max_results=max_results)
        if source == "medulla":
            return self.scrape_medulla(search_query, location=location, max_results=max_results)
        if source in {"startup_israel", "startup-israel", "startupisrael"}:
            return self.scrape_startup_israel(search_query, location=location, max_results=max_results)
        if source == "adzuna":
            return self.scrape_adzuna(search_query, location=location, max_results=max_results)

        logger.warning(f"Scraper for source '{source}' is not implemented.")
        return []
    
    def scrape_linkedin(self, search_query: str, location: str = "Israel", max_results: int = 50) -> List[Dict]:
        """Scrape jobs from LinkedIn using Selenium (requires credentials)."""
        jobs: List[Dict] = []
        email = settings.LINKEDIN_EMAIL
        password = settings.LINKEDIN_PASSWORD

        if not email or not password:
            logger.warning("LinkedIn credentials not configured; skipping LinkedIn scraping.")
            return jobs

        driver = self._get_driver()
        try:
            if not self._linkedin_login(driver, email, password):
                logger.warning("LinkedIn login failed; skipping scraping.")
                return jobs

            search_url = (
                "https://www.linkedin.com/jobs/search/?keywords="
                f"{quote_plus(search_query)}&location={quote_plus(location)}&f_TPR=r86400"
            )
            driver.get(search_url)
            wait = WebDriverWait(driver, settings.ELEMENT_WAIT_TIMEOUT)

            try:
                wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "div.job-search-card")))
            except TimeoutException:
                logger.warning("LinkedIn search results did not load in time.")
                self._capture_screenshot(driver, "linkedin_search_timeout")
                return jobs

            # Allow React/Lazy content to load
            time.sleep(settings.DYNAMIC_CONTENT_WAIT)
            for _ in range(3):
                driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(2)

            soup = BeautifulSoup(driver.page_source, "html.parser")
            cards = soup.select("div.job-search-card")

            for card in cards:
                try:
                    title = card.select_one(".base-search-card__title")
                    company = card.select_one(".base-search-card__subtitle")
                    job_location = card.select_one(".job-search-card__location")
                    link = card.select_one("a.base-card__full-link")
                    posted = card.select_one("time")
                    snippet = card.select_one(".job-search-card__snippet")

                    if not title or not link:
                        continue

                    job_data = {
                        "title": title.get_text(strip=True),
                        "company": company.get_text(strip=True) if company else "Unknown",
                        "location": job_location.get_text(strip=True) if job_location else location,
                        "description": snippet.get_text(strip=True) if snippet else "",
                        "requirements": snippet.get_text(strip=True) if snippet else "",
                        "source_url": link["href"],
                        "application_url": link["href"],
                        "job_type": None,
                        "posted_date": posted["datetime"] if posted and posted.has_attr("datetime") else posted.get_text(strip=True) if posted else None,
                    }
                    jobs.append(self._normalize_job(job_data, "linkedin"))
                    if len(jobs) >= max_results:
                        break
                except Exception as exc:
                    logger.error(f"Error parsing LinkedIn job card: {exc}")
                    continue

        except Exception as exc:
            logger.error(f"Error scraping LinkedIn: {exc}")
            self._capture_screenshot(driver, "linkedin_scrape_error")
        finally:
            try:
                driver.quit()
            except Exception:
                pass

        return jobs
    
    def scrape_alljobs(self, search_query: str, max_results: int = 50) -> List[Dict]:
        """Scrape jobs from AllJobs (Israeli job board)."""
        jobs: List[Dict] = []
        driver: Optional[webdriver.Chrome] = None
        try:
            driver = self._get_driver()
            base_url = "https://www.alljobs.co.il"
            search_url = f"{base_url}/SearchResultsGuest.aspx?keywords={quote_plus(search_query)}"

            self._prepare_driver_with_cookies(driver, base_url, settings.ALLJOBS_COOKIES)
            driver.get(search_url)

            wait = WebDriverWait(driver, settings.ELEMENT_WAIT_TIMEOUT)
            try:
                wait.until(EC.presence_of_element_located((By.CLASS_NAME, "job-content")))
            except TimeoutException:
                logger.warning("AllJobs page did not load properly")
                self._capture_screenshot(driver, "alljobs_timeout")
                return jobs

            time.sleep(settings.DYNAMIC_CONTENT_WAIT)
            if settings.ALLJOBS_STEALTH_MODE:
                for _ in range(5):
                    driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                    time.sleep(1.5)

            soup = BeautifulSoup(driver.page_source, "html.parser")
            job_elements = soup.find_all("div", class_="job-content")

            for job_elem in job_elements:
                try:
                    title_elem = job_elem.find("h2") or job_elem.find("a", class_="job-title")
                    title = title_elem.get_text(strip=True) if title_elem else ""
                    if not title:
                        continue

                    company_elem = job_elem.find("span", class_="company") or job_elem.find("div", class_="company-name")
                    company = company_elem.get_text(strip=True) if company_elem else "Unknown"

                    location_elem = job_elem.find("span", class_="location") or job_elem.find("div", class_="location")
                    location_text = location_elem.get_text(strip=True) if location_elem else ""

                    link_elem = job_elem.find("a", href=True)
                    source_url = ""
                    if link_elem:
                        source_url = link_elem["href"]
                        if source_url and not source_url.startswith("http"):
                            source_url = f"{base_url}{source_url}"

                    description_elem = job_elem.find("div", class_="description") or job_elem.find("p")
                    description = description_elem.get_text(strip=True) if description_elem else ""

                    job_data = {
                        "title": title,
                        "company": company,
                        "location": location_text,
                        "description": description,
                        "requirements": description,
                        "source_url": source_url,
                        "application_url": source_url,
                        "job_type": None,
                    }
                    jobs.append(self._normalize_job(job_data, "alljobs"))
                    if len(jobs) >= max_results:
                        break
                except Exception as exc:  # noqa: BLE001
                    logger.debug(f"Error parsing AllJobs listing: {exc}")
                    continue
        except Exception as exc:  # noqa: BLE001
            logger.error(f"Error scraping AllJobs: {exc}")
            if driver:
                self._capture_screenshot(driver, "alljobs_error")
        finally:
            if driver is not None:
                try:
                    driver.quit()
                except Exception:
                    pass
        return jobs

    def scrape_drushim(self, search_query: str, max_results: int = 50) -> List[Dict]:
        """Scrape jobs from Drushim (Israeli job board)."""
        jobs: List[Dict] = []
        driver: Optional[webdriver.Chrome] = None
        try:
            driver = self._get_driver()
            base_url = "https://www.drushim.co.il"
            search_url = f"{base_url}/jobs/search/{quote_plus(search_query)}/"

            self._prepare_driver_with_cookies(driver, base_url, settings.DRUSHIM_COOKIES)
            driver.get(search_url)

            wait_selector = settings.DRUSHIM_WAIT_FOR_SELECTOR or "[data-job-id]"
            wait = WebDriverWait(driver, settings.ELEMENT_WAIT_TIMEOUT)
            try:
                wait.until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, wait_selector)))
            except TimeoutException:
                logger.warning("Drushim search results did not load in time.")
                self._capture_screenshot(driver, "drushim_timeout")
                return jobs

            time.sleep(settings.DYNAMIC_CONTENT_WAIT)
            if settings.DRUSHIM_SCROLL_BEFORE_SCRAPE:
                for _ in range(6):
                    driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                    time.sleep(1.0)

            soup = BeautifulSoup(driver.page_source, "html.parser")
            cards = soup.select("[data-job-id]") or soup.select("div.job-content")

            for card in cards:
                try:
                    title_elem = card.select_one(".job-title") or card.select_one("h1, h2, h3")
                    link_elem = card.select_one("a.job-title, a[href*='/job/']")
                    if not title_elem or not link_elem:
                        continue

                    title = title_elem.get_text(strip=True)
                    source_url = link_elem["href"]
                    if source_url and not source_url.startswith("http"):
                        source_url = f"{base_url}{source_url}"

                    company_elem = card.select_one(".company-name, .job-company-name, span.company")
                    location_elem = card.select_one(".job-location, .location, span.location")
                    description_elem = card.select_one(".job-description, .job-text, p")

                    job_data = {
                        "title": title,
                        "company": company_elem.get_text(strip=True) if company_elem else "Drushim Listing",
                        "location": location_elem.get_text(strip=True) if location_elem else settings.DEFAULT_SEARCH_LOCATION,
                        "description": description_elem.get_text(strip=True) if description_elem else "",
                        "requirements": description_elem.get_text(strip=True) if description_elem else "",
                        "source_url": source_url,
                        "application_url": source_url,
                        "job_type": None,
                    }
                    jobs.append(self._normalize_job(job_data, "drushim"))
                    if len(jobs) >= max_results:
                        break
                except Exception as exc:  # noqa: BLE001
                    logger.debug(f"Failed parsing Drushim job card: {exc}")
                    continue
        except Exception as exc:  # noqa: BLE001
            logger.error(f"Error scraping Drushim: {exc}")
            if driver:
                self._capture_screenshot(driver, "drushim_error")
        finally:
            if driver is not None:
                try:
                    driver.quit()
                except Exception:
                    pass
        return jobs
    
    def scrape_jobmaster(self, search_query: str, max_results: int = 50) -> List[Dict]:
        """Scrape jobs from JobMaster (Israeli job board)."""
        jobs: List[Dict] = []

        if settings.JOBMASTER_USE_API:
            try:
                cookies = {}
                cookie_string = settings.JOBMASTER_COOKIES or ""
                if cookie_string:
                    parsed = SimpleCookie()
                    parsed.load(cookie_string)
                    cookies = {m.key: m.value for m in parsed.values()}

                payload = {"keywords": search_query, "limit": max_results}
                response = requests.post(
                    settings.JOBMASTER_API_URL,
                    json=payload,
                    cookies=cookies or None,
                    headers=self._build_headers(),
                    timeout=settings.PAGE_LOAD_TIMEOUT,
                )
                response.raise_for_status()
                data = response.json()
                for item in data.get("jobs", []):
                    title = item.get("title") or ""
                    if not title:
                        continue
                    source_url = item.get("link") or item.get("url") or ""
                    company = item.get("company") or "JobMaster Listing"
                    location = item.get("location") or item.get("area") or settings.DEFAULT_SEARCH_LOCATION
                    description = item.get("description") or item.get("snippet") or ""
                    job_data = {
                        "title": title,
                        "company": company,
                        "location": location,
                        "description": description,
                        "requirements": description,
                        "source_url": source_url,
                        "application_url": source_url,
                        "job_type": item.get("employmentType"),
                    }
                    jobs.append(self._normalize_job(job_data, "jobmaster"))
                    if len(jobs) >= max_results:
                        break
                return jobs
            except Exception as exc:  # noqa: BLE001
                logger.error(f"JobMaster API scraping failed: {exc}")
                if not settings.JOBMASTER_USE_API:
                    return jobs
                logger.warning("Falling back to HTML scraping for JobMaster.")

        driver: Optional[webdriver.Chrome] = None
        try:
            driver = self._get_driver()
            base_url = "https://www.jobmaster.co.il"
            search_url = f"{base_url}/jobs?q={quote_plus(search_query)}"

            self._prepare_driver_with_cookies(driver, base_url, settings.JOBMASTER_COOKIES)
            driver.get(search_url)

            wait = WebDriverWait(driver, settings.ELEMENT_WAIT_TIMEOUT)
            try:
                wait.until(EC.presence_of_element_located((By.CLASS_NAME, "job-item")))
            except TimeoutException:
                logger.warning("JobMaster page did not load properly")
                self._capture_screenshot(driver, "jobmaster_timeout")
                return jobs

            time.sleep(settings.DYNAMIC_CONTENT_WAIT)
            soup = BeautifulSoup(driver.page_source, "html.parser")
            job_elements = soup.find_all("div", class_="job-item")

            for job_elem in job_elements:
                try:
                    title_elem = job_elem.find("h3") or job_elem.find("a", class_="job-title")
                    title = title_elem.get_text(strip=True) if title_elem else ""
                    if not title:
                        continue

                    company_elem = job_elem.find("span", class_="company-name") or job_elem.find("div", class_="company")
                    company = company_elem.get_text(strip=True) if company_elem else "Unknown"

                    location_elem = job_elem.find("span", class_="location") or job_elem.find("div", class_="area")
                    location = location_elem.get_text(strip=True) if location_elem else ""

                    link_elem = job_elem.find("a", href=True)
                    source_url = ""
                    if link_elem:
                        source_url = link_elem["href"]
                        if source_url and not source_url.startswith("http"):
                            source_url = f"{base_url}{source_url}"

                    description_elem = job_elem.find("div", class_="job-description") or job_elem.find("p")
                    description = description_elem.get_text(strip=True) if description_elem else ""

                    job_data = {
                        "title": title,
                        "company": company,
                        "location": location,
                        "description": description,
                        "requirements": description,
                        "source_url": source_url,
                        "application_url": source_url,
                        "job_type": None,
                    }
                    jobs.append(self._normalize_job(job_data, "jobmaster"))
                    if len(jobs) >= max_results:
                        break
                except Exception as exc:  # noqa: BLE001
                    logger.debug(f"Error parsing JobMaster listing: {exc}")
                    continue
        except Exception as exc:  # noqa: BLE001
            logger.error(f"Error scraping JobMaster: {exc}")
            if driver:
                self._capture_screenshot(driver, "jobmaster_error")
        finally:
            if driver is not None:
                try:
                    driver.quit()
                except Exception:
                    pass
        return jobs

    def scrape_comeet(
        self,
        search_query: str,
        location: Optional[str] = None,
        max_results: int = 50,
    ) -> List[Dict]:
        """Scrape jobs from Comeet public listings."""
        jobs: List[Dict] = []
        session = self._get_session()
        self._apply_session_cookie(session, settings.INDEED_SESSION_COOKIE)
        location = location or settings.DEFAULT_SEARCH_LOCATION
        try:
            params = {"loc": location, "text": search_query}
            response = session.get("https://www.comeet.com/jobs", params=params, timeout=20)
            response.raise_for_status()
            match = re.search(r"window\\.__NUXT__=(\\{.*?\\});", response.text, re.DOTALL)
            if not match:
                logger.warning("Comeet page did not include expected data structure.")
                return jobs
            payload = json.loads(match.group(1))
            jobs_data = (
                payload.get("data", [{}])[0]
                .get("search", {})
                .get("jobs", [])
            )
            for item in jobs_data:
                try:
                    title = item.get("title")
                    company = item.get("company", {}).get("name")
                    source_url = item.get("url") or item.get("href")
                    if not title or not source_url:
                        continue
                    job_location = item.get("location", {}).get("name") or location
                    description = self._clean_text(item.get("snippet") or item.get("about"))
                    job_data = {
                        "title": title,
                        "company": company or "Comeet Partner",
                        "location": job_location,
                        "description": description,
                        "requirements": description,
                        "source_url": source_url,
                        "application_url": source_url,
                        "job_type": item.get("employmentType"),
                        "posted_date": item.get("postedAt") or item.get("publishedAt"),
                    }
                    jobs.append(self._normalize_job(job_data, "comeet"))
                    if len(jobs) >= max_results:
                        break
                except Exception as exc:  # noqa: BLE001
                    logger.error(f"Failed parsing Comeet job entry: {exc}")
        except RequestException as exc:
            logger.error(f"HTTP error while scraping Comeet: {exc}")
        except json.JSONDecodeError as exc:
            logger.error(f"Failed to decode Comeet payload: {exc}")
        except Exception as exc:  # noqa: BLE001
            logger.error(f"Unexpected error scraping Comeet: {exc}")
        finally:
            self._random_delay()
        return jobs

    def scrape_indeed(
        self,
        search_query: str,
        location: Optional[str] = None,
        max_results: int = 50,
    ) -> List[Dict]:
        """Scrape jobs from Indeed Israel."""
        jobs: List[Dict] = []
        session = self._get_session()
        self._apply_session_cookie(session, settings.INDEED_SESSION_COOKIE)
        location = location or settings.DEFAULT_SEARCH_LOCATION
        try:
            params = {
                "q": search_query,
                "l": location,
                "fromage": 7,
                "lang": settings.INDEED_PREFERRED_LOCALE or "en",
            }
            response = session.get("https://il.indeed.com/jobs", params=params, timeout=settings.PAGE_LOAD_TIMEOUT)
            if response.status_code == 403:
                logger.warning("Indeed responded with 403 Forbidden. Refresh session cookie or use proxy.")
                return jobs
            response.raise_for_status()

            soup = BeautifulSoup(response.text, "html.parser")
            cards = soup.select("div.job_seen_beacon, div.cardOutline")[: max_results * 2]
            for card in cards:
                try:
                    title_elem = card.select_one("h2.jobTitle span") or card.select_one("h2.jobTitle")
                    company_elem = card.select_one("span.companyName")
                    location_elem = card.select_one("div.companyLocation")
                    link_elem = card.select_one("a[data-jk], a[href*='/rc/clk']")
                    summary_elem = card.select_one("div.job-snippet")
                    posted_elem = card.select_one("span.date") or card.select_one("span.postedDate")

                    if not title_elem or not link_elem:
                        continue

                    job_key = link_elem.get("data-jk")
                    href = link_elem.get("href")
                    if job_key:
                        source_url = f"https://il.indeed.com/viewjob?jk={job_key}"
                    elif href:
                        source_url = href if href.startswith("http") else f"https://il.indeed.com{href}"
                    else:
                        continue

                    description = summary_elem.get_text(" ", strip=True) if summary_elem else ""

                    job_data = {
                        "title": title_elem.get_text(strip=True),
                        "company": company_elem.get_text(strip=True) if company_elem else "Indeed Listing",
                        "location": location_elem.get_text(strip=True) if location_elem else location,
                        "description": description,
                        "requirements": description,
                        "source_url": source_url,
                        "application_url": source_url,
                        "job_type": None,
                        "posted_date": posted_elem.get_text(strip=True) if posted_elem else None,
                    }
                    jobs.append(self._normalize_job(job_data, "indeed"))
                    if len(jobs) >= max_results:
                        break
                except Exception as exc:  # noqa: BLE001
                    logger.error(f"Failed parsing Indeed job card: {exc}")
                    continue
        except RequestException as exc:
            logger.error(f"HTTP error while scraping Indeed: {exc}")
        except Exception as exc:  # noqa: BLE001
            logger.error(f"Unexpected error scraping Indeed: {exc}")
        finally:
            self._random_delay()
        return jobs
    
    def scrape_glassdoor(self, search_query: str, location: str = "Israel", max_results: int = 50) -> List[Dict]:
        """Scrape jobs from Glassdoor"""
        jobs = []
        
        try:
            driver = self._get_driver()
            # Glassdoor scraping logic
            # Placeholder implementation
            driver.quit()
        
        except Exception as e:
            logger.error(f"Error scraping Glassdoor: {e}")
        
        return jobs
    
    def scrape_remotive(self, search_query: str, location: Optional[str] = None, max_results: int = 50) -> List[Dict]:
        """Scrape jobs from Remotive public API"""
        jobs: List[Dict] = []
        try:
            params = {"search": search_query}
            response = requests.get(
                "https://remotive.com/api/remote-jobs",
                params=params,
                headers={"User-Agent": random.choice(self.user_agents)},
                timeout=20,
            )
            response.raise_for_status()
            data = response.json()
            for job in data.get("jobs", []):
                title = job.get("title")
                company = job.get("company_name") or job.get("company")
                url = job.get("url")
                if not title or not company or not url:
                    continue
                
                candidate_location = job.get("candidate_required_location") or ""
                if location and not self._location_matches(location, candidate_location):
                    continue
                
                description = self._clean_text(job.get("description"))
                job_data = {
                    "title": title,
                    "company": company,
                    "location": candidate_location or job.get("job_type") or "Remote",
                    "description": description,
                    "requirements": description,
                    "source_url": url,
                    "application_url": url,
                    "job_type": job.get("job_type"),
                    "salary_min": None,
                    "salary_max": None,
                    "salary_currency": "USD",
                    "posted_date": job.get("publication_date"),
                }
                jobs.append(self._normalize_job(job_data, "remotive"))
                if len(jobs) >= max_results:
                    break
        except RequestException as exc:
            logger.error(f"HTTP error while scraping Remotive: {exc}")
        except Exception as exc:  # noqa: BLE001
            logger.error(f"Unexpected error scraping Remotive: {exc}")
        return jobs
    
    def scrape_arbeitnow(self, search_query: str, location: Optional[str] = None, max_results: int = 50) -> List[Dict]:
        """Scrape jobs from Arbeitnow public API"""
        jobs: List[Dict] = []
        try:
            params = {"query": search_query}
            response = requests.get(
                "https://api.arbeitnow.com/v1/job-board-api",
                params=params,
                headers={"User-Agent": random.choice(self.user_agents)},
                timeout=20,
            )
            response.raise_for_status()
            data = response.json()
            for job in data.get("data", []):
                title = job.get("title")
                company = job.get("company_name") or job.get("company")
                url = job.get("url")
                if not title or not company or not url:
                    continue
                
                job_location = job.get("location") or ""
                if isinstance(job_location, dict):
                    job_location = job_location.get("display_name") or job_location.get("raw") or ""
                if location and not self._location_matches(location, job_location):
                    continue
                
                description = self._clean_text(job.get("description"))
                job_types = job.get("job_types") or []
                job_type = job_types[0] if job_types else None
                
                job_data = {
                    "title": title,
                    "company": company,
                    "location": job_location,
                    "description": description,
                    "requirements": description,
                    "source_url": url,
                    "application_url": url,
                    "job_type": job_type,
                    "salary_min": None,
                    "salary_max": None,
                    "salary_currency": "EUR",
                    "posted_date": job.get("created_at") or job.get("updated_at"),
                }
                jobs.append(self._normalize_job(job_data, "arbeitnow"))
                if len(jobs) >= max_results:
                    break
        except RequestException as exc:
            logger.error(f"HTTP error while scraping Arbeitnow: {exc}")
        except Exception as exc:  # noqa: BLE001
            logger.error(f"Unexpected error scraping Arbeitnow: {exc}")
        return jobs

    def scrape_remoteok(self, search_query: str, location: Optional[str] = None, max_results: int = 50) -> List[Dict]:
        """Fetch jobs from RemoteOK API (public) and filter by location."""
        jobs: List[Dict] = []
        try:
            response = requests.get(
                "https://remoteok.com/api",
                headers={"User-Agent": random.choice(self.user_agents)},
                timeout=20,
            )
            response.raise_for_status()
            data = response.json()
            # First entry is metadata
            for job in data[1:]:
                title = job.get("position")
                company = job.get("company")
                if not title or not company:
                    continue

                description = self._clean_text(job.get("description"))
                job_location = job.get("location") or job.get("region") or ""

                if search_query and search_query.lower() not in (title or "").lower():
                    continue

                if location and location.lower() not in job_location.lower():
                    # Accept remote roles marked worldwide
                    if "remote" not in job_location.lower():
                        continue

                job_data = {
                    "title": title,
                    "company": company,
                    "location": job_location or "Remote",
                    "description": description,
                    "requirements": description,
                    "source_url": job.get("url"),
                    "application_url": job.get("apply_url") or job.get("url"),
                    "job_type": job.get("type"),
                    "salary_min": None,
                    "salary_max": None,
                    "salary_currency": job.get("salary_currency") or "USD",
                    "posted_date": job.get("date"),
                }
                jobs.append(self._normalize_job(job_data, "remoteok"))
                if len(jobs) >= max_results:
                    break
        except RequestException as exc:
            logger.error(f"HTTP error while scraping RemoteOK: {exc}")
        except Exception as exc:  # noqa: BLE001
            logger.error(f"Unexpected error scraping RemoteOK: {exc}")
        return jobs

    def scrape_themuse(self, search_query: str, location: Optional[str] = None, max_results: int = 50) -> List[Dict]:
        """Fetch jobs from The Muse public API."""
        jobs: List[Dict] = []
        try:
            params = {
                "page": 0,
                "location": location or "Israel",
                "category": None,
                "level": None,
                "q": search_query,
            }
            response = requests.get(
                "https://www.themuse.com/api/public/jobs",
                params=params,
                headers={"User-Agent": random.choice(self.user_agents)},
                timeout=20,
            )
            response.raise_for_status()
            data = response.json()
            for item in data.get("results", [])[:max_results]:
                title = item.get("name")
                company = (item.get("company") or {}).get("name")
                if not title or not company:
                    continue
                categories = [c.get("name") for c in item.get("categories", []) if c.get("name")]
                levels = [lvl.get("name") for lvl in item.get("levels", []) if lvl.get("name")]
                locations = [loc.get("name") for loc in item.get("locations", []) if loc.get("name")]

                location_text = ", ".join(locations) or (location or "")
                if location and not self._location_matches(location, location_text):
                    continue

                description = self._clean_text(item.get("contents"))
                job_data = {
                    "title": title,
                    "company": company,
                    "location": location_text or "Israel",
                    "description": description,
                    "requirements": description,
                    "source_url": item.get("refs", {}).get("landing_page"),
                    "application_url": item.get("refs", {}).get("landing_page"),
                    "job_type": ", ".join(categories) if categories else None,
                    "salary_min": None,
                    "salary_max": None,
                    "salary_currency": "USD",
                    "posted_date": item.get("publication_date"),
                    "required_skills": categories,
                    "required_experience": {"level": levels[0]} if levels else {},
                }
                jobs.append(self._normalize_job(job_data, "themuse"))
                if len(jobs) >= max_results:
                    break
        except RequestException as exc:
            logger.error(f"HTTP error while scraping The Muse: {exc}")
        except Exception as exc:  # noqa: BLE001
            logger.error(f"Unexpected error scraping The Muse: {exc}")
        return jobs

    def scrape_medulla(self, search_query: str, location: Optional[str] = None, max_results: int = 50) -> List[Dict]:
        """Scrape jobs from Medulla. Attempts anonymous search."""
        jobs: List[Dict] = []
        try:
            base_url = "https://www.medulla.co.il"
            search_url = f"{base_url}/?s={quote_plus(search_query)}"
            response = requests.get(
                search_url,
                headers={"User-Agent": random.choice(self.user_agents)},
                timeout=20,
            )
            response.raise_for_status()
            soup = BeautifulSoup(response.text, "html.parser")
            articles = soup.select("article")[: max_results * 2]

            for article in articles:
                try:
                    title_elem = article.find(["h2", "h3"])
                    if not title_elem:
                        continue
                    title = title_elem.get_text(strip=True)
                    link_elem = article.find("a", href=True)
                    source_url = link_elem["href"] if link_elem else ""
                    if "jobs" not in (source_url or ""):
                        continue

                    excerpt = article.find(class_="entry-summary") or article.find("p")
                    company = "Medulla Partner"
                    job_data = {
                        "title": title,
                        "company": company,
                        "location": location or settings.DEFAULT_SEARCH_LOCATION,
                        "description": excerpt.get_text(strip=True) if excerpt else "",
                        "requirements": excerpt.get_text(strip=True) if excerpt else "",
                        "source_url": source_url,
                        "application_url": source_url,
                        "job_type": None,
                    }
                    jobs.append(self._normalize_job(job_data, "medulla"))
                    if len(jobs) >= max_results:
                        break
                except Exception as exc:
                    logger.error(f"Error parsing Medulla job: {exc}")
                    continue
        except RequestException as exc:
            logger.error(f"HTTP error while scraping Medulla: {exc}")
        except Exception as exc:  # noqa: BLE001
            logger.error(f"Unexpected error scraping Medulla: {exc}")
        return jobs

    def scrape_startup_israel(self, search_query: str, location: Optional[str] = None, max_results: int = 50) -> List[Dict]:
        """Scrape jobs from Startup Israel (startup-focused board)."""
        jobs: List[Dict] = []
        try:
            base_url = "https://www.startupjobs.co.il"
            search_url = f"{base_url}/positions/?keywords={quote_plus(search_query)}"
            response = requests.get(
                search_url,
                headers={"User-Agent": random.choice(self.user_agents)},
                timeout=20,
            )
            response.raise_for_status()
            soup = BeautifulSoup(response.text, "html.parser")
            cards = soup.select("article.position, div.job-item, li.job-list-item")[: max_results * 2]

            for card in cards:
                try:
                    title_elem = card.find(["h2", "h3", "a"])
                    if not title_elem:
                        continue
                    title = title_elem.get_text(strip=True)
                    link_elem = card.find("a", href=True)
                    source_url = link_elem["href"] if link_elem else ""
                    company_elem = card.find(class_="company") or card.find("span", class_="company-name")
                    location_elem = card.find(class_="location")
                    description_elem = card.find("p")

                    job_data = {
                        "title": title,
                        "company": company_elem.get_text(strip=True) if company_elem else "Startup Israel",
                        "location": location_elem.get_text(strip=True) if location_elem else location or settings.DEFAULT_SEARCH_LOCATION,
                        "description": description_elem.get_text(strip=True) if description_elem else "",
                        "requirements": description_elem.get_text(strip=True) if description_elem else "",
                        "source_url": source_url if source_url.startswith("http") else f"{base_url}{source_url}",
                        "application_url": source_url if source_url.startswith("http") else f"{base_url}{source_url}",
                        "job_type": None,
                    }
                    jobs.append(self._normalize_job(job_data, "startup_israel"))
                    if len(jobs) >= max_results:
                        break
                except Exception as exc:
                    logger.error(f"Error parsing Startup Israel job: {exc}")
                    continue
        except RequestException as exc:
            logger.error(f"HTTP error while scraping Startup Israel: {exc}")
        except Exception as exc:  # noqa: BLE001
            logger.error(f"Unexpected error scraping Startup Israel: {exc}")
        return jobs

    def scrape_adzuna(self, search_query: str, location: Optional[str] = None, max_results: int = 50) -> List[Dict]:
        """Fetch jobs from the Adzuna API filtered to Israel."""
        jobs: List[Dict] = []
        app_id = settings.ADZUNA_APP_ID
        app_key = settings.ADZUNA_APP_KEY
        country = settings.ADZUNA_COUNTRY or "il"

        if not app_id or not app_key:
            logger.warning("Adzuna credentials not configured; skipping Adzuna scraping.")
            return jobs

        try:
            results_per_page = min(max_results, 50)
            params = {
                "what": search_query,
                "where": location or settings.DEFAULT_SEARCH_LOCATION,
                "results_per_page": results_per_page,
                "content-type": "application/json",
            }
            url = f"https://api.adzuna.com/v1/api/jobs/{country}/search/1"
            response = requests.get(
                url,
                params={
                    "app_id": app_id,
                    "app_key": app_key,
                    **params,
                },
                headers={"User-Agent": random.choice(self.user_agents)},
                timeout=20,
            )
            response.raise_for_status()
            data = response.json()
            for result in data.get("results", [])[:max_results]:
                title = result.get("title")
                company = (result.get("company") or {}).get("display_name")
                source_url = result.get("redirect_url") or result.get("adref")
                description = result.get("description") or ""
                job_location = result.get("location", {}).get("display_name") or location or settings.DEFAULT_SEARCH_LOCATION
                created = result.get("created")
                contract_time = result.get("contract_time")
                salary_min = result.get("salary_min")
                salary_max = result.get("salary_max")
                currency = result.get("currency") or "ILS"

                job_data = {
                    "title": title,
                    "company": company or "Adzuna Listing",
                    "location": job_location,
                    "description": description,
                    "requirements": description,
                    "source_url": source_url,
                    "application_url": source_url,
                    "job_type": contract_time,
                    "salary_min": salary_min,
                    "salary_max": salary_max,
                    "salary_currency": currency,
                    "posted_date": created,
                }
                jobs.append(self._normalize_job(job_data, "adzuna"))
                if len(jobs) >= max_results:
                    break
        except RequestException as exc:
            logger.error(f"HTTP error while scraping Adzuna: {exc}")
        except Exception as exc:  # noqa: BLE001
            logger.error(f"Unexpected error scraping Adzuna: {exc}")
        return jobs
    
    def _normalize_job(self, job_data: Dict, source: str) -> Dict:
        """Normalize job data from different sources"""
        description = job_data.get("description", "")
        requirements = job_data.get("requirements", "")
        combined_text = f"{description} {requirements}"
        
        # Extract skills from job description
        required_skills = self.skill_extractor.extract_skills_from_text(combined_text)
        
        # Extract experience requirements
        required_experience = self.skill_extractor.extract_experience_requirements(combined_text)
        
        # Parse posted_date if string
        posted_date = job_data.get("posted_date")
        if isinstance(posted_date, str):
            try:
                posted_date = datetime.fromisoformat(posted_date.replace('Z', '+00:00'))
            except:
                posted_date = None

        match_result = self.keyword_matcher.score_job(job_data)
        score = match_result.score
        matched_required = list(match_result.matched_required)
        matched_preferred = list(match_result.matched_preferred)
        matched_job_types = list(match_result.matched_job_types)
        matched_locations = list(match_result.matched_locations)
        excluded_terms = list(match_result.excluded_terms)

        location_text = job_data.get("location") or ""

        # Boost match score for Israeli sources if the location seems local
        if source.lower() in self.israeli_sources:
            default_location = settings.DEFAULT_SEARCH_LOCATION
            if self._location_matches(default_location, location_text) or not location_text:
                target_score = max(score, float(JOB_SEARCH_CONFIG.application.min_match_score))
                if score < target_score:
                    score = target_score
                if default_location.lower() not in [loc.lower() for loc in matched_locations]:
                    matched_locations.append(default_location)
            # Always ensure remote-friendly roles are preserved
            if not matched_locations and location_text:
                matched_locations.append(location_text)

        return {
            "title": job_data.get("title", ""),
            "company": job_data.get("company", ""),
            "location": job_data.get("location", ""),
            "description": description,
            "requirements": requirements,
            "job_type": job_data.get("job_type"),
            "salary_min": job_data.get("salary_min"),
            "salary_max": job_data.get("salary_max"),
            "salary_currency": job_data.get("salary_currency", "ILS"),
            "source": source,
            "source_url": job_data.get("url", "") or job_data.get("source_url", ""),
            "application_url": job_data.get("application_url") or job_data.get("url", ""),
            "application_email": job_data.get("application_email"),
            "posted_date": posted_date or datetime.now(),
            "required_skills": required_skills,
            "required_experience": required_experience,
            "review_status": job_data.get("review_status", "pending"),
            "reviewed_at": job_data.get("reviewed_at"),
            "reviewed_by_id": job_data.get("reviewed_by_id"),
            "match_score": score,
            "matched_required": matched_required,
            "matched_preferred": matched_preferred,
            "matched_job_types": matched_job_types,
            "matched_locations": matched_locations,
            "excluded_terms": excluded_terms,
        }

    def _location_matches(self, desired: str, candidate: Optional[str]) -> bool:
        """Return True if candidate location matches desired location or is global/remote."""
        if not desired:
            return True
        desired_lower = desired.lower()
        candidate_lower = (candidate or "").lower()

        if desired_lower in candidate_lower:
            return True

        remote_keywords = ["remote", "anywhere", "global", "worldwide", "international", "any location"]
        if any(keyword in candidate_lower for keyword in remote_keywords):
            return True

        if desired_lower == "israel":
            israel_variants = [
                "tel aviv",
                "jerusalem",
                "haifa",
                "herzliya",
                "netanya",
                "beer sheva",
                "beersheba",
                "rishon lezion",
                "ramat gan",
                "petah tikva",
                "raanana",
                "modiin",
                "ashdod",
                "rehovot",
                "israel",
                "middle east",
                "il",
                "ישראל",
                "תל אביב",
                "ירושלים",
                "חיפה",
                "הרצליה",
                "נתניה",
                "באר שבע",
                "אשדוד",
                "רמת גן",
                "פתח תקווה",
                "רעננה",
                "מודיעין",
                "רחובות",
            ]
            if any(variant in candidate_lower for variant in israel_variants):
                return True

        return False

