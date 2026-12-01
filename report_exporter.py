import io
import pandas as pd
from rules_engine import validate_invoices


def generate_audit_excel(validated_df: pd.DataFrame, summary: dict, output_path: str = None):
    """
    3-sheet executive Excel Audit Report banata hai:
    1. Executive_Summary (KPIs + Cashflow at Risk + Top Errors)
    2. Failed_Invoices_Fix_List (Sirf FAIL invoices jinhe turant fix karna hai)
    3. Full_Audit_Log (Sabhi invoices color-coded status ke sath)
    """
    buffer = io.BytesIO()
    target = output_path if output_path else buffer

    with pd.ExcelWriter(target, engine="xlsxwriter") as writer:
        workbook = writer.book

        # Styles
        title_fmt = workbook.add_format({
            "bold": True, "font_size": 14, "font_color": "#FFFFFF",
            "bg_color": "#1B365D", "align": "left", "valign": "vcenter"
        })
        header_fmt = workbook.add_format({
            "bold": True, "font_size": 10, "font_color": "#FFFFFF",
            "bg_color": "#2C5282", "border": 1, "align": "center", "valign": "vcenter", "text_wrap": True
        })
        cell_fmt = workbook.add_format({"border": 1, "valign": "vcenter"})
        bold_cell_fmt = workbook.add_format({"bold": True, "border": 1, "valign": "vcenter"})
        omr_fmt = workbook.add_format({"border": 1, "num_format": '"OMR "#,##0.000', "valign": "vcenter"})
        omr_risk_fmt = workbook.add_format({
            "bold": True, "border": 1, "num_format": '"OMR "#,##0.000',
            "font_color": "#9B2C2C", "bg_color": "#FED7D7", "valign": "vcenter"
        })
        pct_fmt = workbook.add_format({"bold": True, "border": 1, "num_format": "0.0%", "valign": "vcenter"})

        pass_fmt = workbook.add_format({"bold": True, "border": 1, "font_color": "#22543D", "bg_color": "#C6F6D5", "align": "center"})
        warn_fmt = workbook.add_format({"bold": True, "border": 1, "font_color": "#744210", "bg_color": "#FEFCBF", "align": "center"})
        fail_fmt = workbook.add_format({"bold": True, "border": 1, "font_color": "#9B2C2C", "bg_color": "#FED7D7", "align": "center"})

        # =========================================================
        # SHEET 1: EXECUTIVE SUMMARY
        # =========================================================
        ws_sum = workbook.add_worksheet("Executive_Summary")
        ws_sum.hide_gridlines(2)
        ws_sum.set_column("A:A", 36)
        ws_sum.set_column("B:B", 24)
        ws_sum.set_row(0, 28)

        ws_sum.merge_range("A1:B1", "  OMAN FAWTARA (PINT-OM) READINESS AUDIT", title_fmt)

        ws_sum.write("A3", "Audit Metric", header_fmt)
        ws_sum.write("B3", "Result", header_fmt)

        metrics = [
            ("Total Invoices Scanned", summary["total_invoices"], cell_fmt),
            ("PASS (ASP Ready)", summary["passed"], pass_fmt),
            ("WARNING (Bilingual / Minor Review)", summary["warnings"], warn_fmt),
            ("FAIL (Will Reject on Fawtara)", summary["failed"], fail_fmt),
            ("Projected Rejection Rate", summary["rejection_rate_pct"] / 100.0, pct_fmt),
            ("Total Batch Value", summary["total_value_omr"], omr_fmt),
            ("Cashflow at Risk (Blocked Invoices)", summary["value_at_risk_omr"], omr_risk_fmt),
        ]

        row_idx = 3
        for label, val, fmt in metrics:
            ws_sum.write(row_idx, 0, label, bold_cell_fmt)
            ws_sum.write(row_idx, 1, val, fmt)
            ws_sum.set_row(row_idx, 20)
            row_idx += 1

        # Top Error Breakdown Table
        row_idx += 2
        ws_sum.write(row_idx, 0, "Top Critical Rejection Reasons", header_fmt)
        ws_sum.write(row_idx, 1, "Affected Invoices", header_fmt)
        row_idx += 1

        if summary["error_breakdown"]:
            for err_name, count in summary["error_breakdown"].items():
                ws_sum.write(row_idx, 0, err_name, cell_fmt)
                ws_sum.write(row_idx, 1, count, cell_fmt)
                row_idx += 1
        else:
            ws_sum.write(row_idx, 0, "No critical errors found!", pass_fmt)
            ws_sum.write(row_idx, 1, 0, pass_fmt)

        # Helper function for writing styled invoice tables
        def write_invoice_sheet(sheet_name, df_sheet):
            df_sheet.to_excel(writer, sheet_name=sheet_name, index=False, startrow=1, header=False)
            ws = writer.sheets[sheet_name]
            ws.freeze_panes(1, 0)
            ws.set_row(0, 26)

            status_col_idx = df_sheet.columns.get_loc("Validation_Status")
            omr_cols = {"Net_Amount_OMR", "VAT_Amount_OMR", "Gross_Total_OMR", "Risk_Exposure_OMR"}

            for col_idx, col_name in enumerate(df_sheet.columns):
                ws.write(0, col_idx, col_name, header_fmt)
                col_lengths = [len(str(v)) for v in df_sheet[col_name].fillna("")]
                max_len = max(max(col_lengths) if col_lengths else 10, len(col_name))
                ws.set_column(col_idx, col_idx, min(max_len + 4, 42))

            for r_idx, (_, row) in enumerate(df_sheet.iterrows(), start=1):
                for c_idx, col_name in enumerate(df_sheet.columns):
                    val = row[col_name]
                    if pd.isna(val):
                        val = ""

                    if c_idx == status_col_idx:
                        if val == "PASS":
                            ws.write(r_idx, c_idx, val, pass_fmt)
                        elif val == "WARNING":
                            ws.write(r_idx, c_idx, val, warn_fmt)
                        else:
                            ws.write(r_idx, c_idx, val, fail_fmt)
                    elif col_name in omr_cols and val != "":
                        try:
                            ws.write(r_idx, c_idx, float(val), omr_fmt)
                        except (ValueError, TypeError):
                            ws.write(r_idx, c_idx, str(val), cell_fmt)
                    else:
                        ws.write(r_idx, c_idx, str(val) if not isinstance(val, (int, float)) else val, cell_fmt)

        # =========================================================
        # SHEET 2: FAILED INVOICES ONLY (ACTION LIST)
        # =========================================================
        failed_df = validated_df[validated_df["Validation_Status"] == "FAIL"].copy()
        write_invoice_sheet("Failed_Invoices_Fix_List", failed_df)

        # =========================================================
        # SHEET 3: FULL AUDIT LOG
        # =========================================================
        write_invoice_sheet("Full_Audit_Log", validated_df)

    if output_path:
        return output_path
    buffer.seek(0)
    return buffer.getvalue()


if __name__ == "__main__":
    raw_df = pd.read_excel("oman_erp_invoices_sample.xlsx")
    result_df, stats = validate_invoices(raw_df)
    out_file = "Fawtara_Readiness_Audit_Report.xlsx"
    generate_audit_excel(result_df, stats, output_path=out_file)
    print(f"Done! '{out_file}' ban kar ready hai. Excel me open karke dekho!")