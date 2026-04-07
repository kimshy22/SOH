DATASET_CONFIGS = {
    "mit_lfp": {
        "reference_capacity_ah": 2.5,
        "nominal_voltage_v": 3.2,
        "expected_full_charge_v": 3.6,
        "expected_cutoff_v": 2.0,
        "full_start_voltage_threshold_v": 3.38,
        "partial_or_full_cutoff_threshold_v": 2.05,
        "min_discharge_duration_s": 300,
        "min_voltage_drop_v": 0.20,
        "max_time_gap_s": 60,
        "default_discharge_sign": "negative",
        "rest_current_threshold_a": 0.02,
        "min_event_rows": 5,
        "min_event_duration_s": 5.0,
    }
}
