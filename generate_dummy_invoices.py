import pandas as pd
import random
from datetime import datetime, timedelta

def create_oman_sample_data(filename="oman_erp_invoices_sample.xlsx"):
    suppliers = [
        ("Al-Maha Oilfield Services LLC", "شركة المها لخدمات حقول النفط", "OM1100012345"),
        ("Sohar Industrial Trading LLC", "صحار للتجارة الصناعية", "OM1100054321"),
        ("Duqm Heavy Equipment Co.", "شركة الدقم للمعدات الثقيلة", "OM1100098765"),
    ]

    buyers = [
        ("Muscat EPC Contracting LLC", "مسقط للمقاولات الهندسية", "OM1100077889"),
        ("Salalah Port Logistics SPC", "صلالة لوجستيك الميناء", "OM1100066554"),
        ("Nizwa Infrastructure Group", "مجموعة نزوى للبنية التحتية", "OM1100033221"),
        ("Barka Steel Fabrication LLC", "", "1100044556"),  # Missing Arabic + Missing 'OM' prefix
        ("Ibri Energy Subcontractors", "عبري لمقاولات الطاقة", ""),  # Missing VATIN
    ]

    rows = []
    base_date = datetime(2027, 4, 1)

    for i in range(1, 26):
        inv_num = f"INV-2027-{1000 + i}"
        inv_date = (base_date + timedelta(days=random.randint(0, 28))).strftime("%Y-%m-%d")
        supplier = random.choice(suppliers)
        buyer = random.choice(buyers)

        inv_type = "Tax Invoice"
        orig_ref = ""
        currency = "OMR"
        tax_cat = "Standard"
        vat_rate = 5.0
        net_amount = round(random.uniform(450.0, 18500.0), 3)
        vat_amount = round(net_amount * (vat_rate / 100), 3)
        gross_total = round(net_amount + vat_amount, 3)

        # Real-world ERP errors inject kar rahe hain
        if i == 3:
            currency = "RO"  # Wrong ISO currency code
        elif i == 6:
            vat_amount = round(net_amount * 0.05, 2)  # 2-decimal rounding bug
            gross_total = round(net_amount + vat_amount + 0.040, 3)  # Total mismatch
        elif i == 9:
            inv_type = "Credit Note"
            orig_ref = ""  # Missing original invoice ref
            net_amount = -abs(net_amount)
            vat_amount = round(net_amount * 0.05, 3)
            gross_total = round(net_amount + vat_amount, 3)
        elif i == 12:
            inv_num = "INV-2027-1005"  # Duplicate invoice number
        elif i == 15:
            tax_cat = "Standard"
            vat_rate = 0.0  # Standard rated par 0% VAT galti se laga diya
            vat_amount = 0.0
            gross_total = net_amount
        elif i == 18:
            inv_date = "15/04/2027"  # Non-ISO date format
        elif i == 21:
            inv_type = "Credit Note"
            orig_ref = "INV-2027-1002"  # Valid credit note
            net_amount = -1250.500
            vat_amount = -62.525
            gross_total = -1313.025
        elif i == 24:
            tax_cat = "Zero-Rated"
            vat_rate = 0.0
            vat_amount = 0.0
            gross_total = net_amount

        rows.append({
            "Invoice_Number": inv_num,
            "Invoice_Date": inv_date,
            "Invoice_Type": inv_type,
            "Original_Invoice_Ref": orig_ref,
            "Seller_Name_EN": supplier[0],
            "Seller_Name_AR": supplier[1],
            "Seller_VATIN": supplier[2],
            "Buyer_Name_EN": buyer[0],
            "Buyer_Name_AR": buyer[1],
            "Buyer_VATIN": buyer[2],
            "Currency": currency,
            "Tax_Category": tax_cat,
            "VAT_Rate_Pct": vat_rate,
            "Net_Amount_OMR": net_amount,
            "VAT_Amount_OMR": vat_amount,
            "Gross_Total_OMR": gross_total,
        })

    df = pd.DataFrame(rows)
    df.to_excel(filename, index=False)
    print(f"Done! '{filename}' generate ho gayi hai ({len(df)} invoices ke sath).")

if __name__ == "__main__":
    create_oman_sample_data()