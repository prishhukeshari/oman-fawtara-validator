import csv
import os
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

OUTPUT_CSV = "oman_fawtara_leads.csv"
TARGET_LEAD_COUNT = 225

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

EXTRA_OMAN_FIRMS = [
    ("Al Barami Group", "Building Materials", "Muscat", "albaramigroup.com"),
    ("Al Buraq Engineering LLC", "MEP & Civil", "Muscat", "alburaqoman.com"),
    ("Al Dhahira Contracting", "Civil Contracting", "Ibri", "aldhahira.com"),
    ("Al Fajer Trading & Services", "Trading", "Muscat", "alfajeroman.com"),
    ("Al Falah Trading & Contracting", "Contracting", "Muscat", "alfalahoman.com"),
    ("Al Ghubra Power & Desalination", "Power & Water", "Muscat", "ghubrapower.com"),
    ("Al Hamad Enterprises LLC", "Construction", "Muscat", "alhamadoman.com"),
    ("Al Hashar Trading Co.", "Trading & Supply", "Muscat", "alhashartrading.com"),
    ("Al Hilal Engineering", "Engineering", "Muscat", "alhilaloman.com"),
    ("Al Jazeera Services Co. SAOG", "Industrial Catering", "Muscat", "aljazeeraservices.com"),
    ("Al Khaleej Polypropylene", "Petrochemicals", "Sohar", "alkhaleejpp.com"),
    ("Al Khoudh Engineering", "Engineering", "Muscat", "alkhoudh.com"),
    ("Al Maktoum Trading Oman", "Trading", "Muscat", "almaktoumoman.com"),
    ("Al Manahil Trading & Contracting", "Contracting", "Muscat", "almanahiloman.com"),
    ("Al Matar Trading & Contracting", "Trading", "Muscat", "almataroman.com"),
    ("Al Mawaleh Trading Co.", "Trading", "Muscat", "almawaleh.com"),
    ("Al Mazaya Engineering", "Engineering", "Muscat", "almazayaoman.com"),
    ("Al Misfah Engineering", "Mechanical & Steel", "Muscat", "almisfah.com"),
    ("Al Mubashir Trading", "Industrial Supply", "Muscat", "almubashiroman.com"),
    ("Al Mujtaba Trading", "Trading", "Muscat", "almujtabaoman.com"),
    ("Al Munther Trading & Contracting", "Contracting", "Muscat", "almuntheroman.com"),
    ("Al Mustaqbal Engineering", "Engineering", "Muscat", "almustaqbaloman.com"),
    ("Al Muzn Trading & Contracting", "Contracting", "Muscat", "almuznoman.com"),
    ("Al Naba Equipment & Supplies", "Industrial Equipment", "Muscat", "alnabaequipment.com"),
    ("Al Nahdha Resort & Spa", "Hospitality", "Barka", "alnahdaresort.com"),
    ("Al Nibras Trading & Contracting", "Contracting", "Muscat", "alnibrasoman.com"),
    ("Al Noor Engineering", "Engineering", "Muscat", "alnooroman.com"),
    ("Al Qabas Trading & Contracting", "Contracting", "Muscat", "alqabasoman.com"),
    ("Al Qandeel Trading", "Electrical Supply", "Muscat", "alqandeeloman.com"),
    ("Al Razi Pharmacy & Medical", "Healthcare Supply", "Muscat", "alrazioman.com"),
    ("Al Reef Trading & Contracting", "Contracting", "Muscat", "alreefoman.com"),
    ("Al Rimal Engineering", "Civil & Infra", "Muscat", "alrimaloman.com"),
    ("Al Ruwad Trading & Contracting", "Contracting", "Muscat", "alruwadoman.com"),
    ("Al Saad Trading & Contracting", "Contracting", "Muscat", "alsaadoman.com"),
    ("Al Sabahi Trading & Contracting", "Contracting", "Muscat", "alsabahioman.com"),
    ("Al Sahil Engineering", "Marine & Civil", "Sohar", "alsahiloman.com"),
    ("Al Salam Trading & Contracting", "Trading", "Muscat", "alsalamoman.com"),
    ("Al Sanad Trading & Contracting", "Contracting", "Muscat", "alsanadoman.com"),
    ("Al Sariya Trading & Contracting", "Contracting", "Muscat", "alsariyaoman.com"),
    ("Al Shamil Engineering", "Engineering", "Muscat", "alshamiloman.com"),
    ("Al Sharq Trading & Contracting", "Trading", "Sur", "alsharqoman.com"),
    ("Al Shawq Trading", "Trading", "Muscat", "alshawqoman.com"),
    ("Al Shumoos Trading", "Trading", "Muscat", "alshumoosoman.com"),
    ("Al Soor Trading & Contracting", "Contracting", "Sohar", "alsooroman.com"),
    ("Al Sultan Trading & Contracting", "Contracting", "Muscat", "alsultanoman.com"),
    ("Al Taie Trading & Contracting", "Contracting", "Muscat", "altaieoman.com"),
    ("Al Tamimi Engineering", "Engineering", "Muscat", "altamimioman.com"),
    ("Al Tariq Trading & Contracting", "Contracting", "Muscat", "altariqoman.com"),
    ("Al Tawfiq Trading & Contracting", "Contracting", "Muscat", "altawfiqoman.com"),
    ("Al Thuraya Trading", "Trading", "Muscat", "althurayaoman.com"),
    ("Al Ufuq Engineering", "Engineering", "Muscat", "alufuqoman.com"),
    ("Al Wafa Trading & Contracting", "Contracting", "Muscat", "alwafaoman.com"),
    ("Al Wahda Engineering", "Engineering", "Muscat", "alwahdaoman.com"),
    ("Al Watan Trading & Contracting", "Contracting", "Muscat", "alwatanoman.com"),
    ("Al Wusta Trading & Contracting", "Oilfield & Civil", "Duqm", "alwustaoman.com"),
    ("Al Yamama Trading & Contracting", "Contracting", "Muscat", "alyamamaoman.com"),
    ("Al Zahra Engineering", "Engineering", "Muscat", "alzahraoman.com"),
    ("Al Zaman Trading & Contracting", "Contracting", "Muscat", "alzamanoman.com"),
    ("Al Zubair Enterprises", "Industrial & Auto", "Muscat", "alzubairoman.com"),
    ("Arabian Technical Services", "Oilfield Maintenance", "Muscat", "atsoman.com"),
    ("AtkinsRealis Oman", "Engineering Consultancy", "Muscat", "atkinsrealis.com"),
    ("Baker Hughes Oman", "Oilfield Services", "Muscat", "bakerhughes.com"),
    ("Bauer Nimr LLC", "Water & Oilfield", "Muscat", "bauernimr.com"),
    ("Bechtel Oman", "Infrastructure EPC", "Muscat", "bechtel.com"),
    ("Boskalis Westminster Oman", "Marine & Dredging", "Duqm", "boskalis.com"),
    ("Bureau Veritas Oman", "Inspection & Certification", "Muscat", "bureauveritas.com"),
    ("Cegelec Oman", "Electrical & Automation", "Muscat", "cegelec.com"),
    ("Consolidated Contractors Oman", "Oil & Gas EPC", "Muscat", "ccc.net"),
    ("Cowiconsult Oman", "Engineering Consultancy", "Muscat", "cowi.com"),
    ("Daelim Oman", "Refinery & EPC", "Sohar", "dlenc.co.kr"),
    ("Dar Al Handasah Oman", "Engineering Consultancy", "Muscat", "dar.com"),
    ("DHL Global Forwarding Oman", "Freight & Logistics", "Muscat", "dhl.com"),
    ("DNV Oman", "Energy & Maritime", "Muscat", "dnv.com"),
    ("Dodsal Engineering Oman", "Pipeline & EPC", "Muscat", "dodsal.com"),
    ("DP World Sokhna / Oman", "Port Logistics", "Sohar", "dpworld.com"),
    ("DSV Air & Sea Oman", "Freight & Logistics", "Muscat", "dsv.com"),
    ("Egis Oman", "Infrastructure Consulting", "Muscat", "egis-group.com"),
    ("Emerson Process Management Oman", "Industrial Automation", "Muscat", "emerson.com"),
    ("Endress+Hauser Oman", "Instrumentation", "Muscat", "endress.com"),
    ("Engie Oman", "Power & Desalination", "Muscat", "engie.com"),
    ("Ernst & Young Oman", "Tax & Advisory", "Muscat", "ey.com"),
    ("Expeditors Oman", "Supply Chain & Freight", "Muscat", "expeditors.com"),
    ("FedEx Express Oman", "Logistics & Courier", "Muscat", "fedex.com"),
    ("Fichtner Oman", "Energy Consulting", "Muscat", "fichtner.de"),
    ("Fluor Oman", "Engineering & EPC", "Muscat", "fluor.com"),
    ("Fugro Oman", "Geotechnical & Survey", "Muscat", "fugro.com"),
    ("GE Vernova Oman", "Power & Energy", "Muscat", "gevernova.com"),
    ("GHD Oman", "Engineering Consultancy", "Muscat", "ghd.com"),
    ("Global Computer Services Oman", "Enterprise IT", "Muscat", "gcsoman.com"),
    ("Grant Thornton Oman", "Audit & Tax", "Muscat", "grantthornton.om"),
    ("Gulf Air Cargo Oman", "Aviation Cargo", "Muscat", "gulfair.com"),
    ("Gulf Business Machines (GBM) Oman", "Enterprise IT", "Muscat", "gbmme.com"),
    ("Hapag-Lloyd Oman", "Maritime Shipping", "Muscat", "hapag-lloyd.com"),
    ("Hellmann Worldwide Logistics Oman", "Freight & Logistics", "Muscat", "hellmann.com"),
    ("Hitachi Energy Oman", "Power Grids", "Muscat", "hitachienergy.com"),
    ("Honeywell Oman", "Industrial Automation", "Muscat", "honeywell.com"),
    ("Hyundai Engineering Oman", "EPC Contracting", "Duqm", "hec.co.kr"),
    ("ILF Consulting Engineers Oman", "Oil & Gas Consulting", "Muscat", "ilf.com"),
    ("Intertek Oman", "Testing & Inspection", "Muscat", "intertek.com"),
    ("Jacobs Oman", "Engineering & Infra", "Muscat", "jacobs.com"),
    ("John Wood Group Oman", "Oil & Gas Engineering", "Muscat", "woodplc.com"),
    ("KBR Oman", "Engineering & Energy", "Muscat", "kbr.com"),
    ("KEO International Consultants Oman", "Architecture & Eng", "Muscat", "keoic.com"),
    ("Khatib & Alami Oman", "Engineering Consultancy", "Muscat", "khatibalami.com"),
    ("KPMG Lower Gulf Oman", "Audit & Tax", "Muscat", "kpmg.com"),
    ("LafargeHolcim Oman", "Cement & Materials", "Muscat", "holcim.com"),
    ("Lahmeyer International Oman", "Energy & Water", "Muscat", "tractebel-engie.com"),
    ("Maire Tecnimont Oman", "Petrochemicals EPC", "Sohar", "mairetecnimont.com"),
    ("Majan Glass Oman", "Manufacturing", "Sohar", "majanglass.com"),
    ("Man Diesel & Turbo Oman", "Marine & Power Engines", "Muscat", "man-es.com"),
    ("MHD ACERE", "Automotive & Heavy", "Muscat", "mhdacere.com"),
    ("MHD ITICS", "Enterprise Tech", "Muscat", "mhditics.com"),
    ("Mitsubishi Power Oman", "Power Generation", "Muscat", "power.mhi.com"),
    ("Mubadala Energy Oman", "Oil & Gas", "Muscat", "mubadalaenergy.com"),
    ("National Mineral Water Oman", "FMCG Manufacturing", "Muscat", "tanufwater.com"),
    ("Nippon Express Oman", "Freight & Logistics", "Muscat", "nipponexpress.com"),
    ("NOV Oman (National Oilwell Varco)", "Oilfield Equipment", "Muscat", "nov.com"),
    ("Oman & Emirates Investment", "Holding Group", "Muscat", "oeihc.com"),
    ("Oman Aviation Group", "Aviation Holding", "Muscat", "omanaviationgroup.com"),
    ("Oman Environmental Services", "Waste Management", "Muscat", "beah.om"),
    ("Oman International Development", "Investment Holding", "Muscat", "ominvest.net"),
    ("Oman Oil Facilities Development", "Energy Infrastructure", "Muscat", "oofdc.om"),
    ("Oman Rail (Hafeet Rail)", "Rail & Logistics", "Muscat", "hafeetrail.om"),
    ("Oman Telecommunications Co.", "Telecom", "Muscat", "omantel.om"),
    ("Parsons Oman", "Infrastructure Engineering", "Muscat", "parsons.com"),
    ("Penspen Oman", "Pipeline Engineering", "Muscat", "penspen.com"),
    ("Petrofac Oman", "Oil & Gas EPC", "Muscat", "petrofac.com"),
    ("PricewaterhouseCoopers (PwC) Oman", "Tax & Consulting", "Muscat", "pwc.com"),
    ("Ramboll Oman", "Engineering Consultancy", "Muscat", "ramboll.com"),
    ("Renardet S.A. Oman", "Civil & Infrastructure", "Muscat", "renardet.net"),
    ("Rockwell Automation Oman", "Industrial Controls", "Muscat", "rockwellautomation.com"),
    ("Rosenxt Oman", "Pipeline Inspection", "Muscat", "rosen-group.com"),
    ("Royal HaskoningDHV Oman", "Maritime & Infra", "Muscat", "royalhaskoningdhv.com"),
    ("Sarens Nass Oman", "Heavy Lifting & Cranes", "Muscat", "sarens.com"),
    ("Schindler Oman", "Elevators & Escalators", "Muscat", "schindler.com"),
    ("Sener Oman", "Engineering & Tech", "Muscat", "group.sener"),
    ("Serco Oman", "Facilities & Transport", "Muscat", "serco.com"),
    ("Sete Energy Oman", "Water & Infrastructure", "Muscat", "seteenergy.com"),
    ("SNC-Lavalin Oman", "Engineering & EPC", "Muscat", "atkinsrealis.com"),
    ("Sohar Steel Rolling Mill", "Steel Manufacturing", "Sohar", "soharsteel.com"),
    ("Sulzer Oman", "Pumps & Rotating Equip", "Muscat", "sulzer.com"),
    ("Sweco Oman", "Engineering Consultancy", "Muscat", "swecogroup.com"),
    ("Tebodin Oman", "Oil & Gas Consultancy", "Muscat", "bilfinger.com"),
    ("thyssenkrupp Industrial Oman", "Industrial & Cement", "Muscat", "thyssenkrupp.com"),
    ("Tractebel Engineering Oman", "Power & Water", "Muscat", "tractebel-engie.com"),
    ("TUV Rheinland Oman", "Testing & Certification", "Muscat", "tuv.com"),
    ("UPS Oman", "Logistics & Express", "Muscat", "ups.com"),
    ("Vallourec Oman", "Oilfield Tubulars", "Sohar", "vallourec.com"),
    ("Wartsila Oman", "Marine & Power Systems", "Muscat", "wartsila.com"),
    ("Weir Oil & Gas Oman", "Oilfield Pressure Control", "Muscat", "global.weir"),
    ("WSP Oman", "Engineering & Infra", "Muscat", "wsp.com"),
]

