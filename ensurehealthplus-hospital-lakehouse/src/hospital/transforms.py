"""Generic Silver logic, driven by the metadata in tables.py."""
from pyspark.sql import Window
from pyspark.sql import functions as F


def cast_columns(bronze, table):
    """Text -> types. A value that cannot be converted becomes NULL and is reported by the 'type' rule."""
    out = bronze
    for name, dtype in table.columns.items():
        text = F.when(F.trim(name) == "", None).otherwise(F.trim(name))
        out = out.withColumn(name, text)
        if dtype != "string":
            out = out.withColumn(f"_raw_{name}", F.col(name)).withColumn(name, F.expr(f"try_cast({name} AS {dtype})"))
    return out


def latest_version(rows, key):
    """The extract can deliver a row several times. The newest updated_at is the truth."""
    newest = Window.partitionBy(key).orderBy(F.col("updated_at").desc_nulls_last(), F.col("_ingested_at").desc(), "_row_id")
    return rows.withColumn("_rn", F.row_number().over(newest)).where("_rn = 1").drop("_rn")


def check_rows(typed, table, parents):
    """parents: {column: DataFrame of the parent keys}. Adds failure_reasons."""
    df = typed
    reasons = [F.when(F.col(table.key).isNull(), F.lit("key_missing"))]
    for name, dtype in table.columns.items():
        if dtype != "string":
            reasons.append(F.when(F.col(f"_raw_{name}").isNotNull() & F.col(name).isNull(), F.lit(f"type:{name}")))
    for rule, condition in table.rules.items():
        reasons.append(F.when(~F.coalesce(F.expr(condition), F.lit(False)), F.lit(rule)))
    for column, keys in parents.items():
        flag = f"_found_{column}"
        lookup = keys.toDF(column).distinct().withColumn(flag, F.lit(True))
        df = df.join(lookup, column, "left")
        reasons.append(F.when(F.col(flag).isNull(), F.lit(f"orphan:{column}")))
    df = df.withColumn("failure_reasons", F.array_compact(F.array(*reasons)))
    return df.drop(*[c for c in df.columns if c.startswith("_raw_") or c.startswith("_found_")])


def deidentify_patients(patients, as_of):
    """Gold patients without names, phone, email or exact birth date. The key is a one-way hash.

    This reduces exposure of personal data in reports. It is an example, not a certified
    HIPAA de-identification.
    """
    age = F.floor(F.months_between(F.lit(as_of).cast("date"), "birth_date") / 12)
    band = F.when(age < 18, "0-17").when(age < 40, "18-39").when(age < 65, "40-64").otherwise("65+")
    return patients.select(patient_hash("patient_id").alias("patient_key"), "gender", "city", band.alias("age_band"))


def patient_hash(column):
    return F.sha2(F.concat(F.lit("ehp-demo-salt|"), F.col(column)), 256)
