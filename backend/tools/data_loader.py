from typing import Any
import pandas as pd


def safe_float(value: Any, default: float = 0.0, minimum: float | None = None) -> float:
    """Safely convert any value to float with optional lower bound."""
    try:
        if value is None or value == "":
            num = float(default)
        else:
            num = float(value)
        if pd.isna(num):
            num = float(default)
    except (TypeError, ValueError):
        num = float(default)
    if minimum is not None:
        num = max(minimum, num)
    return num


def safe_int(value: Any, default: int = 0, minimum: int | None = None, maximum: int | None = None) -> int:
    """Safely convert any value to int with optional bounds."""
    try:
        if value is None or value == "":
            num = int(default)
        else:
            num = int(float(value))
    except (TypeError, ValueError):
        num = int(default)
    if minimum is not None:
        num = max(minimum, num)
    if maximum is not None:
        num = min(maximum, num)
    return num


def normalize_inputs(raw: dict[str, Any] | None) -> dict[str, Any]:
    """Normalize raw UI/API payload with safe defaults for missing or incomplete values."""
    src = raw or {}
    project_name = str(src.get("project_name") or "Untitled Decision Proposal").strip()
    location = str(src.get("location") or "Unspecified Region").strip()
    if location.lower().startswith("enter a "):
        location = "Unspecified Region"
    domain = str(src.get("domain") or "Water / dam / river").strip()
    # Normalize case-variant from CSV presets (e.g. "Deforestation / forestry")
    if domain.lower() == "deforestation / forestry":
        domain = "Deforestation / Forestry"
    plan = str(src.get("plan") or "No project description provided.").strip()

    # Support either percentage (e.g. 1.5) or fraction (e.g. 0.015 from CSV preset)
    raw_rate_pct = src.get("annual_deforestation_rate_pct")
    if raw_rate_pct is None and src.get("annual_loss_rate") is not None:
        raw_rate_pct = safe_float(src.get("annual_loss_rate"), default=0.015, minimum=0.0) * 100.0

    return {
        "project_name": project_name,
        "location": location,
        "domain": domain,
        "plan": plan,
        "horizon_years": safe_int(src.get("horizon_years"), default=30, minimum=1, maximum=100),
        # Water / dam parameters
        "annual_inflow_mcm": safe_float(src.get("annual_inflow_mcm"), default=1000.0, minimum=0.0),
        "proposed_storage_mcm": safe_float(src.get("proposed_storage_mcm"), default=300.0, minimum=0.0),
        "baseline_downstream_mcm": safe_float(src.get("baseline_downstream_mcm"), default=800.0, minimum=0.0),
        "environmental_release_pct": safe_int(src.get("environmental_release_pct"), default=30, minimum=0, maximum=100),
        # Transport parameters
        "annual_vehicle_km": safe_float(src.get("annual_vehicle_km"), default=100000.0, minimum=0.0),
        "emission_factor_kg_per_vehicle_km": safe_float(
            src.get("emission_factor_kg_per_vehicle_km"), default=0.2, minimum=0.0
        ),
        # Forestry / Deforestation parameters
        "historical_forest_area_ha": safe_float(src.get("historical_forest_area_ha"), default=100000.0, minimum=0.0),
        "current_forest_area_ha": safe_float(
            src.get("current_forest_area_ha", src.get("starting_forest_area_ha")), default=76000.0, minimum=0.0
        ),
        "annual_forest_loss_ha": safe_float(src.get("annual_forest_loss_ha"), default=920.0, minimum=0.0),
        "annual_deforestation_rate_pct": safe_float(raw_rate_pct, default=1.5, minimum=0.0),
        "annual_restoration_ha": safe_float(
            src.get("annual_restoration_ha", src.get("restoration_ha_per_year")), default=300.0, minimum=0.0
        ),
        "forest_base_year": safe_int(src.get("forest_base_year"), default=2025, minimum=1900, maximum=2100),
        # General spatial / socio-environmental parameters
        "land_area_ha": safe_float(src.get("land_area_ha"), default=450.0, minimum=0.0),
        "affected_population": safe_int(src.get("affected_population"), default=1200, minimum=0),
        "rainfall_change_pct": safe_float(src.get("rainfall_change_pct"), default=0.0),
        "latitude": safe_float(src.get("latitude"), default=30.3753),
        "longitude": safe_float(src.get("longitude"), default=78.4804),
        # User-defined scenario levers
        "custom_storage_scale_pct": safe_int(src.get("custom_storage_scale_pct"), default=75, minimum=0, maximum=150),
        "custom_release_pct": safe_int(src.get("custom_release_pct"), default=40, minimum=0, maximum=100),
        "custom_demand_reduction_pct": safe_int(src.get("custom_demand_reduction_pct"), default=15, minimum=0, maximum=80),
        "custom_mitigation_investment": str(src.get("custom_mitigation_investment") or "Moderate"),
        # Feature toggles
        "use_web": bool(src.get("use_web", False)),
        "use_llm": bool(src.get("use_llm", True)),
        "climate_scenario": str(src.get("climate_scenario") or "Moderate Stress (SSP2-4.5 illustrative)"),
        # Uploaded data
        "uploaded_data": src.get("uploaded_data") if isinstance(src.get("uploaded_data"), list) else [],
        "uploaded_columns": src.get("uploaded_columns") if isinstance(src.get("uploaded_columns"), list) else [],
        "forest_historical_data": src.get("forest_historical_data")
        if isinstance(src.get("forest_historical_data"), list)
        else [],
        "forest_evidence_data": src.get("forest_evidence_data")
        if isinstance(src.get("forest_evidence_data"), list)
        else [],
        "forest_scenario_assumptions": src.get("forest_scenario_assumptions")
        if isinstance(src.get("forest_scenario_assumptions"), list)
        else [],
    }


