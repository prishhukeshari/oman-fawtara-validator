import re
import pandas as pd

TARGET_SCHEMA = [
    "Invoice_Number",
    "Invoice_Date",
    "Invoice_Type",
    "Original_Invoice_Ref",
    "Seller_Name_EN",
    "Seller_Name_AR",
    "Seller_VATIN",
    "Buyer_Name_EN",
    "Buyer_Name_AR",
    "Buyer_VATIN",
    "Currency",
    "Tax_Category",
    "VAT_Rate_Pct",
    "Net_Amount_OMR",
    "VAT_Amount_OMR",
    "Gross_Total_OMR",
]

DEFAULT_VALUES = {
    "Invoice_Type": "Tax Invoice",
    "Original_Invoice_Ref": "",
    "Seller_Name_AR": "",
    "Buyer_Name_AR": "",
    "Currency": "OMR",
    "Tax_Category": "Standard",
    "VAT_Rate_Pct": 5.0,
}

SYNONYMS = {
    "Invoice_Number": [
        "invoice number", "invoice no", "inv no", "inv num", "invoice id",
        "bill no", "doc no", "document number", "voucher no", "ref no", "invoice #"
    ],
    "Invoice_Date": [
        "invoice date", "inv date", "bill date", "date", "doc date",
        "document date", "posting date", "issue date"
    ],
    "Invoice_Type": [
        "invoice type", "doc type", "document type", "voucher type", "type", "tx type"
    ],
    "Original_Invoice_Ref": [
        "original invoice ref", "original invoice", "orig inv", "ref invoice",
        "original doc", "against invoice", "credit ref", "parent invoice"
    ],
    "Seller_Name_EN": [
        "seller name en", "seller name", "supplier name", "vendor name",
        "company name", "seller", "supplier", "from party", "issuer name"
    ],
    "Seller_Name_AR": [
        "seller name ar", "seller arabic", "supplier arabic", "vendor arabic", "seller ar"
    ],
    "Seller_VATIN": [
        "seller vatin", "seller vat", "supplier vatin", "supplier vat",
        "vendor vat", "seller tax id", "our vatin", "company vat", "supplier tin",
        "our tax id", "seller vat reg"
    ],
    "Buyer_Name_EN": [
        "buyer name en", "buyer name", "customer name", "client name",
        "party name", "buyer", "customer", "to party", "bill to"
    ],
    "Buyer_Name_AR": [
        "buyer name ar", "buyer arabic", "customer arabic", "client arabic", "buyer ar"
    ],
    "Buyer_VATIN": [
        "buyer vatin", "buyer vat", "customer vatin", "customer vat",
        "client vat", "buyer tax id", "customer tax id", "client tax id",
        "customer tax no", "party vat", "customer tin", "buyer vat reg", "tax id"
    ],
    "Currency": [
        "currency", "curr", "ccy", "currency code", "inv currency"
    ],
    "Tax_Category": [
        "tax category", "vat category", "tax code", "vat code", "tax type", "vat type"
    ],
    "VAT_Rate_Pct": [
        "vat rate pct", "vat rate", "tax rate", "vat %", "tax %", "vat pct", "gst rate"
    ],
    "Net_Amount_OMR": [
        "net amount omr", "net amount", "taxable amount", "sub total", "subtotal",
        "net total", "amount excl vat", "base amount", "net omr", "net value"
    ],
    "VAT_Amount_OMR": [
        "vat amount omr", "vat amount", "tax amount", "vat 5%", "output vat",
        "vat omr", "total vat", "vat value", "tax omr"
    ],
    "Gross_Total_OMR": [
        "gross total omr", "gross total", "grand total", "total amount",
        "invoice total", "total incl vat", "net payable", "total omr", "gross amount"
    ],
}


def _normalize(text: str) -> str:
    cleaned = re.sub(r"[^a-z0-9%]+", " ", str(text).lower()).strip()
    return re.sub(r"\s+", " ", cleaned)


def auto_map_columns(raw_columns) -> dict:
    norm_source = {col: _normalize(col) for col in raw_columns}
    used_sources = set()
    mapping = {target: None for target in TARGET_SCHEMA}

    for target in TARGET_SCHEMA:
        target_norm = _normalize(target)
        candidates = [target_norm] + [_normalize(s) for s in SYNONYMS.get(target, [])]

        for src_col, src_norm in norm_source.items():
            if src_col in used_sources:
                continue
            if src_norm in candidates:
                mapping[target] = src_col
                used_sources.add(src_col)
                break

    for target in TARGET_SCHEMA:
        if mapping[target] is not None:
            continue
        candidates = [_normalize(s) for s in SYNONYMS.get(target, [])]

        for src_col, src_norm in norm_source.items():
            if src_col in used_sources or not src_norm:
                continue
            if any(cand in src_norm or src_norm in cand for cand in candidates if len(cand) >= 4):
                mapping[target] = src_col
                used_sources.add(src_col)
                break

    return mapping


def apply_column_mapping(raw_df: pd.DataFrame, mapping: dict) -> pd.DataFrame:
    mapped_df = pd.DataFrame(index=raw_df.index)

    for target in TARGET_SCHEMA:
        src_col = mapping.get(target)
        if src_col and src_col in raw_df.columns:
            mapped_df[target] = raw_df[src_col]
        else:
            mapped_df[target] = DEFAULT_VALUES.get(target, "")

    return mapped_df


def create_messy_erp_sample(filename="messy_tally_sap_sample.xlsx"):
    data = [
        {
            "Inv No.": "SAP-9001",
            "Bill Date": "2027-04-05",
            "Supplier Name": "Al-Maha Oilfield Services LLC",
            "Our VATIN": "OM1100012345",
            "Customer Name": "Muscat EPC Contracting LLC",
            "Customer Tax ID": "OM1100077889",
            "CCY": "OMR",
            "Taxable Amount": 4500.000,
            "VAT 5%": 225.000,
            "Grand Total": 4725.000,
        },
        {
            "Inv No.": "SAP-9002",
            "Bill Date": "06/04/2027",
            "Supplier Name": "Al-Maha Oilfield Services LLC",
            "Our VATIN": "OM1100012345",
            "Customer Name": "Barka Steel Fabrication LLC",
            "Customer Tax ID": "1100044556",
            "CCY": "RO",
            "Taxable Amount": 1200.500,
            "VAT 5%": 60.025,
            "Grand Total": 1260.525,
        },
        {
            "Inv No.": "SAP-9003",
            "Bill Date": "2027-04-08",
            "Supplier Name": "Sohar Industrial Trading LLC",
            "Our VATIN": "OM1100054321",
            "Customer Name": "Salalah Port Logistics SPC",
            "Customer Tax ID": "OM1100066554",
            "CCY": "OMR",
            "Taxable Amount": 8900.250,
            "VAT 5%": 445.013,
            "Grand Total": 9345.263,
        },
    ]
    df = pd.DataFrame(data)
    df.to_excel(filename, index=False)
    print(f"Done! '{filename}' generate ho gayi hai (messy ERP headers ke sath).")


if __name__ == "__main__":
    create_messy_erp_sample()