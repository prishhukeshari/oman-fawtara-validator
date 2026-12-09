import csv
import os
import random
import smtplib
import ssl
import time
from datetime import datetime, timezone, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

LEADS_CSV = "oman_fawtara_leads.csv"
SENDER_NAME = "Priyansh"
DEFAULT_APP_URL = "https://oman-fawtara-validator.streamlit.app"

OMAN_TZ = timezone(timedelta(hours=4))


def load_leads():
    with open(LEADS_CSV, "r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def save_leads(rows):
    fieldnames = ["Company_Name", "Sector", "City", "Email", "Website", "Status", "Sent_Date"]
    with open(LEADS_CSV, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def build_high_response_email(sender_email: str, lead: dict, app_url: str) -> MIMEMultipart:
    company = lead.get("Company_Name", "").strip() or "your finance team"
    sector = lead.get("Sector", "B2B").strip()
    recipient = lead["Email"].strip()

    subjects = [
        f"Fawtara (PINT-OM) readiness check for {company} — 50-invoice free audit",
        f"1 April 2027 Oman Fawtara mandate: quick XML pre-check for {company}",
        f"{company} — preventing PINT-OM invoice rejections before April 2027",
    ]

    msg = MIMEMultipart("alternative")
    msg["From"] = f"{SENDER_NAME} <{sender_email}>"
    msg["To"] = recipient
    msg["Subject"] = random.choice(subjects)

    text_body = f"""Hi {company} Finance & Tax Team,

With Oman Tax Authority's Fawtara mandate (Decision 189/2026) going live on 1 April 2027 for OMR 5M+ businesses, legacy ERP exports (SAP, Oracle, Tally, and Excel) frequently fail PINT-OM XML validation—freezing buyer payments and delaying input VAT recovery.

Across {sector} firms in Oman, 3 recurring issues cause immediate Fawtara rejection:
1. Missing or invalid Buyer/Seller VATIN formats (OM + 10 digits)
2. 3-decimal OMR baisa rounding mismatches (Net + 5% VAT vs Gross Total)
3. Unlinked Credit Notes or non-ISO currency/date codes

I built Fawtara Guard — a lightweight pre-validation & PINT-OM UBL 2.1 XML conversion engine built specifically for Omani finance teams. Before invoices go to your Accredited Service Provider (ASP), it blocks every rejection error and generates clean ASP-ready XML batches.

Live interactive engine: {app_url}

Complimentary 24-Hour Readiness Audit:
Reply with a redacted sample of 50 recent invoices (dummy party names are completely fine). I will run it through our PINT-OM engine and send back a 3-sheet Excel Diagnostic Report showing your exact rejection rate and OMR cashflow exposure within 24 hours.

Worth running a quick check on 50 sample invoices this week?

Best regards,
{SENDER_NAME}
Fawtara Guard | Oman PINT-OM Pre-Validation & Reconciliation
{app_url}
"""

    html_body = f"""
    <div style="font-family: Arial, Helvetica, sans-serif; font-size: 14px; color: #1a202c; line-height: 1.6; max-width: 620px;">
      <p>Hi <strong>{company}</strong> Finance &amp; Tax Team,</p>

      <p>With Oman Tax Authority's <strong>Fawtara mandate (Decision 189/2026)</strong> going live on <strong>1 April 2027</strong> for OMR 5M+ businesses, raw ERP exports (SAP, Oracle, Tally, and Excel) frequently fail PINT-OM XML validation—freezing buyer payments and delaying input VAT claims.</p>

      <p>Across <strong>{sector}</strong> companies in Oman, 3 silent ERP errors cause immediate Fawtara rejection:</p>
      <ul style="padding-left: 20px; color: #2d3748;">
        <li><strong>VATIN Format Gaps:</strong> Missing or malformed Buyer/Seller VATINs (<code>OM</code> + 10 digits).</li>
        <li><strong>3-Decimal Baisa Mismatches:</strong> 2-decimal rounding bugs where <code>Net + 5% VAT &ne; Gross Total</code>.</li>
        <li><strong>Schema Breaks:</strong> Credit notes missing original invoice references or non-ISO <code>RO</code> currency tags.</li>
      </ul>

      <p>I built <strong>Fawtara Guard</strong>—a pre-validation and PINT-OM UBL 2.1 XML middleware for Omani finance teams. Before invoices reach your Accredited Service Provider (ASP), it flags every rejection error and exports ASP-ready XML batches.</p>

      <p style="background-color: #f0f4f8; border-left: 4px solid #1b365d; padding: 12px 14px;">
        <strong>Complimentary 24-Hour Readiness Audit:</strong><br>
        Reply with a redacted sample of <strong>50 recent invoices</strong> (dummy party names are completely fine). I will run a full PINT-OM diagnostic and send back a 3-sheet Excel Audit Report showing your exact rejection rate and OMR cashflow at risk within 24 hours.
      </p>

      <p>You can also preview the live engine here: <a href="{app_url}" style="color: #2b6cb0; font-weight: bold;">{app_url}</a></p>

      <p>Open to testing a 50-invoice sample batch this week?</p>

      <p style="margin-top: 20px;">
        Best regards,<br>
        <strong>{SENDER_NAME}</strong><br>
        <span style="color: #4a5568; font-size: 13px;">Fawtara Guard &mdash; Oman PINT-OM Pre-Validation &amp; Reconciliation</span>
      </p>
    </div>
    """

    msg.attach(MIMEText(text_body, "plain", "utf-8"))
    msg.attach(MIMEText(html_body, "html", "utf-8"))
    return msg


def run_daily_outreach():
    gmail_user = os.getenv("GMAIL_USER", "").strip()
    gmail_pass = os.getenv("GMAIL_APP_PASSWORD", "").strip()
    app_url = os.getenv("APP_URL", "").strip() or DEFAULT_APP_URL

    if not gmail_user or not gmail_pass:
        raise ValueError("Missing GMAIL_USER or GMAIL_APP_PASSWORD in GitHub Secrets!")

    if not os.path.exists(LEADS_CSV):
        print(f"'{LEADS_CSV}' not found. Run find_oman_buyers.py first.")
        return

    rows = load_leads()
    pending_indices = [i for i, r in enumerate(rows) if r.get("Status", "").strip().upper() == "PENDING"]

    if not pending_indices:
        print("All leads in CSV have already been emailed! Run find_oman_buyers.py to add fresh leads.")
        return

    daily_quota = random.randint(5, 7)
    batch_indices = pending_indices[:daily_quota]
    oman_now = datetime.now(OMAN_TZ).strftime("%Y-%m-%d %H:%M:%S GST")

    print(f"[{oman_now}] Starting outreach batch: {len(batch_indices)} emails queued (Quota: {daily_quota}).")

    context = ssl.create_default_context()
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context) as server:
        server.login(gmail_user, gmail_pass)

        for count, idx in enumerate(batch_indices, start=1):
            lead = rows[idx]
            try:
                msg = build_high_response_email(gmail_user, lead, app_url)
                server.sendmail(gmail_user, lead["Email"].strip(), msg.as_string())

                sent_stamp = datetime.now(OMAN_TZ).strftime("%Y-%m-%d %H:%M GST")
                rows[idx]["Status"] = "SENT"
                rows[idx]["Sent_Date"] = sent_stamp
                save_leads(rows)

                print(f"  ({count}/{len(batch_indices)}) SENT -> {lead['Company_Name']} <{lead['Email']}> at {sent_stamp}")

                if count < len(batch_indices):
                    gap_seconds = random.randint(120, 180)  # Exact 2 to 3 minutes gap
                    print(f"  Waiting {gap_seconds} seconds (~{gap_seconds / 60:.1f} mins) before next email...")
                    time.sleep(gap_seconds)

            except Exception as err:
                print(f"  FAILED -> {lead['Email']}: {err}")
                rows[idx]["Status"] = "ERROR"
                save_leads(rows)

    print("Daily outreach batch complete!")


if __name__ == "__main__":
    run_daily_outreach()
