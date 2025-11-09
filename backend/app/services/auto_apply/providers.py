"""Concrete auto-apply providers leveraging Playwright for browser automation."""
from __future__ import annotations

import contextlib
import os
import time
from typing import Dict, List, Optional

from loguru import logger
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright

from app.models.job import Job
from app.models.user import User
from app.services.auto_apply.base import AutoApplyProvider
from app.services.application_types import ApplicationResult


class PlaywrightProvider(AutoApplyProvider):
    """Base helper for providers that rely on Playwright."""

    provider_name = "generic"

    def _launch(self):
        playwright = sync_playwright().start()
        browser = playwright.chromium.launch(headless=self.assets.headless)
        context = browser.new_context(user_agent=self.assets.user_agent or None)
        page = context.new_page()
        page.set_default_timeout(self.assets.page_load_timeout * 1000)
        return playwright, browser, context, page

    def _close(self, playwright, browser, context):
        with contextlib.suppress(Exception):
            context.close()
        with contextlib.suppress(Exception):
            browser.close()
        with contextlib.suppress(Exception):
            playwright.stop()

    def _set_cookies(self, context, raw_cookie: Optional[str], domain: str):
        if not raw_cookie:
            return
        cookies: List[Dict] = []
        for pair in raw_cookie.split(";"):
            if "=" not in pair:
                continue
            name, value = pair.strip().split("=", 1)
            cookies.append(
                {
                    "name": name.strip(),
                    "value": value.strip(),
                    "domain": domain,
                    "path": "/",
                    "httpOnly": False,
                    "secure": False,
                }
            )
        if cookies:
            context.add_cookies(cookies)

    def _fill_contact_fields(self, page, user: User):
        full_name = user.full_name or ""
        email = user.email or ""
        phone = user.phone or ""

        selectors = {
            "name": [
                "input[name*='name']",
                "input[name='applicant.name']",
                "input[id*='name']",
            ],
            "email": [
                "input[type='email']",
                "input[name*='email']",
            ],
            "phone": [
                "input[type='tel']",
                "input[name*='phone']",
                "input[id*='phone']",
            ],
        }

        for selector in selectors["name"]:
            if page.query_selector(selector):
                page.fill(selector, full_name)
                break
        for selector in selectors["email"]:
            if page.query_selector(selector):
                page.fill(selector, email)
                break
        for selector in selectors["phone"]:
            if phone and page.query_selector(selector):
                page.fill(selector, phone)
                break

    def _upload_cv(self, page):
        if not self.assets.cv_path or not os.path.exists(self.assets.cv_path):
            return False
        file_inputs = page.query_selector_all("input[type='file']")
        uploaded = False
        for input_el in file_inputs:
            try:
                input_el.set_input_files(self.assets.cv_path)
                uploaded = True
            except PlaywrightTimeoutError:
                continue
        return uploaded

    def _try_submit(self, page, button_labels: List[str]) -> bool:
        for label in button_labels:
            locator = page.locator(f"button:has-text('{label}')")
            if locator.count():
                locator.first.click()
                return True
        # fallback search for input submit
        submit_locators = page.locator("input[type='submit']")
        if submit_locators.count():
            submit_locators.first.click()
            return True
        return False


