"""
Utility script to export browser cookies for configured job boards.

Usage (run on host machine with access to Chrome/Firefox profiles):
    python backend/scripts/get_cookies.py --output cookies.env
"""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import Dict

import browser_cookie3

TARGET_SITES = {
    "ALLJOBS_COOKIES": "alljobs.co.il",
    "DRUSHIM_COOKIES": "drushim.co.il",
    "JOBMASTER_COOKIES": "jobmaster.co.il",
    "INDEED_SESSION_COOKIE": "indeed.com",
    "LINKEDIN_COOKIES": "linkedin.com",
}


def collect_cookies(domain: str) -> Dict[str, str]:
    """Collect cookies for a given domain from available browsers."""
    cookies: Dict[str, str] = {}
    for extractor in (browser_cookie3.chrome, browser_cookie3.firefox, browser_cookie3.edge):
        try:
            jar = extractor(domain_name=domain)
            for cookie in jar:
                cookies[cookie.name] = cookie.value
            if cookies:
                break
        except Exception:  # pragma: no cover - best effort
            continue
    return cookies


def main() -> None:
    parser = argparse.ArgumentParser(description="Export browser cookies for job sites.")
    parser.add_argument("--output", default="cookies.env", help="Destination file for env entries.")
    args = parser.parse_args()

    output_path = Path(args.output)
    lines = []
    for env_key, domain in TARGET_SITES.items():
        values = collect_cookies(domain)
        if not values:
            lines.append(f"# {env_key}=  # No cookies found for {domain}")
            continue
        cookie_str = "; ".join(f"{k}={v}" for k, v in values.items())
        lines.append(f'{env_key}="{cookie_str}"')

    output_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Saved cookie entries to {output_path}")
    print("Copy relevant lines into your .env file before running the scraper.")


if __name__ == "__main__":
    main()

