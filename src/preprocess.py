# src/preprocess.py

import numpy as np
import pandas as pd

REQUIRED_COLUMNS = ["time_s", "voltage_v", "current_a"]


def check_required_columns(df):
    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")


def drop_missing_required_rows(df):
    return df.dropna(subset=REQUIRED_COLUMNS).copy()


def sort_by_time(df):
    return df.sort_values("time_s").reset_index(drop=True)


def remove_duplicate_timestamps(df):
    return df.drop_duplicates(subset=["time_s"]).reset_index(drop=True)


def compute_dt(df):
    df = df.copy()
    df["dt_s"] = df["time_s"].diff().fillna(0)
    df.loc[df["dt_s"] < 0, "dt_s"] = np.nan
    return df


def infer_discharge_sign(df):
    current = df["current_a"].dropna()
    negative_fraction = (current < 0).mean()
    positive_fraction = (current > 0).mean()

    if negative_fraction >= positive_fraction:
        return "negative"
    return "positive"


def add_current_magnitude_columns(df, discharge_sign="negative"):
    df = df.copy()

    if discharge_sign == "negative":
        df["discharge_current_a"] = (-df["current_a"]).clip(lower=0)
        df["charge_current_a"] = df["current_a"].clip(lower=0)
    elif discharge_sign == "positive":
        df["discharge_current_a"] = df["current_a"].clip(lower=0)
        df["charge_current_a"] = (-df["current_a"]).clip(lower=0)
    else:
        raise ValueError("discharge_sign must be 'negative' or 'positive'.")

    return df


def classify_row_mode(df, rest_current_threshold_a=0.02):
    """
    Initial row-by-row classification.
    """
    df = df.copy()

    discharge_mask = df["discharge_current_a"] > rest_current_threshold_a
    charge_mask = df["charge_current_a"] > rest_current_threshold_a

    df["row_mode"] = np.where(
        discharge_mask,
        "discharge",
        np.where(charge_mask, "charge", "rest")
    )

    return df


def _build_mode_segments(df):
    """
    Build consecutive same-mode segments from row_mode.
    Returns a DataFrame describing each segment.
    """
    temp = df.copy()
    temp["segment_change"] = temp["row_mode"] != temp["row_mode"].shift(1)
    temp["segment_id"] = temp["segment_change"].cumsum()

    segments = (
        temp.groupby("segment_id")
        .agg(
            row_mode=("row_mode", "first"),
            start_index=("row_mode", lambda x: x.index[0]),
            end_index=("row_mode", lambda x: x.index[-1]),
            n_rows=("row_mode", "size"),
            start_time_s=("time_s", "first"),
            end_time_s=("time_s", "last"),
        )
        .reset_index()
    )

    segments["duration_s"] = segments["end_time_s"] - segments["start_time_s"]
    return temp, segments


def merge_short_mode_segments(df, min_event_rows=5, min_event_duration_s=5.0):
    """
    Merge very short segments into neighboring segments to prevent one-row
    noise from splitting a real discharge or charge event.
    """
    df = df.copy()

    changed = True
    while changed:
        changed = False
        temp, segments = _build_mode_segments(df)

        for i in range(len(segments)):
            seg = segments.iloc[i]

            too_short = (
                seg["n_rows"] < min_event_rows or
                seg["duration_s"] < min_event_duration_s
            )

            if not too_short:
                continue

            # Need both left and right neighbors to intelligently merge
            if i == 0 or i == len(segments) - 1:
                continue

            left_seg = segments.iloc[i - 1]
            right_seg = segments.iloc[i + 1]

            # If neighbors have same mode, merge current tiny segment into them
            if left_seg["row_mode"] == right_seg["row_mode"]:
                df.loc[seg["start_index"]:seg["end_index"],
                       "row_mode"] = left_seg["row_mode"]
                changed = True
                break

        # loop again until stable

    return df


def assign_event_ids(df):
    """
    Assign final event IDs after row_mode has been cleaned.
    """
    df = df.copy()
    mode_change = df["row_mode"] != df["row_mode"].shift(1)
    df["event_id"] = mode_change.cumsum()
    return df


def preprocess_dataframe(df, config):
    check_required_columns(df)
    df = drop_missing_required_rows(df)
    df = sort_by_time(df)
    df = remove_duplicate_timestamps(df)
    df = compute_dt(df)

    inferred_sign = infer_discharge_sign(df)

    if config.get("default_discharge_sign") is not None:
        discharge_sign = config["default_discharge_sign"]
    else:
        discharge_sign = inferred_sign

    df = add_current_magnitude_columns(df, discharge_sign=discharge_sign)

    df = classify_row_mode(
        df,
        rest_current_threshold_a=config["rest_current_threshold_a"]
    )

    # df = merge_short_mode_segments(
    #    df,
    #    min_event_rows=config["min_event_rows"],
    #    min_event_duration_s=config["min_event_duration_s"]
    # )

    df = assign_event_ids(df)

    return df, inferred_sign
