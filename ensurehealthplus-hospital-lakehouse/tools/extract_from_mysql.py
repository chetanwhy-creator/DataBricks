"""Loads the MySQL scripts step by step and exports what changed, like a nightly extract job.

  2025-06-01  full extract
  2025-06-02  only rows with updated_at newer than the previous extract
  2025-06-03  the same again

Needs a MySQL 8 or MariaDB server and:  pip install pymysql
Example:  docker run -d --name ehp-mysql -e MYSQL_ROOT_PASSWORD=root -p 3306:3306 mysql:8
          MYSQL_PWD=root python tools/extract_from_mysql.py
"""
import csv
import os
import shutil

import pymysql

ROOT = os.path.join(os.path.dirname(__file__), "..")
OUT = f"{ROOT}/data/raw/extracts"
STEPS = [("2025-06-01", ["01_schema.sql", "02_seed.sql"]), ("2025-06-02", ["03_changes_day2.sql"]), ("2025-06-03", ["04_changes_day3.sql"])]
TABLES = ["departments", "doctors", "patients", "appointments", "lab_orders", "prescriptions", "invoices", "payments"]

options = dict(user=os.environ.get("MYSQL_USER", "root"), password=os.environ.get("MYSQL_PWD", ""), autocommit=True)
if os.environ.get("MYSQL_SOCKET"):
    options["unix_socket"] = os.environ["MYSQL_SOCKET"]
else:
    options.update(host=os.environ.get("MYSQL_HOST", "127.0.0.1"), port=int(os.environ.get("MYSQL_PORT", "3306")))

shutil.rmtree(OUT, ignore_errors=True)
last_extract = "1900-01-01"
with pymysql.connect(**options) as connection, connection.cursor() as cursor:
    for day, scripts in STEPS:
        for script in scripts:
            text = "\n".join(l for l in open(f"{ROOT}/db/mysql/{script}", encoding="utf-8").read().splitlines() if not l.startswith("--"))
            for statement in text.split(";\n"):
                if statement.strip():
                    cursor.execute(statement.strip().rstrip(";"))
        os.makedirs(f"{OUT}/{day}")
        for table in TABLES:
            cursor.execute(f"SELECT * FROM ensurehealthplus.{table} WHERE updated_at > %s ORDER BY 1", (last_extract,))
            rows = cursor.fetchall()
            if rows:
                with open(f"{OUT}/{day}/{table}.csv", "w", newline="", encoding="utf-8") as f:
                    writer = csv.writer(f, lineterminator="\n")
                    writer.writerow([c[0] for c in cursor.description])
                    writer.writerows(rows)
            print(f"{day} {table:14}{len(rows):>6} rows")
        cursor.execute("SELECT MAX(updated_at) FROM ensurehealthplus.appointments")
        last_extract = cursor.fetchone()[0]