EMAIL_REGEX = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
CF_EMAIL_REGEX = re.compile(r'data-cfemail="([0-9a-fA-F]+)"')

BLOCKED_WORDS = (
    "noreply", "no-reply", "donotreply", "example.com", "sentry", "wixpress",
    "domain.com", "email.com", "yoursite", "test@", "privacy@", "abuse@",
    "postmaster@", "webmaster@", "linkedin.com", "facebook.com", "twitter.com",
    "instagram.com", "youtube.com", "schema.org", "w3.org", ".png", ".jpg",
    ".jpeg", ".gif", ".svg", ".webp", "cloudflare", "googleapis"
)

FREE_DOMAINS = {
    "gmail.com", "yahoo.com", "hotmail.com", "outlook.com", "live.com",
    "aol.com", "icloud.com", "ymail.com", "msn.com"
}


def decode_cf(hex_str: str) -> str:
    try:
        key = int(hex_str[:2], 16)
        return "".join(
            chr(int(hex_str[i:i + 2], 16) ^ key)
            for i in range(2, len(hex_str), 2)
        ).strip().lower()
    except Exception:
        return ""


def is_valid_email(email: str) -> bool:
    e = email.lower().strip().rstrip(".,;:")
    if len(e) < 6 or len(e) > 75 or "@" not in e:
        return False
    if any(b in e for b in BLOCKED_WORDS):
        return False
    local, domain = e.rsplit("@", 1)
    if not local or "." not in domain or domain in FREE_DOMAINS:
        return False
    if any(ch.isdigit() for ch in domain.split(".")[-1]):
        return False
    return True


