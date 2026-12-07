import csv
import os
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

OUTPUT_CSV = "oman_fawtara_leads.csv"
TARGET_LEAD_COUNT = 220

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

TIER2_OMAN_FIRMS = [
    ("Al Binaa Contracting LLC", "Construction", "Muscat", "albinaaoman.com"),
    ("Al Dastoor Contracting & Trading", "Civil & MEP", "Muscat", "aldastoor.com"),
    ("Al Fairuz Trading & Contracting", "Heavy Equipment", "Muscat", "alfairuz.com"),
    ("Al Fajar Al Alamia Co. SAOG", "Mining & Explosives", "Muscat", "alfajar.com"),
    ("Al Hambra Trading & Contracting", "Trading & Supply", "Muscat", "alhambraoman.com"),
    ("Al Jenaibi International Automobiles", "Automotive", "Muscat", "aljenaibi.com"),
    ("Al Kindi Engineering & Contracting", "Engineering", "Muscat", "alkindioman.com"),
    ("Al Manar Trading & Contracting", "Trading", "Muscat", "almanaroman.com"),
    ("Al Mashrikia International", "Oilfield Supply", "Muscat", "almashrikia.com"),
    ("Al Mazroui Engineering Oman", "MEP & HVAC", "Muscat", "almazroui.com"),
    ("Al Muheet Trading & Contracting", "Marine & Trading", "Muscat", "almuheet.com"),
    ("Al Naba Supplies & Catering", "Industrial Catering", "Muscat", "alnabacatering.com"),
    ("Al Nahda Overseas LLC", "Trading & Industrial", "Muscat", "alnahdaoman.com"),
    ("Al Nasr Trading & Contracting", "Civil Contracting", "Muscat", "alnasroman.com"),
    ("Al Qurm Construction LLC", "Construction", "Muscat", "alqurm.com"),
    ("Al Raid Group", "Real Estate & Trading", "Muscat", "alraidgroup.com"),
    ("Al Riyami Engineering Services", "Engineering", "Muscat", "alriyami.com"),
    ("Al Rumaila Trading Co. LLC", "Industrial Supply", "Muscat", "alrumaila.com"),
    ("Al Safa Trading & Contracting", "Contracting", "Muscat", "alsafaoman.com"),
    ("Al Sahwa Engineering LLC", "MEP Contracting", "Muscat", "alsahwa.com"),
    ("Al Sarooj Trading Co. LLC", "Building Materials", "Muscat", "alsaroojtrading.com"),
    ("Al Shabiba Trading LLC", "Trading", "Muscat", "alshabiba.com"),
    ("Al Shamal Trading & Contracting", "Contracting", "Sohar", "alshamaloman.com"),
    ("Al Sharqiyah Trading Co.", "Trading", "Sur", "alsharqiyah.com"),
    ("Al Tawasul Engineering", "Engineering", "Muscat", "altawasul.com"),
    ("Al Waha Contracting LLC", "Civil & Infra", "Muscat", "alwahaoman.com"),
    ("Al Wataniya Trading Co.", "Trading", "Muscat", "alwataniyaoman.com"),
    ("Al Zadjali Trading & Contracting", "Contracting", "Muscat", "alzadjali.com"),
    ("Amouage LLC", "Luxury Manufacturing", "Muscat", "amouage.com"),
    ("Apex Engineering & Contracting", "Engineering", "Muscat", "apexoman.com"),
    ("Arabian Engineering Services (AES)", "Automotive & Heavy", "Muscat", "aesoman.com"),
    ("Arabian Gulf Mechanical Centre", "Industrial Equipment", "Muscat", "agmc-oman.com"),
    ("Arabian Supplies & Contracting", "Oilfield Supply", "Muscat", "arabiansupplies.com"),
    ("Areej Bio-Clean LLC", "Industrial Chemicals", "Muscat", "areejbioclean.com"),
    ("Atlas Logistics Oman", "Freight & Logistics", "Muscat", "atlaslogisticsoman.com"),
    ("Bader Al Mulla & Bros Oman", "Engineering & HVAC", "Muscat", "almullagroup.com"),
    ("Bahwan Healthcare Centre", "Medical Equipment", "Muscat", "bahwanhealthcare.com"),
    ("Bahwan Projects & Telecom", "Telecom & Infra", "Muscat", "bahwanprojects.com"),
    ("Barka Desalination Company SAOG", "Water Utilities", "Barka", "barkadesalination.com"),
    ("Barzman Trading & Contracting", "Trading", "Muscat", "barzmanoman.com"),
    ("Beston Oman LLC", "Industrial Supply", "Muscat", "bestonoman.com"),
    ("Blue Star Oman", "MEP & Cooling", "Muscat", "bluestaroman.com"),
    ("Capital Engineering Consultancy", "Engineering", "Muscat", "capitaloman.com"),
    ("Catering & Supplies Co. LLC", "Industrial Catering", "Muscat", "cascooman.com"),
    ("Central Trading Co. LLC", "Industrial Supply", "Muscat", "centraltradingoman.com"),
    ("Century Contracting Co. LLC", "Civil Contracting", "Muscat", "centuryoman.com"),
    ("Chiyoda Almana Engineering", "Oil & Gas EPC", "Muscat", "chiyoda-almana.com"),
    ("City Engineering LLC", "MEP & Civil", "Muscat", "cityengineeringoman.com"),
    ("Coastal Trading & Contracting", "Marine & Civil", "Muscat", "coastaloman.com"),
    ("Consolidated Engineering Co.", "Engineering", "Muscat", "cecoman.com"),
    ("Crown Logistics Oman", "Logistics & Warehousing", "Muscat", "crownlogisticsoman.com"),
    ("Delta International Trading", "Trading", "Muscat", "deltaoman.com"),
    ("Dhofar Fisheries & Food Ind.", "Food Processing", "Salalah", "dhofarfisheries.com"),
    ("Dhofar Global Trading", "Hygiene & Industrial", "Muscat", "dhofarglobal.com"),
    ("Dhofar International Dev. (DIDIC)", "Investment", "Salalah", "didic.com"),
    ("Diamond International LLC", "Trading", "Muscat", "diamondoman.com"),
    ("Dynamic Engineering LLC", "Mechanical & Piping", "Sohar", "dynamicoman.com"),
    ("Eagle Burgmann Oman", "Oilfield Seals", "Muscat", "eagleburgmann.com"),
    ("East West Trading Co.", "Trading", "Muscat", "eastwestoman.com"),
    ("Eastern Engineering Enterprises", "Engineering", "Muscat", "easternoman.com"),
    ("Eaton Oman", "Electrical Systems", "Muscat", "eaton.com"),
    ("Emirates Trading Agency Oman", "MEP & Contracting", "Muscat", "etaoman.com"),
    ("Enerflex Oman", "Gas Compression", "Muscat", "enerflex.com"),
    ("Engineering Innovation Design", "Engineering", "Muscat", "eidoman.com"),
    ("Euro Mechanical Oman", "Oil & Gas Maintenance", "Muscat", "euromechanical.com"),
    ("Expro Gulf Oman", "Well Testing & Oilfield", "Muscat", "expro.com"),
    ("Falcon Technical Services", "MEP & Maintenance", "Muscat", "falconoman.com"),
    ("Fawaz Trading & Engineering", "HVAC & Refrigeration", "Muscat", "fawaz.com"),
    ("First National Trading Co.", "Trading", "Muscat", "firstnationaloman.com"),
    ("Future Pipe Industries Oman", "Composite Pipes", "Sohar", "futurepipe.com"),
    ("Galaxy Engineering LLC", "Steel & Fabrication", "Sohar", "galaxyoman.com"),
    ("Global Engineering Systems", "Automation & Controls", "Muscat", "gesoman.com"),
    ("Global Logistics Services Oman", "Freight Forwarding", "Muscat", "glsoman.com"),
    ("Global Mining Co. LLC", "Mining & Minerals", "Muscat", "globalminingoman.com"),
    ("Golden Dunes International", "Trading & Supply", "Muscat", "goldendunesoman.com"),
    ("Gulf Agency Company Oman", "Shipping & Logistics", "Muscat", "gac.com"),
    ("Gulf Engineering & Consultancy", "Engineering", "Muscat", "gecoman.com"),
    ("Gulf Extraction Co. LLC", "Mining & Quarries", "Muscat", "gulfextraction.com"),
    ("Gulf Heavy Industries", "Steel Fabrication", "Sohar", "gulfheavy.com"),
    ("Gulf Hotels Oman Co. SAOG", "Hospitality", "Muscat", "gulfhotelsoman.com"),
    ("Gulf Plastic Industries", "Plastics Manufacturing", "Muscat", "gulfplastic.com"),
    ("Gulf Services & Industrial", "Oilfield Supply", "Muscat", "gsisoman.com"),
    ("Halliburton Worldwide Oman", "Oilfield Services", "Muscat", "halliburton.com"),
    ("Hamptons International Oman", "Real Estate", "Muscat", "hamptonsoman.com"),
    ("Haya Water (Oman Wastewater)", "Water Utilities", "Muscat", "haya.om"),
    ("Hi-Tech Services & Supplies", "Oilfield Equipment", "Muscat", "hitechoman.com"),
    ("Horizon International Trading", "Trading", "Muscat", "horizonoman.com"),
    ("Hydril Oman LLC", "Oil & Gas Equipment", "Muscat", "hydril.com"),
    ("Imperial Trading & Contracting", "Contracting", "Muscat", "imperialoman.com"),
    ("Inma Oman LLC", "Construction Equipment", "Muscat", "inmaoman.com"),
    ("Integrated Engineering Solutions", "Automation & MEP", "Muscat", "iesoman.com"),
    ("Intergulf Trading Co. LLC", "Industrial Supply", "Muscat", "intergulfoman.com"),
    ("International Electric Co.", "Electrical Supply", "Muscat", "iecoman.com"),
    ("International Golden Group Oman", "Defense & Industrial", "Muscat", "iggoman.com"),
    ("Intisar Corporation LLC", "Oilfield & Trading", "Muscat", "intisaroman.com"),
    ("J&P (Oman) LLC", "Infrastructure EPC", "Muscat", "jpoman.com"),
    ("Jotun Paints Oman LLC", "Industrial Coatings", "Muscat", "jotun.com"),
    ("Kaefer Oman LLC", "Industrial Insulation", "Muscat", "kaefer.com"),
    ("Kentz Engineers & Constructors", "Oil & Gas EPC", "Muscat", "kentz.com"),
    ("Khalil Al Khalili Group", "Conglomerate", "Muscat", "alkhaliligroup.com"),
    ("Kone Elevators Oman", "Building Systems", "Muscat", "kone.om"),
    ("Kuehne + Nagel Oman", "Freight & Logistics", "Muscat", "kuehne-nagel.com"),
    ("Lamprell Energy Oman", "Oil & Gas Fabrication", "Muscat", "lamprell.com"),
    ("Landmark Group Oman", "Retail & Logistics", "Muscat", "landmarkgroup.com"),
    ("Linde Gas Oman", "Industrial Gases", "Sohar", "linde.com"),
    ("Maersk Oman", "Shipping & Logistics", "Muscat", "maersk.com"),
    ("Majan Consolidated Co.", "Trading & Contracting", "Muscat", "majanoman.com"),
    ("Majan Electricity Company", "Power Distribution", "Sohar", "majanco.co.om"),
    ("Majan Engineering Consultants", "Engineering", "Muscat", "majaneng.com"),
    ("Majan Mining Co. LLC", "Mining", "Muscat", "majanmining.com"),
    ("Malabar Gold Oman", "Retail & Bullion", "Muscat", "malabargoldanddiamonds.com"),
    ("Mammoet Oman LLC", "Heavy Lifting & Transport", "Muscat", "mammoet.com"),
    ("Marine Services Co. LLC", "Marine & Port", "Muscat", "marineservicesoman.com"),
    ("Marubeni Oman", "Power & Industrial", "Muscat", "marubeni.com"),
    ("McDermott Oman", "Offshore EPC", "Muscat", "mcdermott.com"),
    ("Middle East Engineering", "Engineering", "Muscat", "meeoman.com"),
    ("Modern Building Materials", "Construction Supply", "Muscat", "mbmoman.com"),
    ("Modern Exchange Co. LLC", "Financial Services", "Muscat", "modernexchange.com"),
    ("Modern Trading & Contracting", "Contracting", "Muscat", "modernoman.com"),
    ("Mott MacDonald Oman", "Engineering Consultancy", "Muscat", "mottmac.com"),
    ("MSC Mediterranean Shipping Oman", "Maritime Shipping", "Muscat", "msc.com"),
    ("Multitech LLC", "Engineering & Contracting", "Muscat", "multitechoman.com"),
    ("Muscat Engineering Consultancy", "Engineering", "Muscat", "mecoman.com"),
    ("Muscat Hills Development", "Real Estate", "Muscat", "muscathills.com"),
    ("Muscat International Shipping", "Logistics", "Muscat", "misoman.com"),
    ("Muscat National Holding", "Insurance & Finance", "Muscat", "mnhoman.com"),
    ("Muscat Steel Industries", "Steel Fabrication", "Muscat", "muscatsteel.com"),
    ("National Engineering & Contracting", "Civil Contracting", "Muscat", "necoman.com"),
    ("National Training Institute (NTI)", "Corporate Training", "Muscat", "ntioman.com"),
    ("Nizwa Food Industries", "Food Manufacturing", "Nizwa", "nizwafoods.com"),
    ("Northern Oman Contracting", "Civil & Road", "Sohar", "northernoman.com"),
    ("Oceaneering Oman", "Subsea & Oilfield", "Muscat", "oceaneering.com"),
    ("Oilfields Supply Center Oman", "Oilfield Base", "Muscat", "oscoman.com"),
    ("Oman & Gulf Company LLC", "Civil & Infrastructure", "Muscat", "omandgulf.com"),
    ("Oman Agriculture Development", "Agri Business", "Muscat", "omanagri.com"),
    ("Oman Aluminium Cast LLC", "Aluminium Manufacturing", "Sohar", "omanalucast.com"),
    ("Oman Aluminium Rolling Co.", "Aluminium Rolling", "Sohar", "oarc.om"),
    ("Oman Aviation Services", "Aviation", "Muscat", "omanaviation.com"),
    ("Oman Building & Contracting", "Construction", "Muscat", "obcoman.com"),
    ("Oman Ceramics Company SAOG", "Sanitaryware Mfg", "Sohar", "omanceramics.com"),
    ("Oman Chemical Co. LLC", "Industrial Chemicals", "Muscat", "omanchem.com"),
    ("Oman Computer Services (OCS)", "Enterprise IT", "Muscat", "ocsoman.com"),
    ("Oman Concrete Products", "Precast Concrete", "Muscat", "omanconcrete.com"),
    ("Oman Construction & Maintenance", "Industrial Maintenance", "Muscat", "ocmoman.com"),
    ("Oman Engineering & Contracting", "EPC Contracting", "Muscat", "oecoman.com"),
    ("Oman Filters Industry Co.", "Automotive Mfg", "Muscat", "omanfilters.com"),
    ("Oman Foodstuff Factory", "Food Manufacturing", "Muscat", "omanfoodstuff.com"),
    ("Oman Formaldehyde Chemical", "Petrochemicals", "Sohar", "omanformaldehyde.com"),
    ("Oman Gulf Enterprises", "Trading & Supply", "Muscat", "omangulf.com"),
    ("Oman Industrial Gas Co.", "Industrial Gases", "Muscat", "oigoman.com"),
    ("Oman International Container Terminal", "Port Terminal", "Sohar", "oict.com.om"),
    ("Oman Investment & Finance (OIFC)", "Billing & Utilities", "Muscat", "oifcoman.com"),
    ("Oman Medical Projects Co.", "Healthcare", "Muscat", "omanmedical.com"),
    ("Oman Metal Industries", "Metal Fabrication", "Sohar", "omanmetal.com"),
    ("Oman Modern Electronics", "Electronics Distribution", "Muscat", "omeoman.com"),
    ("Oman National Dairy Products", "Dairy Manufacturing", "Muscat", "ondp.com"),
    ("Oman Oasis Water", "Beverage Distribution", "Muscat", "omanoasis.com"),
    ("Oman Oilfields Supply", "Oilfield Equipment", "Muscat", "oosoman.com"),
    ("Oman Polypropylene LLC", "Petrochemicals", "Sohar", "oman-pp.com"),
    ("Oman Quarry Co. LLC", "Mining & Aggregates", "Muscat", "omanquarry.com"),
    ("Oman Sales & Services LLC", "Trading & Distribution", "Muscat", "omansales.com"),
    ("Oman Salt Company LLC", "Industrial Minerals", "Muscat", "omansalt.com"),
    ("Oman Shapoorji Construction", "Building & Civil", "Muscat", "osc-oman.com"),
    ("Oman Solar Systems Co.", "Renewable Energy", "Muscat", "omansolar.com"),
    ("Oman Steel Co. LLC", "Steel Trading & Fab", "Muscat", "omansteel.com"),
    ("Oman Switchgear & Lamp Ind.", "Electrical Mfg", "Muscat", "omanswitchgear.com"),
    ("Oman Technical Agencies", "Oilfield Supply", "Muscat", "otaoman.com"),
    ("Oman Trading Establishment (OTE)", "Automotive & Industrial", "Muscat", "otegroup.com"),
    ("Oman Transport & Contracting", "Logistics & Civil", "Muscat", "otcoman.com"),
    ("Oman Vegetable Oils & Deriv.", "Food Manufacturing", "Salalah", "ovod.com"),
    ("Oman Water & Power Procurement", "Utilities", "Muscat", "omanpwp.om"),
    ("Oman Welding & Fabrication", "Mechanical Engineering", "Sohar", "omanwelding.com"),
    ("Orient Express Trading", "Trading", "Muscat", "orientoman.com"),
    ("Otis Elevator Oman", "Building Systems", "Muscat", "otis.com"),
    ("Punj Lloyd Oman", "Pipeline & EPC", "Muscat", "punjlloyd.com"),
    ("Qalhat LNG SAOC", "Energy & LNG", "Sur", "qalhatlng.com"),
    ("Ramniklal B. Kothary & Co.", "FMCG Distribution", "Muscat", "rbkoman.com"),
    ("Red Sea Housing Services Oman", "Modular Buildings", "Duqm", "redseahousing.com"),
    ("Reliance Contracting Co.", "Civil & MEP", "Muscat", "relianceoman.com"),
    ("Riyam Engineering & Services", "Engineering", "Muscat", "riyamoman.com"),
    ("Royal & Sun Alliance Oman", "Insurance", "Muscat", "rsagroup.com"),
    ("Rusayl Industrial Estate", "Industrial Zone", "Muscat", "rusayl.om"),
    ("Safeway Trading & Contracting", "Trading", "Muscat", "safewayoman.com"),
    ("Saham Trading & Contracting", "Contracting", "Sohar", "sahamoman.com"),
    ("Saipem Oman", "Oil & Gas EPC", "Muscat", "saipem.com"),
    ("Salalah Logistics Services", "Port Logistics", "Salalah", "salalahlogistics.com"),
    ("Sami Trading & Contracting", "Contracting", "Muscat", "samioman.com"),
    ("Samsung Engineering Oman", "Refinery & EPC", "Sohar", "samsungengineering.com"),
    ("Schlumberger Oman & Co.", "Oilfield Technology", "Muscat", "slb.com"),
    ("Schneider Electric Oman", "Energy Automation", "Muscat", "se.com"),
    ("Seeb Trading & Contracting", "Contracting", "Muscat", "seeboman.com"),
    ("SGS Oman", "Inspection & Testing", "Muscat", "sgs.com"),
    ("Shaksy Group", "Conglomerate", "Muscat", "shaksygroup.com"),
    ("Siemens Oman", "Industrial & Energy", "Muscat", "siemens.com"),
    ("Sohar Chemical Industries", "Chemicals", "Sohar", "soharchemical.com"),
    ("Sohar Engineering & Contracting", "Engineering", "Sohar", "sohareng.com"),
    ("Sohar International Urea (SIUCCI)", "Fertilizers", "Sohar", "siucci.com"),
    ("Sohar Shipping & Transport", "Port Logistics", "Sohar", "soharshipping.com"),
    ("Standard Chartered Oman", "Corporate Banking", "Muscat", "sc.com"),
    ("Star Technical Services", "MEP & Industrial", "Muscat", "staroman.com"),
    ("Suez Oman", "Water & Environment", "Muscat", "suez.com"),
    ("Sur Industrial Estate", "Industrial Zone", "Sur", "sur.om"),
    ("Tawoos Power & Telecom", "Utilities & Telecom", "Muscat", "tawoospower.com"),
    ("Technip Energies Oman", "Oil & Gas EPC", "Muscat", "technipenergies.com"),
    ("Tecnicas Reunidas Oman", "Refinery EPC", "Duqm", "tecnicasreunidas.es"),
    ("TotalEnergies Oman", "Energy & Renewables", "Muscat", "totalenergies.com"),
    ("United Engineering Projects", "Engineering", "Muscat", "uepoman.com"),
    ("Universal Engineering Services", "Engineering & Supply", "Muscat", "uesoman.com"),
    ("Veolia Oman", "Water & Waste Utilities", "Muscat", "veolia.com"),
    ("Weatherford Bin Hamoodah", "Oilfield Services", "Muscat", "weatherford.com"),
    ("Worley Oman", "Engineering & EPC", "Muscat", "worley.com"),
    ("Yokogawa Oman", "Industrial Automation", "Muscat", "yokogawa.com"),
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
    to_scan = [f for f in TIER2_OMAN_FIRMS if f"https://www.{f[3]}".lower() not in seen_sites]
    print(f"Scanning {len(to_scan)} Tier-2 Omani LLCs (25 Workers)...")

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