"""Local per-account quota and deduplication for verified browser actions."""

import argparse
from contextlib import closing
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
import sqlite3
import sys
from urllib.parse import urlsplit


BEIJING = timezone(timedelta(hours=8))
JOB_PATH = re.compile(r"/job_detail/([A-Za-z0-9_~-]{10,128})\.html")
SCHEMA = """
CREATE TABLE IF NOT EXISTS outreach (
    account TEXT NOT NULL,
    job_id TEXT NOT NULL,
    day TEXT NOT NULL,
    city TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('pending', 'sent')),
    PRIMARY KEY (account, job_id)
);
CREATE UNIQUE INDEX IF NOT EXISTS one_pending_per_account
ON outreach (account) WHERE status = 'pending';
"""


def load_config(path):
    config = json.loads(path.read_text(encoding="utf-8"))
    account = config["account_id"]
    cities = config["city_limits"]
    if not isinstance(account, str) or not account.strip():
        raise ValueError("account_id must be a non-empty string")
    if not isinstance(cities, dict) or not cities:
        raise ValueError("city_limits must map cities to quotas")
    for field in ("daily_limit", "keep_available", "company_min_employees"):
        value = config[field]
        minimum = 1 if field == "daily_limit" else 0
        if type(value) is not int or value < minimum:
            raise ValueError(f"invalid {field}")
    if any(type(limit) is not int or limit < 1 for limit in cities.values()):
        raise ValueError("city limits must be positive integers")
    return config


def job_id(url):
    parsed = urlsplit(url)
    match = JOB_PATH.fullmatch(parsed.path)
    if parsed.scheme != "https" or parsed.netloc.lower() not in {
        "www.zhipin.com", "zhipin.com"
    } or not match:
        raise ValueError("expected a BOSS 直聘 HTTPS job detail URL")
    return match.group(1)


def report(db, account, day):
    counts = dict(db.execute(
        """SELECT city, COUNT(*) FROM outreach
           WHERE account = ? AND day = ? AND status = 'sent' GROUP BY city""",
        (account, day),
    ))
    pending = db.execute(
        """SELECT job_id, city, day FROM outreach
           WHERE account = ? AND status = 'pending'""",
        (account,),
    ).fetchone()
    unresolved = dict(pending) if pending else None
    if unresolved:
        unresolved["url"] = f"https://www.zhipin.com/job_detail/{unresolved['job_id']}.html"
    return {"day": day, "sent": sum(counts.values()), "cities": counts, "pending": unresolved}


def reserve(db, config, account, day, args):
    identifier = job_id(args.url)
    state = report(db, account, day)
    if state["pending"]:
        return {"result": "pending_exists", **state}
    if db.execute(
        "SELECT 1 FROM outreach WHERE account = ? AND job_id = ?", (account, identifier)
    ).fetchone():
        return {"result": "already_sent"}
    limit = config["city_limits"].get(args.city)
    if limit is None:
        return {"result": "city_not_configured"}
    if args.company_lower_bound < config["company_min_employees"]:
        return {"result": "company_too_small_or_unknown"}
    if state["sent"] >= config["daily_limit"]:
        return {"result": "daily_limit"}
    if state["cities"].get(args.city, 0) >= limit:
        return {"result": "city_limit"}
    if args.remaining is not None and args.remaining <= config["keep_available"]:
        return {"result": "reserved_platform_quota"}
    db.execute("INSERT INTO outreach VALUES (?, ?, ?, ?, 'pending')",
               (account, identifier, day, args.city))
    return {"result": "reserved", "job_id": identifier}


def resolve(db, account, args):
    identifier = job_id(args.url)
    row = db.execute(
        "SELECT status FROM outreach WHERE account = ? AND job_id = ?", (account, identifier)
    ).fetchone()
    if not row:
        return {"result": "no_reservation"}
    if row["status"] == "sent":
        return {"result": "already_sent"}
    if args.action == "sent":
        db.execute("UPDATE outreach SET status = 'sent' WHERE account = ? AND job_id = ?",
                   (account, identifier))
        return {"result": "confirmed"}
    db.execute("DELETE FROM outreach WHERE account = ? AND job_id = ?", (account, identifier))
    return {"result": "released"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--db", type=Path, default=Path(".local/outreach.sqlite3"))
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("status")
    candidate = commands.add_parser("reserve")
    candidate.add_argument("url")
    candidate.add_argument("--city", required=True)
    candidate.add_argument("--company-lower-bound", type=int, required=True)
    candidate.add_argument("--remaining", type=int)
    commands.add_parser("sent", help="record UI evidence that the reserved greeting was sent").add_argument("url")
    commands.add_parser("release", help="clear pending only after confirming it was never sent").add_argument("url")
    args = parser.parse_args()
    try:
        config = load_config(args.config)
        args.db.parent.mkdir(parents=True, exist_ok=True)
        day = datetime.now(BEIJING).date().isoformat()
        account = config["account_id"]
        with closing(sqlite3.connect(args.db, timeout=10)) as db:
            db.row_factory = sqlite3.Row
            db.executescript(SCHEMA)
            with db:
                db.execute("BEGIN IMMEDIATE")
                if args.action == "status":
                    result = report(db, account, day)
                elif args.action == "reserve":
                    result = reserve(db, config, account, day, args)
                else:
                    result = resolve(db, account, args)
        print(json.dumps(result, ensure_ascii=False))
    except (OSError, KeyError, TypeError, ValueError, sqlite3.Error) as error:
        print(json.dumps({"error": str(error)}, ensure_ascii=False), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