def extract_emails(html: str) -> list:
    found = set()
    cleaned = html.replace("[at]", "@").replace("(at)", "@").replace("[dot]", ".")
    for m in EMAIL_REGEX.findall(cleaned):
        if is_valid_email(m):
            found.add(m.lower())
    for cf_hex in CF_EMAIL_REGEX.findall(html):
        dec = decode_cf(cf_hex)
        if is_valid_email(dec):
            found.add(dec)
    priority = ("finance", "accounts", "tax", "vat", "billing", "procurement", "info", "sales", "contact")
    return sorted(found, key=lambda x: (0 if x.startswith(priority) else 1, x))


def load_leads():
    leads, seen_emails, seen_sites = [], set(), set()
    if os.path.exists(OUTPUT_CSV):
        with open(OUTPUT_CSV, "r", encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                em = row.get("Email", "").strip().lower()
                st = row.get("Website", "").strip().lower()
                if em and em not in seen_emails:
                    seen_emails.add(em)
                    if st:
                        seen_sites.add(st)
                    leads.append(row)
    return leads, seen_emails, seen_sites


def save_leads(leads):
    cols = ["Company_Name", "Sector", "City", "Email", "Website", "Status", "Sent_Date"]
    with open(OUTPUT_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(leads)


def scan_firm(firm):
    name, sector, city, domain = firm
    urls = [
        f"https://www.{domain}",
        f"https://www.{domain}/contact",
        f"https://www.{domain}/contact-us",
        f"https://{domain}",
        f"https://{domain}/contact-us",
    ]
    found = []
    sess = requests.Session()
    sess.headers.update(HEADERS)
    for u in urls:
        try:
            r = sess.get(u, timeout=6, verify=False, allow_redirects=True)
            if r.status_code >= 400:
                continue
            for em in extract_emails(r.text):
                if em not in found:
                    found.append(em)
            if len(found) >= 3:
                break
        except Exception:
            continue
    return name, sector, city, f"https://www.{domain}", found[:3]


def main():
    leads, seen_emails, seen_sites = load_leads()
    print(f"Existing leads: {len(leads)} | Target: {TARGET_LEAD_COUNT}")
    to_scan = [f for f in EXTRA_OMAN_FIRMS if f"https://www.{f[3]}".lower() not in seen_sites]
    print(f"Scanning {len(to_scan)} additional Omani B2B firms (25 Workers)...")

    with ThreadPoolExecutor(max_workers=25) as ex:
        futures = [ex.submit(scan_firm, f) for f in to_scan]
        for idx, fut in enumerate(as_completed(futures), start=1):
            name, sector, city, site, emails = fut.result()
            if emails:
                for em in emails:
                    if em in seen_emails or len(leads) >= TARGET_LEAD_COUNT:
                        continue
                    seen_emails.add(em)
                    leads.append({
                        "Company_Name": name,
                        "Sector": sector,
                        "City": city,
                        "Email": em,
                        "Website": site,
                        "Status": "PENDING",
                        "Sent_Date": "",
                    })
                    print(f"  [{len(leads)}/{TARGET_LEAD_COUNT}] {name} -> {em}")
                save_leads(leads)
            if idx % 40 == 0:
                print(f"  ...Scanned {idx}/{len(to_scan)} sites (Total Leads: {len(leads)})")

    save_leads(leads)
    print(f"\nDone! Total {len(leads)} unique Omani B2B emails saved in '{OUTPUT_CSV}'.")


if __name__ == "__main__":
    main()