class LinkedInAutoApplyProvider(PlaywrightProvider):
    provider_name = "linkedin"

    def apply(self, job: Job, user: User) -> ApplicationResult:
        credentials = self.credentials
        email = credentials.get("email")
        password = credentials.get("password")
        if not email or not password:
            return self._build_result(job, False, "LinkedIn credentials are not configured")

        playwright, browser, context, page = self._launch()
        try:
            self.info("Logging into LinkedIn")
            page.goto("https://www.linkedin.com/login")
            page.fill("input#username", email)
            page.fill("input#password", password)
            page.click("button[type='submit']")
            page.wait_for_load_state("networkidle")

            if "linkedin.com/feed" not in page.url and "checkpoint" in page.url:
                return self._build_result(job, False, "LinkedIn requested checkpoint verification")

            target_url = job.application_url or job.source_url
            if not target_url:
                return self._build_result(job, False, "Missing LinkedIn job URL")

            self.info("Opening job posting", url=target_url)
            page.goto(target_url, wait_until="networkidle")

            try:
                page.wait_for_selector("button:has-text('Easy Apply')", timeout=5000)
            except PlaywrightTimeoutError:
                return self._build_result(job, False, "Easy Apply button not found on LinkedIn posting")

            page.click("button:has-text('Easy Apply')")
            time.sleep(1)

            # Fill wizard steps
            for _ in range(4):
                with contextlib.suppress(Exception):
                    self._fill_contact_fields(page, user)
                    self._upload_cv(page)
                    if self._try_submit(page, ["Submit application", "Submit", "Continue", "Next"]):
                        time.sleep(1.2)
                if page.locator("button:has-text('Review')").count():
                    page.click("button:has-text('Review')")
                if page.locator("button:has-text('Submit application')").count():
                    page.click("button:has-text('Submit application')")
                    break

            if page.locator("div:has-text('application submitted')").count():
                return self._build_result(job, True, "LinkedIn Easy Apply submitted", confirmation=page.url)

            if page.locator("button:has-text('Submitted')").count():
                return self._build_result(job, True, "LinkedIn application submitted", confirmation=page.url)

            return self._build_result(job, True, "LinkedIn Easy Apply completed (unconfirmed)", confirmation=page.url)
        except PlaywrightTimeoutError as exc:
            return self._build_result(job, False, f"LinkedIn timeout: {exc}")
        except Exception as exc:  # noqa: BLE001
            logger.exception("LinkedIn auto-apply failed")
            return self._build_result(job, False, f"LinkedIn automation failed: {exc}")
        finally:
            self._close(playwright, browser, context)


class AllJobsAutoApplyProvider(PlaywrightProvider):
    provider_name = "alljobs"

    def apply(self, job: Job, user: User) -> ApplicationResult:
        target_url = job.application_url or job.source_url
        if not target_url:
            return self._build_result(job, False, "Missing AllJobs URL")

        playwright, browser, context, page = self._launch()
        try:
            self._set_cookies(context, self.credentials.get("cookies"), ".alljobs.co.il")
            self.info("Opening AllJobs posting", url=target_url)
            page.goto(target_url, wait_until="domcontentloaded")
            self._fill_contact_fields(page, user)
            uploaded = self._upload_cv(page)
            submitted = self._try_submit(page, ["שלח", "שליחת קורות חיים", "Apply", "Submit"])
            if submitted:
                return self._build_result(
                    job,
                    True,
                    "AllJobs form submitted automatically",
                    confirmation=page.url,
                )
            message = "AllJobs form opened; manual submit required"
            if uploaded:
                message += " (CV uploaded)"
            return self._build_result(job, False, message)
        except PlaywrightTimeoutError as exc:
            return self._build_result(job, False, f"AllJobs timeout: {exc}")
        except Exception as exc:  # noqa: BLE001
            logger.exception("AllJobs auto-apply failed")
            return self._build_result(job, False, f"AllJobs automation failed: {exc}")
        finally:
            self._close(playwright, browser, context)


class DrushimAutoApplyProvider(PlaywrightProvider):
    provider_name = "drushim"

    def apply(self, job: Job, user: User) -> ApplicationResult:
        target_url = job.application_url or job.source_url
        if not target_url:
            return self._build_result(job, False, "Missing Drushim URL")

        playwright, browser, context, page = self._launch()
        try:
            self._set_cookies(context, self.credentials.get("cookies"), ".drushim.co.il")
            page.goto(target_url, wait_until="domcontentloaded")
            self._fill_contact_fields(page, user)
            uploaded = self._upload_cv(page)
            submitted = self._try_submit(page, ["שלח", "Submit", "Send", "שליחת קורות חיים"])
            if submitted:
                return self._build_result(job, True, "Drushim application submitted", confirmation=page.url)
            message = "Drushim form opened; manual submit required"
            if uploaded:
                message += " (CV uploaded)"
            return self._build_result(job, False, message)
        except PlaywrightTimeoutError as exc:
            return self._build_result(job, False, f"Drushim timeout: {exc}")
        except Exception as exc:  # noqa: BLE001
            logger.exception("Drushim auto-apply failed")
            return self._build_result(job, False, f"Drushim automation failed: {exc}")
        finally:
            self._close(playwright, browser, context)


