import csv
import os
import random
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urlparse
import requests
import urllib3
from bs4 import BeautifulSoup

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

OUTPUT_CSV = "oman_fawtara_leads.csv"
TARGET_LEAD_COUNT = 225

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

TOP_OMAN_COMPANIES = [
    ("Galfar Engineering & Contracting SAOG", "Oil & Gas EPC", "Muscat", "galfar.com"),
    ("Special Technical Services LLC (STS)", "Oil & Gas EPC", "Muscat", "stsoman.com"),
    ("Sarooj Construction Company LLC", "Infrastructure EPC", "Muscat", "sarooj.com"),
    ("The Oman Construction Company (TOCO)", "Oil & Gas EPC", "Muscat", "toco.com.om"),
    ("Arabian Industries LLC", "Oil & Gas Manufacturing", "Muscat", "arabian-industries.net"),
    ("Al Turki Enterprises LLC", "Construction & Industrial", "Muscat", "alturki.com"),
    ("Bahwan Engineering Company LLC", "MEP & Power EPC", "Muscat", "bahwanengineering.com"),
    ("Al Hassan Engineering Co. SAOG", "Oil & Gas / Power EPC", "Muscat", "al-hassan.com"),
    ("Khimji Ramdas LLC", "Industrial & Infrastructure", "Muscat", "khimji.com"),
    ("Suhail Bahwan Group", "Conglomerate & Engineering", "Muscat", "suhailbahwangroup.com"),
    ("The Zubair Corporation", "Industrial & Trading", "Muscat", "zubaircorp.com"),
    ("Mohsin Haider Darwish LLC (MHD)", "Engineering & Industrial", "Muscat", "mhdoman.com"),
    ("WJ Towell & Co. LLC", "Trading & Industrial", "Muscat", "wjtowell.com"),
    ("Al Tasnim Enterprises LLC", "Civil & Infrastructure EPC", "Muscat", "altasnim.com"),
    ("Douglas OHI LLC", "Construction & Oilfield", "Muscat", "douglasohi.com"),
    ("Target LLC", "Oil & Gas / Civil EPC", "Muscat", "targetoman.com"),
    ("Al Ghalbi International Engineering", "Oilfield Services", "Muscat", "alghalbi.com"),
    ("Al Baraka Oilfield Services SAOC", "Oilfield Services", "Muscat", "albarakaoil.com"),
    ("Seven Seas Petroleum LLC", "Oil & Gas Supply", "Muscat", "sevenseaspetroleum.com"),
    ("Oman Oilfield Supply Center (OOSC)", "Oilfield Equipment", "Muscat", "oosc.com"),
    ("Gulf Petrochemical Services (GPS)", "Oil & Gas Contracting", "Muscat", "gpsoman.com"),
    ("Abraj Energy Services SAOG", "Drilling & Oilfield", "Muscat", "abrajenergy.com"),
    ("MB Petroleum Services LLC", "Oilfield Services", "Muscat", "mbpetroleum.com"),
    ("Petrogas E&P LLC", "Oil & Gas Production", "Muscat", "petrogas.com.om"),
    ("Daleel Petroleum LLC", "Oil & Gas Production", "Muscat", "daleelpetroleum.com"),
    ("CC Energy Development (CCED)", "Oil & Gas Production", "Muscat", "cced.com.om"),
    ("Oman LNG LLC", "Energy & LNG", "Sur", "omanlng.co.om"),
    ("OQGN (Oman Gas Company)", "Gas Infrastructure", "Muscat", "oqgn.om"),
    ("Oman Methanol Company LLC", "Petrochemicals", "Sohar", "omanmethanol.com"),
    ("Sohar Aluminium Company LLC", "Metals & Smelting", "Sohar", "sohar-aluminium.com"),
    ("Jindal Shadeed Iron & Steel LLC", "Steel Manufacturing", "Sohar", "jindalshadeed.com"),
    ("Oman Cement Company SAOG", "Industrial Manufacturing", "Muscat", "omancement.com"),
    ("Raysut Cement Company SAOG", "Industrial Manufacturing", "Salalah", "raysutcement.com.om"),
    ("Oman Cables Industry SAOG", "Electrical Manufacturing", "Muscat", "omancables.com"),
    ("National Detergent Company SAOG", "FMCG Manufacturing", "Muscat", "ndcoman.com"),
    ("Areej Vegetable Oils & Derivatives", "Food Manufacturing", "Muscat", "areej.com"),
    ("Oman Flour Mills Company SAOG", "Food & Agri Industrial", "Muscat", "omanflourmills.com"),
    ("Salalah Mills Company SAOG", "Food Manufacturing", "Salalah", "salalahmills.com"),
    ("Oman Refreshment Company SAOG", "Beverage & Distribution", "Muscat", "orc.om"),
    ("Al Maha Petroleum Products SAOG", "Fuel & Energy", "Muscat", "almaha.com.om"),
    ("Shell Oman Marketing Company SAOG", "Fuel & Lubricants", "Muscat", "shelloman.com.om"),
    ("Oman Oil Marketing Company SAOG", "Fuel & Energy", "Muscat", "oomco.com"),
    ("National Gas Company SAOG", "Industrial Gas", "Muscat", "nationalgas.com"),
    ("Muscat Gases Company SAOG", "Industrial Gases", "Muscat", "muscatgases.com"),
    ("Oman Chlorine SAOG", "Chemicals", "Sohar", "omanchlorine.com"),
    ("Gulf International Chemicals SAOG", "Construction Chemicals", "Muscat", "gic.com.om"),
    ("Sohar Port and Freezone", "Port & Logistics", "Sohar", "soharportandfreezone.om"),
    ("Port of Salalah", "Port & Logistics", "Salalah", "salalahport.com"),
    ("Port of Duqm Company SAOC", "Port & Industrial Zone", "Duqm", "portduqm.com"),
    ("Asyad Group", "Logistics & Shipping", "Muscat", "asyad.om"),
    ("Asyad Drydock Company", "Marine & Ship Repair", "Duqm", "asyaddrydock.com"),
    ("Hutchison Ports Sohar", "Container Terminal", "Sohar", "hutchisonportssohar.com"),
    ("Renaissance Services SAOG", "Industrial Services & IFM", "Muscat", "renaissanceservices.com"),
    ("Oman National Engineering (ONEIC)", "Utilities & Engineering", "Muscat", "oneic.com.om"),
    ("Al Sulaimi Group Holding", "Industrial & Oilfield Supply", "Muscat", "alsulaimi.com"),
    ("Teejan Group", "Engineering & Contracting", "Muscat", "teejan.com"),
    ("Shanfari Group of Companies", "Construction & Logistics", "Muscat", "shanfari.com"),
    ("Mustafa Sultan Enterprises LLC", "Industrial & Telecom", "Muscat", "mustafasultan.com"),
    ("Zawawi Trading Company LLC", "Heavy Equipment & Auto", "Muscat", "zawawitrading.com"),
    ("Muscat Overseas Group", "Trading & Industrial", "Muscat", "muscatoverseas.com"),
    ("Tawoos Industrial Services Co.", "Industrial & Facilities", "Muscat", "tawoos.com"),
    ("Bahwan CyberTek LLC", "Enterprise IT & Solutions", "Muscat", "bahwancybertek.com"),
    ("Oman Data Park", "Cloud & Data Centers", "Muscat", "omandatapark.com"),
    ("Omantel", "Telecom Enterprise", "Muscat", "omantel.om"),
    ("Ooredoo Oman", "Telecom Enterprise", "Muscat", "ooredoo.om"),
    ("Awasr Oman", "Fiber & Enterprise Telecom", "Muscat", "awasr.om"),
    ("Carillion Alawi LLC", "Construction & Infrastructure", "Muscat", "carillionalawi.com"),
    ("Al Ansari Trading Enterprise LLC", "MEP & Building Materials", "Muscat", "alansarioman.com"),
    ("Assarain Group of Companies", "Trading & Contracting", "Muscat", "assarain.com"),
    ("Al Yousef Group LLC", "Trading & Industrial", "Muscat", "alyousef.com"),
    ("OMZEST (Oman International Development)", "Industrial Holding", "Muscat", "omzest.com"),
    ("Ominvest", "Investment & Industrial", "Muscat", "ominvest.net"),
    ("Al Maha Ceramics SAOG", "Manufacturing", "Sohar", "almahaceramics.com"),
    ("Al Anwar Ceramic Tiles Co. SAOG", "Manufacturing", "Nizwa", "alanwarceramics.com"),
    ("Voltamp Energy SAOG", "Transformers & Switchgear", "Muscat", "voltampoman.com"),
    ("Oman Fiber Optic Co. SAOG", "Telecom Manufacturing", "Muscat", "omanfiber.com"),
    ("National Aluminium Products Co. (NAPCO)", "Aluminium Extrusion", "Muscat", "napcooman.com"),
    ("Majan Glass Company SAOG", "Packaging Manufacturing", "Sohar", "majanglass.com"),
    ("Oman Packaging Company SAOG", "Industrial Packaging", "Muscat", "omanpackaging.com"),
    ("Flexible Industrial Packages Co.", "Industrial Packaging", "Sohar", "fipcooman.com"),
    ("A'Saffa Foods SAOG", "Food Processing & Cold Chain", "Salalah", "asaffa.com"),
    ("Oman Chromite Company SAOG", "Mining & Minerals", "Sohar", "omanchromite.com"),
    ("Gulf Stone Company SAOG", "Industrial Manufacturing", "Sohar", "gulfstone.com"),
    ("Dhofar Cattle Feed Company SAOG", "Agri & Dairy Industrial", "Salalah", "dhofarcattlefeed.com"),
    ("Sweets of Oman SAOG", "Food Manufacturing", "Muscat", "sweetsofoman.com"),
    ("Oman Hotels & Tourism Co. SAOC", "Hospitality Group", "Muscat", "ohtc.co.om"),
    ("Omran Group", "Tourism & Development", "Muscat", "omran.om"),
    ("Muriya Tourism Development", "Real Estate & Infrastructure", "Muscat", "muriya.om"),
    ("Al Mouj Muscat", "Real Estate Development", "Muscat", "almouj.com"),
    ("Muscat Pharmacy & Stores LLC", "Healthcare & Pharma", "Muscat", "muscatpharmacy.om"),
    ("Ibn Sina Pharmacy LLC", "Healthcare Distribution", "Muscat", "ibnsinaoman.com"),
    ("Ebin Rushed Pharmacy Co. LLC", "Pharma & Medical Supply", "Muscat", "ebinrushed.com"),
    ("Al Hashar Group", "Automotive & Engineering", "Muscat", "alhashargroup.com"),
    ("Saud Bahwan Automotive LLC", "Automotive & Heavy Equipment", "Muscat", "saudbahwangroup.com"),
    ("Fairtrade Auto Services LLC", "Industrial & Auto", "Muscat", "fairtradeoman.com"),
    ("Oman United Engineering Services", "Engineering & Oilfield", "Muscat", "oues.com.om"),
    ("Technical Trading Co. LLC (TTC)", "Industrial & Construction", "Muscat", "ttcoman.com"),
    ("Al Jazeera Steel Products Co. SAOG", "Steel Manufacturing", "Sohar", "jazeerasteel.com"),
    ("Oman Readymix Concrete Co.", "Construction Materials", "Muscat", "omanreadymix.com"),
    ("Khalid Bin Ahmed & Sons LLC", "Transport & Heavy Haulage", "Muscat", "kbas.com.om"),
    ("TruckOman Oilfield Services", "Oilfield Logistics", "Muscat", "truckoman.com"),
    ("Oman Logistics Company SAOC", "Logistics & Supply Chain", "Muscat", "omanlogistics.om"),
]

