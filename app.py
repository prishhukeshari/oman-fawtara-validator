import os
import pandas as pd
import streamlit as st
from rules_engine import validate_invoices
from report_exporter import generate_audit_excel
from generate_dummy_invoices import create_oman_sample_data
from column_mapper import (
    TARGET_SCHEMA,
    auto_map_columns,
    apply_column_mapping,
    create_messy_erp_sample,
)
from xml_generator import generate_pint_om_zip, build_pint_om_xml

st.set_page_config(
    page_title="Oman Fawtara (PINT-OM) Pre-Validator",
    page_icon="🇴🇲",
    layout="wide",
)

NONE_OPTION = "-- Not Mapped (Use Default) --"


def ensure_sample_files():
    clean_path = "oman_erp_invoices_sample.xlsx"
    messy_path = "messy_tally_sap_sample.xlsx"
    if not os.path.exists(clean_path):
        create_oman_sample_data(clean_path)
    if not os.path.exists(messy_path):
        create_messy_erp_sample(messy_path)
    return clean_path, messy_path


def format_status_badge(status):
    if status == "PASS":
        return "🟢 PASS"
    if status == "WARNING":
        return "🟡 WARNING"
    return "🔴 FAIL"


clean_sample_path, messy_sample_path = ensure_sample_files()

