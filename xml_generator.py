import io
import re
import zipfile
from datetime import datetime
import xml.etree.ElementTree as ET
from xml.dom import minidom
import pandas as pd

NS_INVOICE = "urn:oasis:names:specification:ubl:schema:xsd:Invoice-2"
NS_CREDIT = "urn:oasis:names:specification:ubl:schema:xsd:CreditNote-2"
NS_CAC = "urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"
NS_CBC = "urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2"


def _clean_str(val) -> str:
    if pd.isna(val):
        return ""
    return str(val).strip()


def _format_date(val) -> str:
    if isinstance(val, (datetime, pd.Timestamp)):
        return val.strftime("%Y-%m-%d")
    return _clean_str(val)


def _fmt_omr(val) -> str:
    try:
        return f"{abs(float(val)):.3f}"
    except (ValueError, TypeError):
        return "0.000"


def _tax_category_code(tax_cat: str) -> str:
    cat = tax_cat.lower().strip()
    if cat == "standard":
        return "S"
    if cat == "zero-rated":
        return "Z"
    if cat == "exempt":
        return "E"
    return "S"


def build_pint_om_xml(row: pd.Series) -> bytes:
    """
    Ek single valid invoice row ko PINT-OM UBL 2.1 XML (UTF-8) me convert karta hai.
    """
    inv_type = _clean_str(row.get("Invoice_Type")).lower()
    is_credit_note = inv_type == "credit note"

    root_tag = "CreditNote" if is_credit_note else "Invoice"
    root_ns = NS_CREDIT if is_credit_note else NS_INVOICE

    ET.register_namespace("", root_ns)
    ET.register_namespace("cac", NS_CAC)
    ET.register_namespace("cbc", NS_CBC)

    root = ET.Element(
        f"{{{root_ns}}}{root_tag}",
        {
            "xmlns:cac": NS_CAC,
            "xmlns:cbc": NS_CBC,
        },
    )

    def add_cbc(parent, tag, text, attrib=None):
        el = ET.SubElement(parent, f"{{{NS_CBC}}}{tag}", attrib or {})
        el.text = str(text)
        return el

    def add_cac(parent, tag):
        return ET.SubElement(parent, f"{{{NS_CAC}}}{tag}")

    inv_num = _clean_str(row.get("Invoice_Number"))
    inv_date = _format_date(row.get("Invoice_Date"))
    currency = _clean_str(row.get("Currency")) or "OMR"
    orig_ref = _clean_str(row.get("Original_Invoice_Ref"))

    seller_en = _clean_str(row.get("Seller_Name_EN"))
    seller_ar = _clean_str(row.get("Seller_Name_AR"))
    seller_vatin = _clean_str(row.get("Seller_VATIN"))

    buyer_en = _clean_str(row.get("Buyer_Name_EN"))
    buyer_ar = _clean_str(row.get("Buyer_Name_AR"))
    buyer_vatin = _clean_str(row.get("Buyer_VATIN"))

    tax_cat = _clean_str(row.get("Tax_Category")) or "Standard"
    cat_code = _tax_category_code(tax_cat)
    vat_rate = float(row.get("VAT_Rate_Pct") or 0.0)

    net_str = _fmt_omr(row.get("Net_Amount_OMR"))
    vat_str = _fmt_omr(row.get("VAT_Amount_OMR"))
    gross_str = _fmt_omr(row.get("Gross_Total_OMR"))

    # Peppol PINT-OM Header Identifiers
    add_cbc(root, "CustomizationID", "urn:peppol:pint:billing-1@om-1")
    add_cbc(root, "ProfileID", "urn:peppol:bis:billing")
    add_cbc(root, "ID", inv_num)
    add_cbc(root, "IssueDate", inv_date)

    if is_credit_note:
        add_cbc(root, "CreditNoteTypeCode", "381")
    else:
        add_cbc(root, "InvoiceTypeCode", "380")

    add_cbc(root, "DocumentCurrencyCode", currency)

    # Credit Note Original Invoice Reference
    if is_credit_note and orig_ref:
        billing_ref = add_cac(root, "BillingReference")
        inv_doc_ref = add_cac(billing_ref, "InvoiceDocumentReference")
        add_cbc(inv_doc_ref, "ID", orig_ref)

    # Helper to build Party block (Seller / Buyer)
    def build_party(parent_cac_name, name_en, name_ar, vatin):
        wrapper = add_cac(root, parent_cac_name)
        party = add_cac(wrapper, "Party")

        # Bilingual Party Names
        if name_en:
            pn_en = add_cac(party, "PartyName")
            add_cbc(pn_en, "Name", name_en)
        if name_ar:
            pn_ar = add_cac(party, "PartyName")
            add_cbc(pn_ar, "Name", name_ar, {"languageID": "ar"})

        # Postal Address (Oman default)
        addr = add_cac(party, "PostalAddress")
        country = add_cac(addr, "Country")
        add_cbc(country, "IdentificationCode", "OM")

        # VATIN Tax Scheme
        party_tax = add_cac(party, "PartyTaxScheme")
        add_cbc(party_tax, "CompanyID", vatin)
        tax_scheme = add_cac(party_tax, "TaxScheme")
        add_cbc(tax_scheme, "ID", "VAT")

        # Legal Entity
        legal = add_cac(party, "PartyLegalEntity")
        add_cbc(legal, "RegistrationName", name_en or name_ar)

    build_party("AccountingSupplierParty", seller_en, seller_ar, seller_vatin)
    build_party("AccountingCustomerParty", buyer_en, buyer_ar, buyer_vatin)

    # Tax Total & Subtotal
    tax_total = add_cac(root, "TaxTotal")
    add_cbc(tax_total, "TaxAmount", vat_str, {"currencyID": currency})

    tax_sub = add_cac(tax_total, "TaxSubtotal")
    add_cbc(tax_sub, "TaxableAmount", net_str, {"currencyID": currency})
    add_cbc(tax_sub, "TaxAmount", vat_str, {"currencyID": currency})

    tax_cat_el = add_cac(tax_sub, "TaxCategory")
    add_cbc(tax_cat_el, "ID", cat_code)
    add_cbc(tax_cat_el, "Percent", f"{vat_rate:.2f}")
    ts = add_cac(tax_cat_el, "TaxScheme")
    add_cbc(ts, "ID", "VAT")

    # Legal Monetary Total
    monetary = add_cac(root, "LegalMonetaryTotal")
    add_cbc(monetary, "LineExtensionAmount", net_str, {"currencyID": currency})
    add_cbc(monetary, "TaxExclusiveAmount", net_str, {"currencyID": currency})
    add_cbc(monetary, "TaxInclusiveAmount", gross_str, {"currencyID": currency})
    add_cbc(monetary, "PayableAmount", gross_str, {"currencyID": currency})

    # Line Item (Summary Level Line)
    line_tag = "CreditNoteLine" if is_credit_note else "InvoiceLine"
    qty_tag = "CreditedQuantity" if is_credit_note else "InvoicedQuantity"

    line = add_cac(root, line_tag)
    add_cbc(line, "ID", "1")
    add_cbc(line, qty_tag, "1", {"unitCode": "C62"})
    add_cbc(line, "LineExtensionAmount", net_str, {"currencyID": currency})

    item = add_cac(line, "Item")
    add_cbc(item, "Name", f"{inv_type} - {inv_num}")
    cls_tax = add_cac(item, "ClassifiedTaxCategory")
    add_cbc(cls_tax, "ID", cat_code)
    add_cbc(cls_tax, "Percent", f"{vat_rate:.2f}")
    cls_ts = add_cac(cls_tax, "TaxScheme")
    add_cbc(cls_ts, "ID", "VAT")

    price = add_cac(line, "Price")
    add_cbc(price, "PriceAmount", net_str, {"currencyID": currency})

    # Pretty-print UTF-8 XML
    raw_xml = ET.tostring(root, encoding="utf-8")
    pretty_xml = minidom.parseString(raw_xml).toprettyxml(indent="  ", encoding="utf-8")
    return pretty_xml


