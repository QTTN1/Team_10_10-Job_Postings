"""End-to-end check of a running JobGuard stack. Standard library only.

    docker compose up -d            # or start the API and frontend natively
    python -m scripts.smoke_test    # prints PASS/FAIL for each step, exits non-zero on failure

Options: --api http://localhost:8000   --site http://localhost:3000   --no-site
"""
import argparse
import json
import sys
import urllib.error
import urllib.request

EXAMPLE = (
    "Earn $4,500 per week with no experience required. URGENT HIRING, limited positions "
    "available, apply today!!! Our team needs motivated people to process online orders from "
    "home. To secure your position you will need to pay a one-time $150 registration fee. "
    "Contact our recruiter on a free email address to begin."
)


def validate_assessment(payload):
    """Return a list of problems with an /assess response (empty list = looks right)."""
    problems = []
    nlp = (payload.get("predictions") or {}).get("nlp")
    if not nlp:
        return ["no NLP prediction in the response"]
    if not isinstance(nlp.get("score"), (int, float)) or not 0 <= nlp["score"] <= 1:
        problems.append("NLP score is missing or not between 0 and 1")
    if not isinstance(nlp.get("threshold"), (int, float)):
        problems.append("NLP threshold is missing")
    if not isinstance(nlp.get("flagged"), bool):
        problems.append("NLP flagged value is not true/false")
    explanation = payload.get("explanation") or {}
    if not explanation.get("summary"):
        problems.append("explanation summary is missing")
    if not isinstance(payload.get("evidence"), list):
        problems.append("evidence is not a list")
    return problems


def request(url, body=None, timeout=300):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return response.status, response.read().decode()


def step(name, ok, detail=""):
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  ({detail})" if detail else ""))
    return ok


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--api", default="http://localhost:8000")
    parser.add_argument("--site", default="http://localhost:3000")
    parser.add_argument("--no-site", action="store_true", help="skip the frontend checks")
    args = parser.parse_args()
    results = []

    try:
        status, body = request(f"{args.api}/health", timeout=10)
        results.append(step("API health", status == 200 and json.loads(body).get("status") == "ok"))
    except (urllib.error.URLError, OSError) as exc:
        results.append(step("API health", False, f"cannot reach {args.api}: {exc}"))
        return 1  # nothing else can work

    try:
        status, body = request(f"{args.api}/assess", {"description": EXAMPLE})
        payload = json.loads(body)
        problems = validate_assessment(payload)
        mode = (payload.get("explanation") or {}).get("mode", "unknown")
        results.append(step("/assess returns a valid assessment", not problems, "; ".join(problems)))
        print(f"      explanation mode: {mode}"
              + ("  (plain summary: Ollama was not used)" if mode == "deterministic" else ""))
    except urllib.error.HTTPError as exc:
        hint = " (model files or search index missing?)" if exc.code == 503 else ""
        results.append(step("/assess returns a valid assessment", False, f"HTTP {exc.code}{hint}"))
    except (urllib.error.URLError, OSError, ValueError) as exc:
        results.append(step("/assess returns a valid assessment", False, str(exc)))

    if not args.no_site:
        try:
            status, page = request(f"{args.site}/", timeout=15)
            results.append(step("frontend page loads", status == 200 and 'id="root"' in page))
            status, body = request(f"{args.site}/health", timeout=15)
            results.append(step("frontend reaches the API", status == 200))
        except (urllib.error.URLError, OSError) as exc:
            results.append(step("frontend page loads", False, str(exc)))

    print("\nALL CHECKS PASSED" if all(results) else "\nSOME CHECKS FAILED")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
