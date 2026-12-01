import re
import pandas as pd
from datetime import datetime

VATIN_PATTERN = re.compile(r"^OM\d{10}$")
ISO_DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def clean_str(val):
    if pd.isna(val):
        return ""
    return str(val).strip()


def validate_invoices(df: pd.DataFrame):
    """
    Har invoice row ko Oman Fawtara (PINT-OM) pre-validation rules par check karta hai.
    Returns: (validated_df, summary_dict)
    """
    df = df.copy()

    # Duplicate invoice numbers pehle hi pakad lo
    inv_series = df["Invoice_Number"].apply(clean_str)
    duplicate_inv_nums = set(inv_series[inv_series.duplicated(keep=False) & (inv_series != "")])

    statuses = []
    critical_errors_list = []
    warnings_list = []
    error_counts = []
    risk_exposure_list = []
    error_breakdown = {}

    def record_error(rule_name, bucket):
        bucket.append(rule_name)
        error_breakdown[rule_name] = error_breakdown.get(rule_name, 0) + 1

    for _, row in df.iterrows():
        critical = []
        warnings = []

        inv_num = clean_str(row.get("Invoice_Number"))
        inv_date_raw = row.get("Invoice_Date")
        inv_type = clean_str(row.get("Invoice_Type"))
        orig_ref = clean_str(row.get("Original_Invoice_Ref"))
        seller_ar = clean_str(row.get("Seller_Name_AR"))
        seller_vatin = clean_str(row.get("Seller_VATIN"))
        buyer_ar = clean_str(row.get("Buyer_Name_AR"))
        buyer_vatin = clean_str(row.get("Buyer_VATIN"))
        currency = clean_str(row.get("Currency"))
        tax_cat = clean_str(row.get("Tax_Category"))

        vat_rate = pd.to_numeric(row.get("VAT_Rate_Pct"), errors="coerce")
        net_amt = pd.to_numeric(row.get("Net_Amount_OMR"), errors="coerce")
        vat_amt = pd.to_numeric(row.get("VAT_Amount_OMR"), errors="coerce")
        gross_amt = pd.to_numeric(row.get("Gross_Total_OMR"), errors="coerce")

        # 1. Invoice Number & Duplicate Check
        if not inv_num:
            record_error("Missing Invoice Number", critical)
        elif inv_num in duplicate_inv_nums:
            record_error("Duplicate Invoice Number", critical)

        # 2. ISO Date Format Check (YYYY-MM-DD)
        if pd.isna(inv_date_raw) or clean_str(inv_date_raw) == "":
            record_error("Missing Invoice Date", critical)
        elif isinstance(inv_date_raw, (datetime, pd.Timestamp)):
            pass  # Valid Excel date object
        else:
            date_str = clean_str(inv_date_raw)
            if not ISO_DATE_PATTERN.match(date_str):
                record_error("Non-ISO Date Format (Use YYYY-MM-DD)", critical)

        # 3. Currency ISO Code Check (Strictly OMR)
        if currency != "OMR":
            record_error(f"Invalid Currency Code '{currency}' (Must be OMR)", critical)

        # 4. Seller & Buyer VATIN Format Check (OM + 10 digits)
        if not seller_vatin:
            record_error("Missing Seller VATIN", critical)
        elif not VATIN_PATTERN.match(seller_vatin):
            record_error("Invalid Seller VATIN Format", critical)

        if not buyer_vatin:
            record_error("Missing Buyer VATIN", critical)
        elif not VATIN_PATTERN.match(buyer_vatin):
            record_error("Invalid Buyer VATIN Format", critical)

        # 5. Credit Note Original Invoice Reference Check
        if inv_type.lower() == "credit note" and not orig_ref:
            record_error("Credit Note Missing Original Invoice Ref", critical)

        # 6. Oman VAT Category vs Rate Logic Check
        if pd.isna(vat_rate):
            record_error("Missing/Invalid VAT Rate", critical)
        else:
            if tax_cat.lower() == "standard" and round(vat_rate, 2) != 5.0:
                record_error("Standard VAT Category Must Have 5% Rate", critical)
            elif tax_cat.lower() in ("zero-rated", "exempt") and round(vat_rate, 2) != 0.0:
                record_error(f"{tax_cat} Category Must Have 0% Rate", critical)

        # 7. OMR 3-Decimal (Baisa) Arithmetic Reconciliation Check
        if pd.isna(net_amt) or pd.isna(vat_amt) or pd.isna(gross_amt):
            record_error("Missing/Corrupt Monetary Amount", critical)
        else:
            expected_vat = round(net_amt * (vat_rate / 100.0), 3) if not pd.isna(vat_rate) else vat_amt
            expected_gross = round(net_amt + vat_amt, 3)

            if abs(vat_amt - expected_vat) > 0.002:
                record_error("VAT Calculation / 3-Decimal Baisa Mismatch", critical)
            if abs(gross_amt - expected_gross) > 0.002:
                record_error("Gross Total (Net + VAT) Mismatch", critical)

        # 8. Bilingual Arabic Field Warning
        if not seller_ar:
            warnings.append("Missing Seller Arabic Name")
        if not buyer_ar:
            warnings.append("Missing Buyer Arabic Name")

        # Final Row Status & OMR Value at Risk
        if critical:
            status = "FAIL"
            risk_omr = round(abs(gross_amt), 3) if not pd.isna(gross_amt) else 0.0
        elif warnings:
            status = "WARNING"
            risk_omr = 0.0
        else:
            status = "PASS"
            risk_omr = 0.0

        statuses.append(status)
        critical_errors_list.append(" | ".join(critical))
        warnings_list.append(" | ".join(warnings))
        error_counts.append(len(critical))
        risk_exposure_list.append(risk_omr)

    df["Validation_Status"] = statuses
    df["Error_Count"] = error_counts
    df["Critical_Errors"] = critical_errors_list
    df["Warnings"] = warnings_list
    df["Risk_Exposure_OMR"] = risk_exposure_list

    total_invoices = len(df)
    failed_count = int((df["Validation_Status"] == "FAIL").sum())
    warning_count = int((df["Validation_Status"] == "WARNING").sum())
    passed_count = int((df["Validation_Status"] == "PASS").sum())

    total_value_omr = round(df["Gross_Total_OMR"].abs().sum(), 3)
    value_at_risk_omr = round(df["Risk_Exposure_OMR"].sum(), 3)
    rejection_rate_pct = round((failed_count / total_invoices) * 100, 1) if total_invoices else 0.0

    summary = {
        "total_invoices": total_invoices,
        "passed": passed_count,
        "warnings": warning_count,
        "failed": failed_count,
        "rejection_rate_pct": rejection_rate_pct,
        "total_value_omr": total_value_omr,
        "value_at_risk_omr": value_at_risk_omr,
        "error_breakdown": dict(sorted(error_breakdown.items(), key=lambda x: x[1], reverse=True)),
    }

    return df, summary


if __name__ == "__main__":
    sample_df = pd.read_excel("oman_erp_invoices_sample.xlsx")
    result_df, stats = validate_invoices(sample_df)

    print("\n=== OMAN FAWTARA (PINT-OM) PRE-VALIDATION SUMMARY ===")
    print(f"Total Invoices Scanned : {stats['total_invoices']}")
    print(f"PASS (Ready for ASP)   : {stats['passed']}")
    print(f"WARNING (Review Needed): {stats['warnings']}")
    print(f"FAIL (Will Reject)     : {stats['failed']} ({stats['rejection_rate_pct']}%)")
    print(f"Total Batch Value      : OMR {stats['total_value_omr']:,.3f}")
    print(f"Cashflow at Risk       : OMR {stats['value_at_risk_omr']:,.3f}")
    print("\nTop Rejection Reasons:")
    for err, count in stats["error_breakdown"].items():
        print(f"  - {err}: {count} invoice(s)")