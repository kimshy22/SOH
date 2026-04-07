# src/extract_discharge_rows.py

import os
import pandas as pd
from preprocess import infer_discharge_sign
from loaders import COLUMN_CANDIDATES, find_matching_column


def ensure_directories():
    os.makedirs("../data/processed", exist_ok=True)


def load_excel_with_sheet(file_path, sheet_name):
    df = pd.read_excel(file_path, sheet_name=sheet_name)
    df.columns = [str(col).strip() for col in df.columns]
    return df


def standardize_columns(df):
    rename_map = {}
    reverse_mapping = {}

    for standard_name, candidates in COLUMN_CANDIDATES.items():
        match = find_matching_column(df.columns, candidates)
        if match is not None:
            rename_map[match] = standard_name
            reverse_mapping[standard_name] = match

    df = df.rename(columns=rename_map)
    return df, reverse_mapping


def inspect_excel_file(file_path):
    print("\nInspecting Excel file structure...")
    xls = pd.ExcelFile(file_path)

    print("\nSheet names found:")
    for i, sheet in enumerate(xls.sheet_names, start=1):
        print(f"  {i}. {sheet}")


def extract_discharge_rows(file_path, output_file_path=None, discharge_sign=None, sheet_name=None):
    ensure_directories()

    print(f"\nLoading file: {file_path}")

    ext = os.path.splitext(file_path)[1].lower()

    if ext not in [".xlsx", ".xls", ".csv"]:
        raise ValueError(f"Unsupported file type: {ext}")

    if ext in [".xlsx", ".xls"]:
        inspect_excel_file(file_path)

        if sheet_name is None:
            raise ValueError(
                "This workbook has multiple sheets. Please set sheet_name to the sheet containing the actual data."
            )

        print(f"\nUsing sheet: {sheet_name}")
        df = load_excel_with_sheet(file_path, sheet_name=sheet_name)
    else:
        df = pd.read_csv(file_path)
        df.columns = [str(col).strip() for col in df.columns]

    print("\nRaw columns loaded:")
    for col in df.columns:
        print(f"  '{col}'")

    df, original_mapping = standardize_columns(df)

    print("\nDetected column mapping:")
    if original_mapping:
        for standard_name, original_name in original_mapping.items():
            print(f"  {original_name} -> {standard_name}")
    else:
        print("  No known columns were mapped.")

    required_cols = ["time_s", "current_a", "voltage_v"]
    missing = [col for col in required_cols if col not in df.columns]
    if missing:
        print("\nActual loaded columns after standardization:")
        for col in df.columns:
            print(f"  '{col}'")
        raise ValueError(f"Missing required columns: {missing}")

    df = df.dropna(subset=required_cols).copy()
    df = df.sort_values("time_s").reset_index(drop=True)

    inferred_sign = infer_discharge_sign(df)
    used_sign = discharge_sign if discharge_sign is not None else inferred_sign

    print(f"\nInferred discharge sign: {inferred_sign}")
    print(f"Using discharge sign: {used_sign}")

    if used_sign == "negative":
        discharge_df = df[df["current_a"] < 0].copy()
    elif used_sign == "positive":
        discharge_df = df[df["current_a"] > 0].copy()
    else:
        raise ValueError(
            "discharge_sign must be None, 'negative', or 'positive'.")

    discharge_df = discharge_df.reset_index(drop=True)

    print(f"\nOriginal rows: {len(df)}")
    print(f"Discharge rows kept: {len(discharge_df)}")
    print(f"Rows removed: {len(df) - len(discharge_df)}")

    if discharge_df.empty:
        print("\nNo discharge rows found.")
        return

    if output_file_path is None:
        base_name = os.path.splitext(os.path.basename(file_path))[0]
        output_file_path = f"../data/processed/{base_name}_discharge_only.csv"

    discharge_df.to_csv(output_file_path, index=False)

    print(f"\nSaved discharge-only file to:\n  {output_file_path}")

    print("\nFirst 10 discharge rows:")
    preview_cols = [col for col in ["time_s", "step_id", "voltage_v",
                                    "current_a", "temperature_c"] if col in discharge_df.columns]
    print(discharge_df[preview_cols].head(10))


if __name__ == "__main__":
    input_file = "../data/raw/A1-007-DST-US06-FUDS-25-20120827.xlsx"
    discharge_sign = None

    # Try Sheet1 first. If it does not match your screenshot, change to "Channel_1-006"
    selected_sheet = "Sheet1"

    extract_discharge_rows(
        file_path=input_file,
        output_file_path=None,
        discharge_sign=discharge_sign,
        sheet_name=selected_sheet
    )