SEARCH_SNIPPET_QUERIES = [
    ('site:.om "info@" OR "sales@" OR "accounts@"', "Oman Enterprise", "Muscat"),
    ('site:.om "finance@" OR "procurement@" OR "tenders@"', "Oman Corporate", "Muscat"),
    ('site:.com.om "info@" OR "sales@" OR "contact@"', "Oman LLC", "Muscat"),
    ('site:.co.om "info@" OR "sales@"', "Oman SAOC/LLC", "Muscat"),
    ('"Oman" "LLC" "info@" "Muscat" "+968"', "Muscat B2B", "Muscat"),
    ('"Oman" "LLC" "sales@" "Muscat" "+968"', "Muscat Trading", "Muscat"),
    ('"Oman" "oil" OR "gas" "info@" "+968"', "Oil & Gas", "Muscat"),
    ('"Oman" "engineering" OR "contracting" "info@" "+968"', "Engineering EPC", "Muscat"),
    ('"Sohar" "Oman" "info@" OR "sales@" "+968"', "Sohar Industrial", "Sohar"),
    ('"Duqm" "Oman" "info@" OR "sales@" "+968"', "Duqm Port & Infra", "Duqm"),
    ('"Salalah" "Oman" "info@" OR "sales@" "+968"', "Salalah Port & Trading", "Salalah"),
    ('"Rusayl" "Oman" "info@" OR "sales@"', "Rusayl Manufacturing", "Muscat"),
    ('"Nizwa" "Oman" "info@" OR "sales@" "+968"', "Nizwa Industrial", "Nizwa"),
    ('"Oman" "logistics" OR "shipping" "info@" "+968"', "Port & Logistics", "Muscat"),
    ('"Oman" "construction" OR "MEP" "info@" "+968"', "Construction & MEP", "Muscat"),
    ('"Oman" "trading" "accounts@" OR "finance@" "+968"', "Trading & Supply", "Muscat"),
    ('"Oman" "steel" OR "fabrication" "info@" "+968"', "Heavy Engineering", "Sohar"),
    ('"Oman" "equipment" OR "machinery" "sales@" "+968"', "Industrial Equipment", "Muscat"),
    ('"Oman" "JSRS" "info@" OR "sales@"', "Oil & Gas JSRS Vendor", "Muscat"),
    ('"Oman" "PDO" "contractor" "info@"', "Oil & Gas Contractor", "Muscat"),
    ('"Oman" "chemical" OR "petrochemical" "info@" "+968"', "Petrochemicals", "Sohar"),
    ('"Oman" "power" OR "electrical" "info@" "+968"', "Power & Energy", "Muscat"),
    ('"Oman" "marine" OR "offshore" "info@" "+968"', "Marine & Offshore", "Muscat"),
    ('"Oman" "medical" OR "pharma" "info@" "+968"', "Healthcare Supply", "Muscat"),
    ('"Oman" "food" OR "distribution" "info@" "+968"', "FMCG & Distribution", "Muscat"),
]

