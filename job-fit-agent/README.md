# Job Fit Agent

An AI agent that helps me run my own job search. It answers:

- "Which jobs fit me best, and what's missing for each?"
- "What one skill would lift my fit across the most jobs, and how do I build it quickly?"
- "Do I have any blockers for the Lalamove role?"

It scores every saved job against my profile, ranks them, and then ranks my skill gaps by how much
each one would raise my fit across all jobs, with a short project for each gap.

```
my question ──▶ LangGraph agent ──tool call──▶ Spring Boot REST API ──query──▶ MongoDB
                      ▲                         FitService: fit scores,          (profile, skills, jobs)
                      │                         rankings and skill gaps                ▲
                      └──────────── JSON ◀──────────────┘                              │
                                                     importer.py: my pasted ads, Remotive, Arbeitnow
```

## What's inside

| Part | Tech | What it does |
|---|---|---|
| `api/` | Java 21, Spring Boot, Spring Data MongoDB | REST endpoints; `FitService` scores fit and ranks gaps |
| `agent/agent.py` | Python, LangGraph | Two-node graph (LLM ↔ tools) that answers in plain English |
| `agent/importer.py` + `extract.py` | Python | Loads jobs from pasted ads or free APIs and pulls out the requirements |
| `data/` | JSON | `profile.json` (me), `skills.json` (skill names, aliases, project ideas), `jobs.json` (saved jobs) |
| CI | GitHub Actions | JUnit and pytest on every push, then builds the Docker images |

## How the scoring works

`FitService` (plain Java, unit-tested):

1. Each of my skills has a level: **strong = 1.0, some = 0.6, learning = 0.3**; a skill not listed counts as 0.
2. A job's **must-have** skills count double; **nice-to-have** skills count once.
3. `score` = points I earn ÷ points possible, from 0 to 1.
4. **Blockers** are listed separately, because more skills won't fix them: a required language I don't
   speak at native or fluent level, or more years of experience than I have. Jobs with blockers rank last.
5. **Gaps**: for every job without blockers, each skill I'm short on adds `weight × (1 − my level)`.
   The total is the skill's **impact**. Biggest impact first, each with a project idea and days needed.

## Run it

You need Docker Desktop and an LLM API key (DeepSeek or any OpenAI-compatible provider).

```bash
cp .env.example .env          # then put your key in .env
docker compose up -d --build  # MongoDB loads data/*.json on first start, then the API starts

# Check the API directly
curl "http://localhost:8080/api/fit?limit=5&includeApplied=false"
curl "http://localhost:8080/api/gaps?limit=5"
curl "http://localhost:8080/api/jobs/lalamove-api-solutions/fit"

# Ask the agent
docker compose --profile agent run --rm agent python agent.py "Which jobs fit me best, and what should I build this week?"
```

## Add jobs

```bash
# A Hong Kong job ad you copied into a text file (saved to MongoDB and to data/jobs.json)
docker compose --profile agent run --rm agent python importer.py text \
  --file /data/ads/my-ad.txt --title "Graduate Engineer" --company "Acme HK" --url "https://..."

# Free online sources (mostly remote and international roles; saved to MongoDB only)
docker compose --profile agent run --rm agent python importer.py remotive --search python --limit 20
docker compose --profile agent run --rm agent python importer.py arbeitnow --search python --limit 20

# Add --dry-run (right after importer.py) to see what would be saved first
```

Put your ad text files in `data/ads/` so the container can read them at `/data/ads/`.

**Data sources and their terms.** Job data from [Remotive](https://remotive.com) and
[Arbeitnow](https://www.arbeitnow.com) comes from their free public APIs. Every imported job keeps
its original URL and `source`, so the link back to the source stays with it. Remotive asks for at
most four fetches a day and no republishing; this project only stores jobs locally for personal use.

## Update my profile

Edit `data/profile.json` when I learn something (for example, set `"Docker"` to `"some"` after
building this repo), then reload:

```bash
docker compose --profile agent run --rm agent python importer.py seed
```

The rankings and gaps update straight away. Only add skills I can back up with evidence.

## API

| Method | Path | What it returns |
|---|---|---|
| GET | `/api/profile` | my profile |
| GET | `/api/jobs` · `/api/jobs?skill=Docker` | saved jobs, or jobs that ask for a skill |
| GET | `/api/jobs/{id}` | one job, or 404 |
| GET | `/api/jobs/{id}/fit` | my fit for one job |
| GET | `/api/fit?limit=10&includeApplied=false` | jobs ranked by fit (400 if limit is not 1–100) |
| GET | `/api/gaps?limit=10` | skill gaps ranked by impact, with a project for each |

## Tests

```bash
cd api && mvn test                                     # FitService unit tests + MockMvc controller tests
cd agent && pip install -r requirements.txt && pytest  # extraction, importer, tools, and the graph with a fake LLM
```

No API key, database or internet connection is needed for either test suite.

## Using Azure OpenAI instead

In `agent/agent.py`, replace `ChatOpenAI(...)` with:

```python
from langchain_openai import AzureChatOpenAI
AzureChatOpenAI(azure_deployment="your-deployment", api_version="2024-10-21", temperature=0)
```

and set `AZURE_OPENAI_API_KEY` and `AZURE_OPENAI_ENDPOINT`.

## Ideas to extend

- Let the LLM read a job ad and fill in requirements the keyword matcher misses
- `PATCH /api/jobs/{id}` to mark a job as applied from the agent (ask before changing anything)
- A small React page that shows the ranking and gaps
- A weekly scheduled import that flags new jobs scoring above 0.6
