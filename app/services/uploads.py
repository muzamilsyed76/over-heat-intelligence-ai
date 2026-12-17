"""Uploads are parsed in memory and never written to disk by the application."""
import io

import pandas as pd
from flask import request

import config
from .. import ml


def read_frame():
    if request.form.get("demo"):
        return ml.demo()
    f = request.files.get("file")
    if not f or not f.filename:
        raise ValueError("Choose a CSV or XLSX file.")
    ext = f.filename.lower().rsplit(".", 1)[-1]
    if ext not in ("csv", "xlsx"):
        raise ValueError("Only CSV and XLSX files are accepted.")
    data = io.BytesIO(f.read())
    try:
        if ext == "csv":
            df = pd.read_csv(data, nrows=config.MAX_ROWS + 1)
        else:
            df = pd.read_excel(data, nrows=config.MAX_ROWS + 1, engine="openpyxl")
    except Exception:
        raise ValueError("The file could not be read.")
    if df.empty:
        raise ValueError("The file has no data rows.")
    if len(df) > config.MAX_ROWS:
        raise ValueError(f"The limit is {config.MAX_ROWS:,} rows.")
    df.columns = df.columns.astype(str)
    return df


def mapping(df):
    if request.form.get("demo"):
        return ml.suggest(df.columns)
    return {k: request.form.get(k, "") for k in ml.ALIASES}