EMAIL_REGEX = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
CF_EMAIL_REGEX = re.compile(r'data-cfemail="([0-9a-fA-F]+)"')

BLOCKED_EMAIL_WORDS = (
    "noreply", "no-reply", "donotreply", "example.com", "sentry", "wixpress",
    "domain.com", "email.com", "yoursite", "test@", "admin@wordpress",
    "privacy@", "abuse@", "postmaster@", "webmaster@", "support@google",
    "linkedin.com", "facebook.com", "twitter.com", "instagram.com", "youtube.com",
    "schema.org", "w3.org", ".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp",
    "cloudflare", "googleapis", "yahoo.com", "bing.com", "duckduckgo.com",
    "microsoft.com", "apple.com", "amazon.com"
)

FREE_MAIL_DOMAINS = {
    "gmail.com", "yahoo.com", "hotmail.com", "outlook.com", "live.com",
    "aol.com", "icloud.com", "ymail.com", "msn.com"
}


def decode_cf_email(hex_str: str) -> str:
    try:
        key = int(hex_str[:2], 16)
        chars = [
            chr(int(hex_str[i:i + 2], 16) ^ key)
            for i in range(2, len(hex_str), 2)
        ]
        return "".join(chars).strip().lower()
    except Exception:
        return ""


def is_valid_b2b_email(email: str) -> bool:
    email_low = email.lower().strip().rstrip(".,;:")
    if len(email_low) < 6 or len(email_low) > 75 or "@" not in email_low:
        return False
    if any(bad in email_low for bad in BLOCKED_EMAIL_WORDS):
        return False
    local, domain = email_low.rsplit("@", 1)
    if not local or "." not in domain or domain in FREE_MAIL_DOMAINS:
        return False
    if any(char.isdigit() for char in domain.split(".")[-1]):
        return False
    return True


