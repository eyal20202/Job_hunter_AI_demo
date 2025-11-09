"""
Quick setup helper for the job scraper environment.

Usage:
    python backend/scripts/quick_setup.py --env .env
"""
from __future__ import annotations

import argparse
import secrets
from pathlib import Path

ENV_TEMPLATE = Path("env.template")


def ensure_env(env_path: Path) -> None:
    if env_path.exists():
        print(f"{env_path} already exists. Skipping creation.")
        return
    if not ENV_TEMPLATE.exists():
        raise FileNotFoundError(f"Missing {ENV_TEMPLATE}.")

    content = ENV_TEMPLATE.read_text(encoding="utf-8")
    # Generate a secret key if template contains placeholder
    secret = secrets.token_urlsafe(32)
    content = content.replace("SECRET_KEY=", f"SECRET_KEY={secret}")
    env_path.write_text(content, encoding="utf-8")
    print(f"Created {env_path} from template.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Bootstrap environment files.")
    parser.add_argument("--env", default=".env", help="Path to .env file to create.")
    args = parser.parse_args()

    env_path = Path(args.env)
    ensure_env(env_path)
    print("Next steps:")
    print("  1. Fill in cookie values using `python backend/scripts/get_cookies.py`.")
    print("  2. Restart docker services to reload environment variables.")


if __name__ == "__main__":
    main()

