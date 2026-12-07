import csv
import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed

INPUT_CSV = "oman_fawtara_leads.csv"
REJECTED_CSV = "rejected_leads.csv"

EMAIL_PATTERN = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")


def check_domain_mx(domain: str) -> bool:
    try:
        res = subprocess.run(
            ["nslookup", "-type=mx", domain],
            capture_output=True,
            text=True,
            timeout=6,
        )
        output = (res.stdout + "\n" + res.stderr).lower()
        return "mail exchanger" in output or "mx preference" in output
    except Exception:
        return False


def verify_all_leads():
    if not os.path.exists(INPUT_CSV):
        print(f"'{INPUT_CSV}' nahi mili!")
        return

    with open(INPUT_CSV, "r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))

    print(f"Total rows loaded: {len(rows)} — Checking MX mail servers...")

    unique_rows = []
    seen = set()
    domains = set()

    for r in rows:
        em = r.get("Email", "").strip().lower()
        if not em or em in seen or not EMAIL_PATTERN.match(em):
            continue
        seen.add(em)
        r["Email"] = em
        unique_rows.append(r)
        domains.add(em.split("@")[1])

    domain_status = {}
    with ThreadPoolExecutor(max_workers=20) as ex:
        futures = {ex.submit(check_domain_mx, d): d for d in domains}
        for fut in as_completed(futures):
            d = futures[fut]
            domain_status[d] = fut.result()

    verified = []
    rejected = []

    for r in unique_rows:
        dom = r["Email"].split("@")[1]
        if domain_status.get(dom, False):
            verified.append(r)
        else:
            rejected.append(r)

    cols = ["Company_Name", "Sector", "City", "Email", "Website", "Status", "Sent_Date"]
    with open(INPUT_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(verified)

    if rejected:
        with open(REJECTED_CSV, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            w.writerows(rejected)

    print("\nVerification Complete!")
    print(f"  Verified & Mail-Server Active: {len(verified)} emails (saved in '{INPUT_CSV}')")
    print(f"  Dead/No-MX Domains Removed:    {len(rejected)} emails")


if __name__ == "__main__":
    verify_all_leads()