def extract_all_emails(html_or_text: str) -> list:
    found = set()
    cleaned = (
        html_or_text.replace("[at]", "@")
        .replace("(at)", "@")
        .replace(" [at] ", "@")
        .replace(" (at) ", "@")
        .replace("[dot]", ".")
        .replace("(dot)", ".")
    )
    for m in EMAIL_REGEX.findall(cleaned):
        if is_valid_b2b_email(m):
            found.add(m.lower())

    for cf_hex in CF_EMAIL_REGEX.findall(html_or_text):
        decoded = decode_cf_email(cf_hex)
        if is_valid_b2b_email(decoded):
            found.add(decoded)

    priority_prefixes = (
        "finance", "accounts", "tax", "vat", "billing", "procurement",
        "tenders", "info", "sales", "contact", "enquiries", "oman"
    )
    return sorted(
        found,
        key=lambda e: (0 if e.startswith(priority_prefixes) else 1, e),
    )


def load_existing_leads():
    leads = []
    seen_emails = set()
    seen_domains = set()

    if os.path.exists(OUTPUT_CSV):
        with open(OUTPUT_CSV, "r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                email = row.get("Email", "").strip().lower()
                if email and email not in seen_emails:
                    seen_emails.add(email)
                    seen_domains.add(email.split("@")[-1])
                    leads.append(row)
    return leads, seen_emails, seen_domains


def save_leads(leads):
    fieldnames = ["Company_Name", "Sector", "City", "Email", "Website", "Status", "Sent_Date"]
    with open(OUTPUT_CSV, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(leads)


def scrape_single_company(company_tuple):
    company_name, sector, city, domain = company_tuple
    candidate_urls = [
        f"https://www.{domain}",
        f"https://www.{domain}/contact",
        f"https://www.{domain}/contact-us",
        f"https://{domain}",
        f"https://{domain}/contact-us",
    ]

    found = []
    session = requests.Session()
    session.headers.update(HEADERS)

    for url in candidate_urls:
        try:
            resp = session.get(url, timeout=6, verify=False, allow_redirects=True)
            if resp.status_code >= 400:
                continue
            emails = extract_all_emails(resp.text)
            for e in emails:
                if e not in found:
                    found.append(e)
            if len(found) >= 2:
                break
        except Exception:
            continue

    return company_name, sector, city, f"https://www.{domain}", found[:2]


def harvest_search_snippets(query: str):
    results = []
    session = requests.Session()
    session.headers.update(HEADERS)

    try:
        resp = session.get(
            "https://search.yahoo.com/search",
            params={"p": query, "n": 30},
            timeout=10,
            verify=False,
        )
        soup = BeautifulSoup(resp.text, "html.parser")
        for item in soup.select("div.algo, div.Sr"):
            text_block = item.get_text(" ", strip=True)
            emails = extract_all_emails(text_block)
            if emails:
                title_el = item.select_one("h3")
                raw_title = title_el.get_text(" ", strip=True) if title_el else ""
                clean_title = re.split(r"[\|\-\–\—\:]", raw_title)[0].strip()
                results.append((clean_title, emails))
    except Exception:
        pass

    try:
        resp = session.post(
            "https://lite.duckduckgo.com/lite/",
            data={"q": query},
            timeout=10,
            verify=False,
        )
        soup = BeautifulSoup(resp.text, "html.parser")
        for td in soup.select("td.result-snippet"):
            text_block = td.get_text(" ", strip=True)
            emails = extract_all_emails(text_block)
            if emails:
                results.append(("", emails))
    except Exception:
        pass

    return results


def domain_to_company_name(domain: str) -> str:
    base = domain.replace("www.", "").split(".")[0]
    return base.replace("-", " ").replace("_", " ").title() + " (Oman)"


def run_lead_harvester():
    leads, seen_emails, seen_domains = load_existing_leads()
    print(f"Starting Harvester | Existing leads: {len(leads)} | Target: {TARGET_LEAD_COUNT}")

    try:
        test_r = requests.get("https://search.yahoo.com", headers=HEADERS, timeout=6)
        print(f"Network Check: Online (HTTP {test_r.status_code})")
    except Exception as net_err:
        print(f"Network Warning: {net_err}")

    print("\n--- Phase 1: Parallel Scan of Top Omani Enterprises (15 Workers) ---")
    with ThreadPoolExecutor(max_workers=15) as executor:
        futures = [executor.submit(scrape_single_company, comp) for comp in TOP_OMAN_COMPANIES]
        scanned = 0
        for future in as_completed(futures):
            scanned += 1
            company_name, sector, city, site_url, emails = future.result()
            if emails:
                for email in emails:
                    domain = email.split("@")[-1]
                    if email in seen_emails or len(leads) >= TARGET_LEAD_COUNT:
                        continue
                    seen_emails.add(email)
                    seen_domains.add(domain)
                    leads.append({
                        "Company_Name": company_name,
                        "Sector": sector,
                        "City": city,
                        "Email": email,
                        "Website": site_url,
                        "Status": "PENDING",
                        "Sent_Date": "",
                    })
                    print(f"  [{len(leads)}/{TARGET_LEAD_COUNT}] {company_name} -> {email}")
                save_leads(leads)
            if scanned % 25 == 0:
                print(f"  ...Scanned {scanned}/{len(TOP_OMAN_COMPANIES)} corporate sites (Leads: {len(leads)})")

    if len(leads) < TARGET_LEAD_COUNT:
        print("\n--- Phase 2: Extracting Omani Corporate Emails from Search Snippets ---")
        for query, sector, city in SEARCH_SNIPPET_QUERIES:
            if len(leads) >= TARGET_LEAD_COUNT:
                break
            print(f"Querying: {query}")
            snippet_hits = harvest_search_snippets(query)
            for raw_title, emails in snippet_hits:
                for email in emails:
                    if len(leads) >= TARGET_LEAD_COUNT:
                        break
                    domain = email.split("@")[-1]
                    if email in seen_emails or domain in seen_domains:
                        continue
                    comp_name = (
                        raw_title
                        if (raw_title and 3 <= len(raw_title) <= 65 and "@" not in raw_title)
                        else domain_to_company_name(domain)
                    )
                    seen_emails.add(email)
                    seen_domains.add(domain)
                    leads.append({
                        "Company_Name": comp_name,
                        "Sector": sector,
                        "City": city,
                        "Email": email,
                        "Website": f"https://{domain}",
                        "Status": "PENDING",
                        "Sent_Date": "",
                    })
                    print(f"  [{len(leads)}/{TARGET_LEAD_COUNT}] {comp_name} -> {email}")
            save_leads(leads)
            time.sleep(random.uniform(1.0, 2.0))

    save_leads(leads)
    print(f"\nDone! Total {len(leads)} unique Omani B2B emails saved in '{OUTPUT_CSV}'.")


if __name__ == "__main__":
    run_lead_harvester()