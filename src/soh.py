# src/soh.py

def compute_soh_from_full_discharge(event_capacity_ah, reference_capacity_ah):
    """
    Compute direct SOH from a full-discharge capacity measurement.
    """
    if reference_capacity_ah is None or reference_capacity_ah <= 0:
        raise ValueError("Reference capacity must be positive.")

    return (event_capacity_ah / reference_capacity_ah) * 100.0


def build_full_discharge_soh_result(event_capacity_ah, event_validation, config):
    """
    Build SOH result for a full discharge event.
    """
    soh_percent = compute_soh_from_full_discharge(
        event_capacity_ah,
        config["reference_capacity_ah"]
    )

    return {
        "event_id": event_validation["event_id"],
        "event_type": event_validation["event_type"],
        "valid_for_direct_soh": True,
        "event_capacity_ah": event_capacity_ah,
        "reference_capacity_ah": config["reference_capacity_ah"],
        "soh_percent": soh_percent,
        "soh_status": "direct_full_discharge",
        "needs_soc_window_correction": False,
        "estimated_full_capacity_ah": event_capacity_ah,
        "notes": list(event_validation["reasons"])
    }


def build_partial_discharge_result(event_capacity_ah, event_validation, config):
    """
    Build result for a partial discharge event.
    No final SOH is computed yet.
    """
    return {
        "event_id": event_validation["event_id"],
        "event_type": event_validation["event_type"],
        "valid_for_direct_soh": False,
        "event_capacity_ah": event_capacity_ah,
        "reference_capacity_ah": config["reference_capacity_ah"],
        "soh_percent": None,
        "soh_status": "needs_soc_window_correction",
        "needs_soc_window_correction": True,
        "estimated_full_capacity_ah": None,
        "notes": list(event_validation["reasons"])
    }


def build_non_discharge_result(event_capacity_ah, event_validation, config):
    """
    Build result for charge/rest/unknown events.
    """
    return {
        "event_id": event_validation["event_id"],
        "event_type": event_validation["event_type"],
        "valid_for_direct_soh": False,
        "event_capacity_ah": event_capacity_ah,
        "reference_capacity_ah": config["reference_capacity_ah"],
        "soh_percent": None,
        "soh_status": "not_applicable",
        "needs_soc_window_correction": False,
        "estimated_full_capacity_ah": None,
        "notes": list(event_validation["reasons"])
    }


def compute_event_soh(event_capacity_ah, event_validation, config):
    """
    Main SOH decision function.

    Rules:
    - full_discharge -> compute direct SOH
    - partial_discharge -> store capacity only, wait for SOC-window correction
    - charge/rest/other -> no SOH
    """
    row_mode = event_validation["row_mode"]
    event_type = event_validation["event_type"]

    if row_mode != "discharge":
        return build_non_discharge_result(event_capacity_ah, event_validation, config)

    if event_type == "full_discharge":
        return build_full_discharge_soh_result(event_capacity_ah, event_validation, config)

    if event_type == "partial_discharge":
        return build_partial_discharge_result(event_capacity_ah, event_validation, config)

    return build_non_discharge_result(event_capacity_ah, event_validation, config)
