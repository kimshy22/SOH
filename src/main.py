# src/main.py

import os
import json

from config import DATASET_CONFIGS
from loaders import load_and_standardize_file
from preprocess import preprocess_dataframe
from capacity import compute_capacity_profile
from validators import classify_event
from soh import compute_event_soh


def ensure_directories():
    os.makedirs("../data/processed", exist_ok=True)
    os.makedirs("../results/summaries", exist_ok=True)


def summarize_discharge_capacity_for_event(event_df):
    return float(event_df["incremental_discharge_capacity_ah"].sum())


def run_pipeline(file_path, config):
    ensure_directories()

    print(f"\nLoading file: {file_path}")
    df, original_mapping = load_and_standardize_file(file_path)

    print("Detected column mapping:")
    for standard_name, original_name in original_mapping.items():
        print(f"  {original_name} -> {standard_name}")

    df, inferred_sign = preprocess_dataframe(df, config)
    print(f"Inferred discharge sign convention: {inferred_sign}")

    df = compute_capacity_profile(df)

    print("\nFirst 20 rows of event grouping:")
    print(df[["time_s", "current_a", "row_mode", "event_id"]].head(20))

    print("\nEvent sizes (first 20 raw event IDs):")
    print(df.groupby("event_id").size().head(20))

    event_results = []

    for event_id, event_df in df.groupby("event_id"):
        # Skip tiny noisy fragments
        if len(event_df) < 100:
            continue

        event_validation = classify_event(event_df, config)

        event_capacity_ah = 0.0
        if event_validation["row_mode"] == "discharge":
            event_capacity_ah = summarize_discharge_capacity_for_event(
                event_df)

        soh_result = compute_event_soh(
            event_capacity_ah, event_validation, config)

        event_results.append({
            "event_validation": event_validation,
            "soh_result": soh_result
        })

    # Keep only meaningful discharge events
    discharge_results = [
        item for item in event_results
        if item["event_validation"]["row_mode"] == "discharge"
    ]

    # Sort by start time, not by raw event ID
    discharge_results = sorted(
        discharge_results,
        key=lambda x: x["event_validation"]["start_time_s"]
    )

    # Assign clean cycle numbering
    for i, item in enumerate(discharge_results, start=1):
        item["cycle_id"] = i

    base_name = os.path.splitext(os.path.basename(file_path))[0]

    processed_csv_path = f"../data/processed/{base_name}_processed.csv"
    summary_json_path = f"../results/summaries/{base_name}_summary.json"

    df.to_csv(processed_csv_path, index=False)

    summary = {
        "file_name": file_path,
        "column_mapping": original_mapping,
        "inferred_discharge_sign": inferred_sign,
        "event_results": event_results,
        "discharge_cycle_results": discharge_results
    }

    with open(summary_json_path, "w") as f:
        json.dump(summary, f, indent=4)

    print("\n=== MEANINGFUL DISCHARGE CYCLES ===")
    if not discharge_results:
        print("No meaningful discharge cycles found.")
    else:
        for item in discharge_results:
            ev = item["event_validation"]
            soh = item["soh_result"]
            cycle_id = item["cycle_id"]

            print(f"\nCycle {cycle_id}  (raw event_id: {ev['event_id']})")
            print(f"  event_type: {ev['event_type']}")
            print(f"  rows: {ev['num_rows']}")
            print(f"  duration_s: {ev['duration_s']:.2f}")
            print(f"  start_voltage_v: {ev['start_voltage_v']:.4f}")
            print(f"  end_voltage_v: {ev['end_voltage_v']:.4f}")
            print(f"  min_voltage_v: {ev['min_voltage_v']:.4f}")
            print(f"  max_voltage_v: {ev['max_voltage_v']:.4f}")
            print(f"  valid_for_direct_soh: {ev['valid_for_direct_soh']}")
            print(f"  event_capacity_ah: {soh['event_capacity_ah']:.6f}")
            print(f"  soh_percent: {soh['soh_percent']}")

            print(f"  soh_status: {soh['soh_status']}")
            print(
                f"  needs_soc_window_correction: {soh['needs_soc_window_correction']}")
            print(f"  notes: {soh['notes']}")

    print("\nSaved:")
    print(f"  Processed CSV: {processed_csv_path}")
    print(f"  Summary JSON:  {summary_json_path}")


if __name__ == "__main__":
    input_file = "../data/raw/LFP_k1_1C_25degC_all_discharge_rows.csv"
    selected_config = DATASET_CONFIGS["mit_lfp"]
    run_pipeline(input_file, selected_config)
