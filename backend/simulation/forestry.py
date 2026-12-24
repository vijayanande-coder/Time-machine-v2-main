from abc import ABC, abstractmethod
from typing import Any


class ForestModelAdapter(ABC):
    """
    Extensible interface for forest-cover projection models.
    Allows plugging in satellite-derived forest-cover series, spatial deforestation
    models, or validated ML models without modifying the LangGraph workflow or UI.
    """

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Human-readable identifier of the forest projection model."""

    @abstractmethod
    def project_annual(
        self,
        starting_area_ha: float,
        base_year: int,
        horizon_years: int,
        annual_loss_rate: float,
        restoration_ha_per_year: float,
    ) -> list[dict[str, Any]]:
        """Return annual projected forest area records."""


class BaselineForestModel(ForestModelAdapter):
    """
    Baseline compound-loss + linear-restoration screening model.
    Formula: A(t+1) = max(0, A(t) * (1 - annual_loss_rate) + restoration_ha_per_year).
    Clearly labeled as a synthetic baseline demonstration, not a calibrated forecast.
    """

    model_name = "baseline_compound_screening_v1"

    def project_annual(
        self,
        starting_area_ha: float,
        base_year: int,
        horizon_years: int,
        annual_loss_rate: float,
        restoration_ha_per_year: float,
    ) -> list[dict[str, Any]]:
        area = max(0.0, float(starting_area_ha))
        rate = max(0.0, min(1.0, float(annual_loss_rate)))
        restoration = max(0.0, float(restoration_ha_per_year))

        rows = []
        for offset in range(0, max(1, int(horizon_years)) + 1):
            year = base_year + offset
            loss_ha = area * rate if offset > 0 else 0.0
            rows.append(
                {
                    "year": year,
                    "horizon_offset": offset,
                    "forest_area_ha": round(area, 2),
                    "annual_loss_ha": round(loss_ha, 2),
                    "restoration_ha": round(restoration if offset > 0 else 0.0, 2),
                }
            )
            area = max(0.0, area * (1.0 - rate) + restoration)
        return rows


class SatelliteForestAdapterSpec(ForestModelAdapter):
    """Placeholder extension point for satellite-derived (e.g., Hansen/Sentinel-2) forest cover."""

    model_name = "satellite_forest_adapter_spec"

    def project_annual(self, starting_area_ha, base_year, horizon_years, annual_loss_rate, restoration_ha_per_year):
        raise NotImplementedError("Connect Earth Engine / Sentinel-2 ingestion pipeline to activate.")


class MLForestModelAdapterSpec(ForestModelAdapter):
    """Placeholder extension point for validated ML / spatial deforestation models."""

    model_name = "ml_spatial_forest_adapter_spec"

    def project_annual(self, starting_area_ha, base_year, horizon_years, annual_loss_rate, restoration_ha_per_year):
        raise NotImplementedError("Connect trained spatial ML model weights and covariates to activate.")


DEFAULT_FOREST_SCENARIOS = {
    "Business as usual": {
        "key": "business_as_usual",
        "annual_loss_rate": 0.015,
        "restoration_ha_per_year": 0.0,
        "notes": "Assumed baseline annual deforestation rate with no active restoration.",
    },
    "Conservation": {
        "key": "conservation",
        "annual_loss_rate": 0.005,
        "restoration_ha_per_year": 0.0,
        "notes": "Protected-area enforcement reduces annual loss rate; no active restoration.",
    },
    "Conservation + restoration": {
        "key": "conservation_restoration",
        "annual_loss_rate": 0.003,
        "restoration_ha_per_year": 300.0,
        "notes": "Strong conservation reduces loss rate and pairs with annual reforestation.",
    },
}


def run_forestry_projection(
    inputs: dict[str, Any],
    historical_records: list[dict[str, Any]] | None = None,
    scenario_assumptions: list[dict[str, Any]] | None = None,
    model: ForestModelAdapter | None = None,
) -> dict[str, Any]:
    """
    Run the 3-scenario forestry projection (Business as usual, Conservation,
    Conservation + restoration) for 5, 10, 20, and 30+ year horizons.
    """
    adapter = model or BaselineForestModel()
    hist_area = max(0.0, float(inputs.get("historical_forest_area_ha", 100000.0) or 100000.0))
    curr_area = max(0.0, float(inputs.get("current_forest_area_ha", 76000.0) or 76000.0))
    base_year = int(inputs.get("forest_base_year", 2025) or 2025)

    # Override starting area & base_year from validated historical records if present
    if historical_records:
        sorted_hist = sorted(historical_records, key=lambda r: int(r["year"]))
        hist_area = float(sorted_hist[0]["forest_area_ha"])
        curr_area = float(sorted_hist[-1]["forest_area_ha"])
        base_year = int(sorted_hist[-1]["year"])

    # User-configured BAU rate (stored in % in UI, e.g. 1.5 -> 0.015)
    user_rate_pct = float(inputs.get("annual_deforestation_rate_pct", 1.5) or 1.5)
    user_rate_frac = max(0.0, min(1.0, user_rate_pct / 100.0))
    user_restoration = max(0.0, float(inputs.get("annual_restoration_ha", 300.0) or 300.0))

    # Build scenario parameters (allow CSV scenario_assumptions override)
    scenario_configs = {
        "Business as usual": {
            "annual_loss_rate": user_rate_frac,
            "restoration_ha_per_year": 0.0,
            "notes": f"Assumed {user_rate_frac*100:.2f}% annual loss of remaining forest; no restoration.",
        },
        "Conservation": {
            "annual_loss_rate": min(user_rate_frac, 0.005) if user_rate_frac > 0 else 0.005,
            "restoration_ha_per_year": 0.0,
            "notes": "Assumed 0.50% annual loss under conservation protection; no restoration.",
        },
        "Conservation + restoration": {
            "annual_loss_rate": min(user_rate_frac, 0.003) if user_rate_frac > 0 else 0.003,
            "restoration_ha_per_year": user_restoration,
            "notes": f"Assumed 0.30% annual loss plus {user_restoration:,.0f} ha/year active restoration.",
        },
    }

    if scenario_assumptions:
        for row in scenario_assumptions:
            raw_name = str(row.get("scenario", "")).strip().lower()
            rate = float(row.get("annual_loss_rate", 0.0) or 0.0)
            rest = float(row.get("restoration_ha_per_year", 0.0) or 0.0)
            notes = str(row.get("notes", "") or "")
            if "business" in raw_name or "bau" in raw_name:
                target = "Business as usual"
            elif "restoration" in raw_name:
                target = "Conservation + restoration"
            elif "conservation" in raw_name:
                target = "Conservation"
            else:
                continue
            scenario_configs[target] = {
                "annual_loss_rate": max(0.0, min(1.0, rate)),
                "restoration_ha_per_year": max(0.0, rest),
                "notes": notes or scenario_configs[target]["notes"],
            }

    horizon = max(30, int(inputs.get("horizon_years", 30) or 30))
    milestones = [5, 10, 20, 30]

    annual_series: list[dict[str, Any]] = []
    milestone_rows: list[dict[str, Any]] = []
    scenario_summaries: list[dict[str, Any]] = []

    historical_loss_pct = round(((hist_area - curr_area) / hist_area) * 100.0, 2) if hist_area > 0 else 0.0

    for scen_name, cfg in scenario_configs.items():
        proj = adapter.project_annual(
            starting_area_ha=curr_area,
            base_year=base_year,
            horizon_years=horizon,
            annual_loss_rate=cfg["annual_loss_rate"],
            restoration_ha_per_year=cfg["restoration_ha_per_year"],
        )
        for p in proj:
            annual_series.append(
                {
                    "scenario": scen_name,
                    "data_type": "Simulated Scenario",
                    "provenance": "SIMULATED_SCENARIO_NOT_A_FORECAST",
                    **p,
                }
            )

        by_offset = {p["horizon_offset"]: p for p in proj}
        m_row: dict[str, Any] = {
            "scenario": scen_name,
            "annual_loss_rate_pct": round(cfg["annual_loss_rate"] * 100.0, 2),
            "restoration_ha_per_year": round(cfg["restoration_ha_per_year"], 1),
        }
        for m in milestones:
            area_m = by_offset[m]["forest_area_ha"]
            loss_from_curr_pct = round(((curr_area - area_m) / curr_area) * 100.0, 2) if curr_area > 0 else 0.0
            m_row[f"year_{m}_ha"] = area_m
            m_row[f"year_{m}_loss_pct"] = loss_from_curr_pct

        milestone_rows.append(m_row)

        area_30 = by_offset[30]["forest_area_ha"]
        loss_30_pct = round(((curr_area - area_30) / curr_area) * 100.0, 2) if curr_area > 0 else 0.0
        scenario_summaries.append(
            {
                "scenario": scen_name,
                "starting_area_ha": round(curr_area, 1),
                "projected_5yr_ha": by_offset[5]["forest_area_ha"],
                "projected_10yr_ha": by_offset[10]["forest_area_ha"],
                "projected_20yr_ha": by_offset[20]["forest_area_ha"],
                "projected_30yr_ha": area_30,
                "projected_30yr_loss_pct": loss_30_pct,
                "annual_loss_rate_pct": round(cfg["annual_loss_rate"] * 100.0, 2),
                "restoration_ha_per_year": round(cfg["restoration_ha_per_year"], 1),
                "notes": cfg["notes"],
            }
        )

    return {
        "model_name": adapter.model_name,
        "base_year": base_year,
        "historical_forest_area_ha": round(hist_area, 2),
        "current_forest_area_ha": round(curr_area, 2),
        "historical_loss_pct": historical_loss_pct,
        "horizon_years": horizon,
        "annual_series": annual_series,
        "milestones": milestone_rows,
        "scenario_summaries": scenario_summaries,
        "provenance": "SYNTHETIC_BASELINE_DEMONSTRATION — NOT A REAL FOREST FORECAST",
    }