def validate_forest_historical_csv(records: list[dict[str, Any]]) -> dict[str, Any]:
    """
    Validate historical forest CSV rows for years, missing values, units, and negative values.
    Expected columns: year, forest_area_ha, optional annual_tree_cover_loss_ha, data_status.
    """
    if not records:
        return {"valid": False, "errors": ["Historical forest dataset is empty."], "warnings": [], "clean_records": []}

    df = pd.DataFrame(records)
    errors: list[str] = []
    warnings: list[str] = []

    if "year" not in df.columns or "forest_area_ha" not in df.columns:
        errors.append("Missing required columns: 'year' and 'forest_area_ha' (in hectares).")
        return {"valid": False, "errors": errors, "warnings": warnings, "clean_records": []}

    clean_records: list[dict[str, Any]] = []
    seen_years: set[int] = set()

    for idx, row in df.iterrows():
        row_num = idx + 1
        raw_year = row.get("year")
        raw_area = row.get("forest_area_ha")
        raw_loss = row.get("annual_tree_cover_loss_ha", 0.0)
        status = str(row.get("data_status") or "unspecified").strip()

        if pd.isna(raw_year) or pd.isna(raw_area):
            warnings.append(f"Row {row_num}: missing year or forest_area_ha; skipped.")
            continue
        try:
            year = int(float(raw_year))
        except (TypeError, ValueError):
            errors.append(f"Row {row_num}: invalid year '{raw_year}'.")
            continue
        if year < 1900 or year > 2100:
            errors.append(f"Row {row_num}: year {year} out of valid range (1900–2100).")
            continue
        if year in seen_years:
            warnings.append(f"Row {row_num}: duplicate year {year} detected.")
        seen_years.add(year)

        try:
            area = float(raw_area)
        except (TypeError, ValueError):
            errors.append(f"Row {row_num}: non-numeric forest_area_ha '{raw_area}'.")
            continue
        if area < 0:
            errors.append(f"Row {row_num}: negative forest_area_ha ({area}) is invalid.")
            continue

        loss = 0.0
        if not pd.isna(raw_loss) and raw_loss != "":
            try:
                loss = float(raw_loss)
                if loss < 0:
                    errors.append(f"Row {row_num}: negative annual_tree_cover_loss_ha ({loss}) is invalid.")
                    continue
            except (TypeError, ValueError):
                warnings.append(f"Row {row_num}: invalid annual_tree_cover_loss_ha '{raw_loss}'; defaulted to 0.")

        clean_records.append(
            {
                "year": year,
                "forest_area_ha": area,
                "annual_tree_cover_loss_ha": loss,
                "data_status": status,
            }
        )

    clean_records.sort(key=lambda r: r["year"])
    if any("synthetic" in str(r.get("data_status", "")).lower() for r in clean_records):
        warnings.append("Dataset contains rows marked 'synthetic_demo' — treat as illustrative test data, not observed telemetry.")

    return {
        "valid": len(errors) == 0 and len(clean_records) > 0,
        "errors": errors,
        "warnings": warnings,
        "clean_records": clean_records,
    }


