"""Load jobs into MongoDB.

  python importer.py seed                              reload data/*.json (profile, skills, jobs)
  python importer.py text --file ad.txt --title "..." --company "..." --url "..."
                                                       add a job ad you copied (e.g. a Hong Kong role)
  python importer.py remotive --search python --limit 20
  python importer.py arbeitnow --search python --limit 20
Add --dry-run to any command to print what would be saved instead of saving it.

Free sources and their terms:
  Remotive  https://remotive.com/api/remote-jobs   no key; at most 4 fetches a day; credit Remotive and
            link back to each job (we keep the job URL and set source="remotive"); don't republish.
  Arbeitnow https://www.arbeitnow.com/api/job-board-api   no key; mostly Europe and remote; link back.
Both are mostly remote/international roles. For Hong Kong roles, use the "text" command.
"""
import argparse
import json
import os
import re
import sys

import requests

from extract import DATA_DIR, clean, extract, load_skills

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017/jobfit")
TIMEOUT = 30


def slug(*parts: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", " ".join(p for p in parts if p).lower()).strip("-")[:80]


def make_job(*, job_id, title, company, location, source, url, description, skills, level="", employment_type=""):
    req = extract(description, skills)
    return {"_id": job_id, "title": title, "company": company, "location": location, "source": source,
            "url": url, "level": level, "employmentType": employment_type, "salaryMin": 0, "salaryMax": 0,
            "status": "to apply", **req}


def from_remotive(search: str, limit: int, skills: list[dict]) -> list[dict]:
    params = {"search": search, "limit": limit} if search else {"limit": limit}
    data = requests.get("https://remotive.com/api/remote-jobs", params=params, timeout=TIMEOUT).json()
    return [make_job(job_id=f"remotive-{j['id']}", title=j["title"], company=j["company_name"],
                     location=j.get("candidate_required_location", "Remote"), source="remotive",
                     url=j["url"], description=j.get("description", ""), skills=skills,
                     employment_type=j.get("job_type", ""))
            for j in data.get("jobs", [])[:limit]]


def from_arbeitnow(search: str, limit: int, skills: list[dict]) -> list[dict]:
    data = requests.get("https://www.arbeitnow.com/api/job-board-api", timeout=TIMEOUT).json()
    rows = data.get("data", [])
    if search:
        rows = [r for r in rows if search.lower() in (r.get("title", "") + clean(r.get("description", ""))).lower()]
    return [make_job(job_id=f"arbeitnow-{r['slug']}", title=r["title"], company=r["company_name"],
                     location=r.get("location", ""), source="arbeitnow", url=r["url"],
                     description=r.get("description", ""), skills=skills,
                     employment_type=", ".join(r.get("job_types", [])))
            for r in rows[:limit]]


def save(collection: str, docs: list[dict]) -> None:
    from pymongo import MongoClient, ReplaceOne  # imported here so tests don't need a database

    db = MongoClient(MONGODB_URI).get_default_database()
    if docs:
        db[collection].bulk_write([ReplaceOne({"_id": d["_id"]}, d, upsert=True) for d in docs])
    print(f"Saved {len(docs)} document(s) to {collection}")


def append_to_jobs_json(job: dict) -> None:
    path = DATA_DIR / "jobs.json"
    jobs = [j for j in json.loads(path.read_text(encoding="utf-8")) if j["_id"] != job["_id"]]
    jobs.append(job)
    path.write_text(json.dumps(jobs, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dry-run", action="store_true")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("seed")
    t = sub.add_parser("text")
    t.add_argument("--file", required=True)
    t.add_argument("--title", required=True)
    t.add_argument("--company", required=True)
    t.add_argument("--url", default="")
    t.add_argument("--location", default="Hong Kong")
    for name in ("remotive", "arbeitnow"):
        p = sub.add_parser(name)
        p.add_argument("--search", default="")
        p.add_argument("--limit", type=int, default=20)
    args = parser.parse_args(argv)

    skills = load_skills()
    if args.command == "seed":
        for collection in ("profile", "skills", "jobs"):
            docs = json.loads((DATA_DIR / f"{collection}.json").read_text(encoding="utf-8"))
            print(f"{collection}: {len(docs)}") if args.dry_run else save(collection, docs)
        return 0

    if args.command == "text":
        with open(args.file, encoding="utf-8") as f:
            text = f.read()
        jobs = [make_job(job_id=slug(args.company, args.title), title=args.title, company=args.company,
                         location=args.location, source="manual", url=args.url, description=text, skills=skills)]
    elif args.command == "remotive":
        jobs = from_remotive(args.search, args.limit, skills)
    else:
        jobs = from_arbeitnow(args.search, args.limit, skills)

    if args.dry_run:
        print(json.dumps(jobs, indent=2, ensure_ascii=False))
        return 0
    save("jobs", jobs)
    if args.command == "text":
        append_to_jobs_json(jobs[0])   # keep your own ads in the repo; online-source jobs stay in the DB only
    return 0


if __name__ == "__main__":
    sys.exit(main())