# =========================================================
# SIDEBAR
# =========================================================
with st.sidebar:
    st.title("🇴🇲 Fawtara Guard")
    st.caption("Oman PINT-OM E-Invoicing Middleware & Pre-Validator")
    st.divider()

    st.markdown("**Compliance Target:**")
    st.info("Oman Tax Authority (Fawtara) Mandate — Phase 1: 1 April 2027 (OMR 5M+ Turnover)")

    st.markdown("**Built-in Demo Datasets:**")
    demo_choice = st.radio(
        "Select sample when no file is uploaded:",
        options=[
            "Messy SAP/Tally Export (Auto-Map Demo)",
            "Standard Oman ERP Batch (25 Invoices)",
        ],
        index=0,
    )

    st.markdown("**Download Sample Templates:**")
    with open(messy_sample_path, "rb") as f_messy:
        st.download_button(
            label="📥 Messy SAP/Tally Sample (.xlsx)",
            data=f_messy.read(),
            file_name="messy_tally_sap_sample.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

    with open(clean_sample_path, "rb") as f_clean:
        st.download_button(
            label="📥 Standard Schema Sample (.xlsx)",
            data=f_clean.read(),
            file_name="oman_erp_invoices_sample.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

    st.divider()
    st.caption("Auto-maps raw ERP exports, blocks Fawtara rejection errors, and generates PINT-OM UBL 2.1 XML batches.")


# =========================================================
# MAIN HEADER & FILE UPLOAD
# =========================================================
st.title("Oman Fawtara (PINT-OM) Readiness & XML Conversion Engine")
st.markdown(
    "Upload any raw ERP invoice export (`.xlsx` or `.csv`) to **auto-map columns**, "
    "detect **Fawtara rejection risks**, and export **ASP-ready PINT-OM XMLs**."
)

uploaded_file = st.file_uploader(
    "Upload Raw ERP Invoice Export (Tally, SAP, Oracle, Excel or CSV)",
    type=["xlsx", "csv"],
)

raw_df = None
source_label = ""

if uploaded_file is not None:
    try:
        if uploaded_file.name.lower().endswith(".csv"):
            raw_df = pd.read_csv(uploaded_file)
        else:
            raw_df = pd.read_excel(uploaded_file)
        source_label = uploaded_file.name
    except Exception as e:
        st.error(f"File read karne me error aaya: {e}")
        st.stop()
else:
    if demo_choice.startswith("Messy"):
        raw_df = pd.read_excel(messy_sample_path)
        source_label = "Messy SAP/Tally Export Sample (3 Invoices)"
    else:
        raw_df = pd.read_excel(clean_sample_path)
        source_label = "Standard Oman ERP Sample (25 Invoices)"

if raw_df is None or raw_df.empty:
    st.warning("Uploaded file empty hai. Valid rows wali Excel ya CSV file upload karein.")
    st.stop()

# =========================================================
# SMART ERP COLUMN MAPPER
# =========================================================
auto_mapping = auto_map_columns(raw_df.columns)
exact_match_count = sum(1 for t in TARGET_SCHEMA if auto_mapping.get(t) == t)
needs_review = exact_match_count < len(TARGET_SCHEMA)

with st.expander(
    f"🔗 Smart ERP Column Mapping ({sum(v is not None for v in auto_mapping.values())}/{len(TARGET_SCHEMA)} fields matched)",
    expanded=needs_review,
):
    st.caption(
        "Engine ne aapke ERP headers ko automatically PINT-OM fields se match kar diya hai. "
        "Agar koi column galat match hua ho toh dropdown se change kar sakte hain:"
    )
    source_options = [NONE_OPTION] + list(raw_df.columns)
    user_mapping = {}

    cols_grid = st.columns(4)
    for idx, target_field in enumerate(TARGET_SCHEMA):
        detected_col = auto_mapping.get(target_field)
        default_idx = source_options.index(detected_col) if detected_col in source_options else 0

        with cols_grid[idx % 4]:
            chosen = st.selectbox(
                label=target_field,
                options=source_options,
                index=default_idx,
                key=f"map_{source_label}_{target_field}",
            )
            user_mapping[target_field] = None if chosen == NONE_OPTION else chosen

mapped_df = apply_column_mapping(raw_df, user_mapping)

# =========================================================
# RUN VALIDATION & XML GENERATION ENGINE
# =========================================================
validated_df, summary = validate_invoices(mapped_df)
excel_report_bytes = generate_audit_excel(validated_df, summary)
xml_zip_bytes, xml_exported_cnt, xml_blocked_cnt = generate_pint_om_zip(validated_df)

st.success(f"Audit & XML Pre-Check complete for **{source_label}** — {summary['total_invoices']} invoices scanned.")

# =========================================================
# EXECUTIVE KPI CARDS
# =========================================================
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Total Invoices", summary["total_invoices"])
c2.metric("PASS (XML Ready)", summary["passed"])
c3.metric("WARNINGS", summary["warnings"])
c4.metric(
    "FAIL (Blocked)",
    summary["failed"],
    delta=f"{summary['rejection_rate_pct']}% Risk",
    delta_color="inverse",
)
c5.metric("Cashflow at Risk", f"OMR {summary['value_at_risk_omr']:,.3f}")

st.divider()

# =========================================================
# ACTION BAR: CHARTS + DUAL EXPORTS (EXCEL + PINT-OM XML)
# =========================================================
col_left, col_right = st.columns([1.7, 1.3])

with col_left:
    st.subheader("Top Critical Rejection Reasons")
    if summary["error_breakdown"]:
        err_df = pd.DataFrame(
            list(summary["error_breakdown"].items()),
            columns=["Rejection Rule Violated", "Affected Invoices"],
        )
        st.bar_chart(err_df.set_index("Rejection Rule Violated"))
    else:
        st.success("Zero critical errors! Saare invoices Fawtara submission ke liye ready hain.")

with col_right:
    st.subheader("Audit & ASP Submission Exports")
    st.markdown(
        f"**Total Batch Value:** OMR {summary['total_value_omr']:,.3f}  \n"
        f"**Blocked Value (FAIL):** OMR {summary['value_at_risk_omr']:,.3f}  \n"
        f"**ASP-Ready XMLs:** {xml_exported_cnt} valid | {xml_blocked_cnt} blocked"
    )

    st.download_button(
        label="📊 Download 3-Sheet Excel Audit Report",
        data=excel_report_bytes,
        file_name="Fawtara_Readiness_Audit_Report.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        type="primary",
    )

    if xml_exported_cnt > 0:
        st.download_button(
            label=f"📦 Download PINT-OM XML Batch (.ZIP — {xml_exported_cnt} Valid)",
            data=xml_zip_bytes,
            file_name="Fawtara_PINT_OM_XML_Batch.zip",
            mime="application/zip",
        )
    else:
        st.warning("Koi bhi valid invoice nahi bacha—pehle FAIL errors fix karein tab XML export hoga.")

st.divider()

# =========================================================
# INTERACTIVE DATA TABLES & LIVE XML INSPECTOR
# =========================================================
display_df = validated_df.copy()
display_df["Validation_Status"] = display_df["Validation_Status"].apply(format_status_badge)

tab1, tab2, tab3 = st.tabs([
    f"🔴 Failed Invoices Fix List ({summary['failed']})",
    f"📋 Full Audit Log ({summary['total_invoices']})",
    f"🧾 PINT-OM XML Inspector ({xml_exported_cnt})",
])

with tab1:
    failed_view = display_df[validated_df["Validation_Status"] == "FAIL"]
    if len(failed_view) == 0:
        st.success("Koi bhi invoice FAIL nahi hua!")
    else:
        st.dataframe(failed_view, hide_index=True)

with tab2:
    status_filter = st.multiselect(
        "Filter by Status:",
        options=["FAIL", "WARNING", "PASS"],
        default=["FAIL", "WARNING", "PASS"],
    )
    filtered_view = display_df[validated_df["Validation_Status"].isin(status_filter)]
    st.dataframe(filtered_view, hide_index=True)

with tab3:
    valid_rows = validated_df[validated_df["Validation_Status"] != "FAIL"].reset_index(drop=True)
    if len(valid_rows) == 0:
        st.info("XML preview dekhne ke liye kam se kam 1 invoice PASS ya WARNING status me hona chahiye.")
    else:
        inv_options = [
            f"{row['Invoice_Number']} — {row['Buyer_Name_EN']} (OMR {row['Gross_Total_OMR']:.3f})"
            for _, row in valid_rows.iterrows()
        ]
        selected_label = st.selectbox("Select a valid invoice to inspect PINT-OM UBL 2.1 XML:", inv_options)
        selected_idx = inv_options.index(selected_label)
        xml_preview = build_pint_om_xml(valid_rows.iloc[selected_idx]).decode("utf-8")
        st.code(xml_preview, language="xml")