def generate_pint_om_zip(validated_df: pd.DataFrame, output_zip_path: str = None):
    """
    Sirf valid (non-FAIL) invoices ka PINT-OM XML banakar ek .zip archive return karta hai.
    Returns: (zip_bytes_or_path, exported_count, skipped_count)
    """
    valid_df = validated_df[validated_df["Validation_Status"] != "FAIL"].copy()
    skipped_count = int((validated_df["Validation_Status"] == "FAIL").sum())
    exported_count = len(valid_df)

    buffer = io.BytesIO()
    target = output_zip_path if output_zip_path else buffer

    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as zf:
        for idx, (_, row) in enumerate(valid_df.iterrows(), start=1):
            inv_num = _clean_str(row.get("Invoice_Number")) or f"INV_{idx}"
            safe_name = re.sub(r"[^A-Za-z0-9_-]+", "_", inv_num)
            xml_bytes = build_pint_om_xml(row)
            zf.writestr(f"PINT_OM_{safe_name}.xml", xml_bytes)

    if output_zip_path:
        return output_zip_path, exported_count, skipped_count

    buffer.seek(0)
    return buffer.getvalue(), exported_count, skipped_count


if __name__ == "__main__":
    from rules_engine import validate_invoices

    sample_df = pd.read_excel("oman_erp_invoices_sample.xlsx")
    res_df, _ = validate_invoices(sample_df)
    zip_file, ok_cnt, skip_cnt = generate_pint_om_zip(res_df, output_zip_path="Fawtara_PINT_OM_XML_Batch.zip")
    print(f"Done! '{zip_file}' ready hai -> {ok_cnt} valid XMLs exported, {skip_cnt} failed invoices blocked.")