class JobMasterAutoApplyProvider(PlaywrightProvider):
    provider_name = "jobmaster"

    def apply(self, job: Job, user: User) -> ApplicationResult:
        target_url = job.application_url or job.source_url
        if not target_url:
            return self._build_result(job, False, "Missing JobMaster URL")

        playwright, browser, context, page = self._launch()
        try:
            self._set_cookies(context, self.credentials.get("cookies"), ".jobmaster.co.il")
            page.goto(target_url, wait_until="domcontentloaded")
            self._fill_contact_fields(page, user)
            uploaded = self._upload_cv(page)
            submitted = self._try_submit(page, ["שלח קורות חיים", "Submit", "Apply", "שלח"])
            if submitted:
                return self._build_result(job, True, "JobMaster application submitted", confirmation=page.url)
            message = "JobMaster form opened; manual submit required"
            if uploaded:
                message += " (CV uploaded)"
            return self._build_result(job, False, message)
        except PlaywrightTimeoutError as exc:
            return self._build_result(job, False, f"JobMaster timeout: {exc}")
        except Exception as exc:  # noqa: BLE001
            logger.exception("JobMaster auto-apply failed")
            return self._build_result(job, False, f"JobMaster automation failed: {exc}")
        finally:
            self._close(playwright, browser, context)


class ComeetAutoApplyProvider(PlaywrightProvider):
    provider_name = "comeet"

    def apply(self, job: Job, user: User) -> ApplicationResult:
        target_url = job.application_url or job.source_url
        if not target_url:
            return self._build_result(job, False, "Missing Comeet job URL")

        playwright, browser, context, page = self._launch()
        try:
            page.goto(target_url, wait_until="domcontentloaded")
            self._fill_contact_fields(page, user)
            uploaded = self._upload_cv(page)
            submitted = self._try_submit(page, ["Submit", "Send application", "Apply"])
            if submitted:
                return self._build_result(job, True, "Comeet application submitted", confirmation=page.url)
            message = "Comeet application page opened; manual submit required"
            if uploaded:
                message += " (CV uploaded)"
            return self._build_result(job, False, message)
        except PlaywrightTimeoutError as exc:
            return self._build_result(job, False, f"Comeet timeout: {exc}")
        except Exception as exc:  # noqa: BLE001
            logger.exception("Comeet auto-apply failed")
            return self._build_result(job, False, f"Comeet automation failed: {exc}")
        finally:
            self._close(playwright, browser, context)


class IndeedAutoApplyProvider(PlaywrightProvider):
    provider_name = "indeed"

    def apply(self, job: Job, user: User) -> ApplicationResult:
        target_url = job.application_url or job.source_url
        if not target_url:
            return self._build_result(job, False, "Missing Indeed URL")

        playwright, browser, context, page = self._launch()
        try:
            self._set_cookies(context, self.credentials.get("session_cookie"), ".indeed.com")
            page.goto(target_url, wait_until="domcontentloaded")
            if page.locator("button:has-text('Apply Now')").count():
                page.click("button:has-text('Apply Now')")
                page.wait_for_load_state("networkidle")
            self._fill_contact_fields(page, user)
            uploaded = self._upload_cv(page)
            submitted = self._try_submit(page, ["Submit", "Apply", "Send"])
            if submitted:
                return self._build_result(job, True, "Indeed application submitted", confirmation=page.url)
            message = "Indeed application opened; manual submit required"
            if uploaded:
                message += " (CV uploaded)"
            return self._build_result(job, False, message)
        except PlaywrightTimeoutError as exc:
            return self._build_result(job, False, f"Indeed timeout: {exc}")
        except Exception as exc:  # noqa: BLE001
            logger.exception("Indeed auto-apply failed")
            return self._build_result(job, False, f"Indeed automation failed: {exc}")
        finally:
            self._close(playwright, browser, context)


class GenericAutoApplyProvider(PlaywrightProvider):
    """Fallback provider when no specialised automation exists."""

    provider_name = "generic"

    def apply(self, job: Job, user: User) -> ApplicationResult:
        target_url = job.application_url or job.source_url
        if not target_url:
            return self._build_result(job, False, "No application URL available")

        playwright, browser, context, page = self._launch()
        try:
            page.goto(target_url, wait_until="domcontentloaded")
            self._fill_contact_fields(page, user)
            uploaded = self._upload_cv(page)
            submitted = self._try_submit(page, ["Submit", "Apply", "Send", "שלח"])
            if submitted:
                return self._build_result(job, True, "Generic form submitted", confirmation=page.url)
            message = "Opened application page; manual review necessary"
            if uploaded:
                message += " (CV uploaded)"
            return self._build_result(job, False, message)
        except PlaywrightTimeoutError as exc:
            return self._build_result(job, False, f"Generic provider timeout: {exc}")
        except Exception as exc:  # noqa: BLE001
            logger.exception("Generic auto-apply failed")
            return self._build_result(job, False, f"Generic automation failed: {exc}")
        finally:
            self._close(playwright, browser, context)

