"""
init_db.py  –  One-time Database Initializer
=============================================
Run once: python init_db.py --excel YourFile.xlsx
Re-run any time the Excel file changes.
"""
import sqlite3, argparse, os
import pandas as pd

DB_PATH = os.path.join(os.path.dirname(__file__), "wc_reports.db")

def init_db(excel_path: str):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.executescript("""
    DROP TABLE IF EXISTS wc_reports;
    DROP TABLE IF EXISTS job_history;

    CREATE TABLE wc_reports (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      entity TEXT NOT NULL,
      fund_family TEXT, gl_bu TEXT, pcbu TEXT, fund TEXT,
      excluded_fund TEXT, project_code TEXT,
      excluded_project_code TEXT, project_status TEXT,
      excluded_project_status TEXT, expense_class TEXT,
      excluded_expense_class TEXT, status TEXT,
      file_name TEXT, unique_id TEXT,
      frequency TEXT, dist_list_ops TEXT, dist_list_fcr TEXT
    );

    CREATE TABLE job_history (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      session_id TEXT, entity TEXT, fund_family TEXT,
      unique_id TEXT, period TEXT, status TEXT,
      triggered_at TEXT, completed_at TEXT,
      file_path TEXT, message TEXT
    );
    """)

    xl = pd.ExcelFile(excel_path)
    total = 0
    for sheet in xl.sheet_names:
        df = pd.read_excel(excel_path, sheet_name=sheet).fillna("")
        seen = set()
        for _, row in df.iterrows():
            uid = str(row["Unique ID"]).strip()
            if not uid or uid == "nan" or uid in seen:
                continue
            seen.add(uid)
            c.execute("""
            INSERT INTO wc_reports
              (entity,fund_family,gl_bu,pcbu,fund,excluded_fund,project_code,
               excluded_project_code,project_status,excluded_project_status,
               expense_class,excluded_expense_class,status,file_name,unique_id,
               frequency,dist_list_ops,dist_list_fcr)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """, (
                sheet,
                str(row["Fund Family"]).strip(),
                str(row["GL BU"]).strip(),
                str(row["PCBU"]).strip(),
                str(row["Fund"]).strip(),
                str(row["Excluded Fund"]).strip(),
                str(row["Project Code"]).strip(),
                str(row["Excluded Project Code"]).strip(),
                str(row["Project Status"]).strip(),
                str(row["Excluded Project Status"]).strip(),
                str(row["Expense Class"]).strip(),
                str(row["Excluded Expense Class"]).strip(),
                str(row["Status"]).strip(),
                str(row["File Name"]).strip(),
                uid,
                str(row["Frequency"]).strip(),
                str(row["Distribution List - Fund Ops"]).strip(),
                str(row["Distribution List - FCR (if different from Ops)"]).strip(),
            ))
            total += 1

    conn.commit()
    conn.close()
    print(f"✅ Database ready: {total} unique report configs imported from {len(xl.sheet_names)} sheets.")
    print(f"   Path: {DB_PATH}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--excel", required=True)
    args = parser.parse_args()
    init_db(args.excel)