def validate_forest_evidence_csv(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Validate forest evidence CSV rows for missing values, units, and negative values."""
    if not records:
        return {"valid": False, "errors": ["Evidence dataset is empty."], "warnings": [], "clean_records": []}

    df = pd.DataFrame(records)
    errors: list[str] = []
    warnings: list[str] = []
    required = {"evidence_id", "indicator", "year", "value", "unit"}
    missing_cols = required - set(df.columns)
    if missing_cols:
        errors.append(f"Missing required evidence columns: {', '.join(sorted(missing_cols))}.")
        return {"valid": False, "errors": errors, "warnings": warnings, "clean_records": []}

    allowed_units = {"ha", "fraction/year", "ha/year", "%", "percent"}
    clean_records: list[dict[str, Any]] = []
    for idx, row in df.iterrows():
        row_num = idx + 1
        unit = str(row.get("unit") or "").strip().lower()
        val = row.get("value")
        yr = row.get("year")
        if pd.isna(val) or pd.isna(yr) or not unit:
            warnings.append(f"Evidence row {row_num}: missing year, value, or unit.")
            continue
        try:
            v_num = float(val)
            y_num = int(float(yr))
        except (TypeError, ValueError):
            errors.append(f"Evidence row {row_num}: invalid numeric year or value.")
            continue
        if v_num < 0:
            errors.append(f"Evidence row {row_num}: negative value ({v_num}) is invalid.")
            continue
        if unit not in allowed_units:
            warnings.append(f"Evidence row {row_num}: non-standard unit '{unit}'.")
        clean_records.append(dict(row))

    return {
        "valid": len(errors) == 0 and len(clean_records) > 0,
        "errors": errors,
        "warnings": warnings,
        "clean_records": clean_records,
    }


def profile_uploaded_data(records: list[dict[str, Any]], columns: list[str]) -> dict[str, Any]:
    """Produce a transparent quality profile for user-uploaded tabular data."""
    if not records:
        return {
            "has_data": False,
            "row_count": 0,
            "column_count": 0,
            "columns": [],
            "missing_cells": 0,
            "has_coordinates": False,
            "numeric_columns": [],
            "notes": ["No external CSV dataset uploaded; screening uses user-entered parameters."],
        }

    df = pd.DataFrame(records)
    cols = columns or list(df.columns)
    missing_cells = int(df.isna().sum().sum())
    numeric_cols = [c for c in cols if pd.api.types.is_numeric_dtype(df[c])]
    lower_cols = {c.lower() for c in cols}
    has_coords = bool({"lat", "latitude"} & lower_cols) and bool({"lon", "lng", "longitude"} & lower_cols)

    notes = [
        f"Uploaded dataset contains {len(df):,} rows and {len(cols)} columns.",
        f"Detected {len(numeric_cols)} numeric column(s) and {missing_cells} missing cell(s).",
    ]
    if has_coords:
        notes.append("Spatial coordinates (latitude/longitude) detected in uploaded dataset.")
    else:
        notes.append("No latitude/longitude columns detected; 3D Explorer uses illustrative reference geometry.")

    return {
        "has_data": True,
        "row_count": int(len(df)),
        "column_count": int(len(cols)),
        "columns": cols,
        "missing_cells": missing_cells,
        "has_coordinates": has_coords,
        "numeric_columns": numeric_cols,
        "notes": notes,
    }
