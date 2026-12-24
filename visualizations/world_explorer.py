from typing import Any
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import pydeck as pdk


def build_spatial_scene_data(
    inputs: dict[str, Any],
    scenario_mode: str = "Original Proposal",
    uploaded_records: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """
    Build structured geospatial layers around the project's reference coordinates.
    Clearly marks illustrative geometry vs. user-uploaded coordinates.
    """
    lat = float(inputs.get("latitude", 30.3753) or 30.3753)
    lon = float(inputs.get("longitude", 78.4804) or 78.4804)
    domain = str(inputs.get("domain", "Water / dam / river"))
    is_forestry = "forest" in domain.lower() or "deforestation" in domain.lower()
    storage_mcm = float(inputs.get("proposed_storage_mcm", 300.0) or 300.0)

    scale_map = {
        "Pre-Project Past (1990)": 0.0,
        "No-Project Baseline": 0.0,
        "Sustainable Alternative": 0.45,
        "Reduced-Impact Alternative": 0.68,
        "Original Proposal": 1.0,
        "Business as usual": 0.58,
        "Conservation": 0.85,
        "Conservation + restoration": 1.05,
    }
    scale = scale_map.get(scenario_mode, 1.0)

    river_paths = [
        {
            "name": "Upstream Tributary & Corridor",
            "path": [
                [lon - 0.14, lat + 0.09],
                [lon - 0.09, lat + 0.06],
                [lon - 0.04, lat + 0.025],
                [lon, lat],
            ],
            "color": [56, 189, 248, 220],
            "width": 180,
        },
        {
            "name": "Downstream River Reach",
            "path": [
                [lon, lat],
                [lon + 0.05, lat - 0.03],
                [lon + 0.10, lat - 0.065],
                [lon + 0.16, lat - 0.09],
            ],
            "color": [34, 211, 238, 175] if (not is_forestry and scale > 0) else [56, 189, 248, 220],
            "width": 130 if (not is_forestry and scale > 0.7) else 175,
        },
    ]

    # Forest & vegetation polygons (scaled dynamically for Deforestation / Forestry scenarios)
    canopy_span = 0.06 * (scale if is_forestry else 1.0)
    canopy_alpha = int(min(190, max(65, 130 * scale))) if is_forestry else 110
    forest_polygons = [
        {
            "name": f"Primary Forest Block ({scenario_mode} — Illustrative)",
            "polygon": [
                [lon - 0.11, lat + 0.04],
                [lon - 0.05, lat + 0.04 + canopy_span],
                [lon + 0.01, lat + 0.05],
                [lon - 0.07, lat + 0.01],
            ],
            "color": [34, 197, 94, canopy_alpha],
        },
        {
            "name": f"Southern Woodland & Buffer ({scenario_mode} — Illustrative)",
            "polygon": [
                [lon + 0.02, lat - 0.01],
                [lon + 0.09, lat - 0.02],
                [lon + 0.11, lat - 0.02 - canopy_span * 0.7],
                [lon + 0.03, lat - 0.05],
            ],
            "color": [16, 185, 129, canopy_alpha],
        },
    ]
    if is_forestry and "restoration" in scenario_mode.lower():
        forest_polygons.append(
            {
                "name": "Active Restoration Corridor (Illustrative)",
                "polygon": [
                    [lon - 0.03, lat + 0.01],
                    [lon + 0.03, lat + 0.02],
                    [lon + 0.04, lat - 0.01],
                    [lon - 0.02, lat - 0.02],
                ],
                "color": [52, 211, 153, 175],
            }
        )

    # Reservoir polygon (only for non-forestry water/dam scenarios)
    reservoir_polygons = []
    if not is_forestry and scale > 0:
        r_lat = 0.022 * np.sqrt(scale) * max(0.5, min(1.8, storage_mcm / 300.0))
        r_lon = 0.038 * np.sqrt(scale) * max(0.5, min(1.8, storage_mcm / 300.0))
        reservoir_polygons.append(
            {
                "name": f"Illustrative Project / Reservoir Extent ({scenario_mode})",
                "polygon": [
                    [lon - r_lon * 1.4, lat + r_lat * 0.9],
                    [lon - r_lon * 0.3, lat + r_lat * 0.55],
                    [lon, lat],
                    [lon - r_lon * 0.4, lat - r_lat * 0.45],
                    [lon - r_lon * 1.5, lat + r_lat * 0.15],
                ],
                "color": [14, 165, 233, 145],
            }
        )

    markers = [
        {
            "name": f"Project Focus: {inputs.get('project_name', 'Project')}",
            "category": "Forestry Monitoring Zone" if is_forestry else "Project Location",
            "lat": lat,
            "lon": lon,
            "elevation": 650 if scale > 0 else 250,
            "color": [52, 211, 153, 240] if is_forestry else [251, 191, 36, 240],
            "radius": 650,
        },
        {
            "name": "Upstream Settlement Cluster (Illustrative)",
            "category": "Settlement",
            "lat": lat + 0.038,
            "lon": lon - 0.065,
            "elevation": 320,
            "color": [244, 114, 182, 210],
            "radius": 450,
        },
        {
            "name": "Downstream Agricultural & Town Zone (Illustrative)",
            "category": "Settlement",
            "lat": lat - 0.045,
            "lon": lon + 0.075,
            "elevation": 420,
            "color": [167, 139, 250, 210],
            "radius": 520,
        },
    ]

    uploaded_points = []
    provenance = "ILLUSTRATIVE_REFERENCE_GEOMETRY"
    if uploaded_records:
        df = pd.DataFrame(uploaded_records)
        col_map = {c.lower(): c for c in df.columns}
        lat_col = col_map.get("lat") or col_map.get("latitude")
        lon_col = col_map.get("lon") or col_map.get("lng") or col_map.get("longitude")
        if lat_col and lon_col:
            valid = df[[lat_col, lon_col]].dropna().head(200)
            for idx, row in valid.iterrows():
                uploaded_points.append(
                    {
                        "name": f"Uploaded Point #{idx + 1}",
                        "category": "User Dataset",
                        "lat": float(row[lat_col]),
                        "lon": float(row[lon_col]),
                        "elevation": 400,
                        "color": [52, 211, 153, 240],
                        "radius": 350,
                    }
                )
            if uploaded_points:
                lat = float(valid[lat_col].mean())
                lon = float(valid[lon_col].mean())
                provenance = "USER_COORDINATES + ILLUSTRATIVE_CONTEXT"

    rng = np.random.default_rng(42)
    terrain_cols = []
    for dx in np.linspace(-0.12, 0.12, 9):
        for dy in np.linspace(-0.08, 0.08, 7):
            dist_from_river = abs(dy + 0.55 * dx)
            elev = max(60.0, 220.0 + dist_from_river * 4800.0 + float(rng.normal(0, 35)))
            terrain_cols.append(
                {
                    "lat": lat + float(dy),
                    "lon": lon + float(dx),
                    "elevation": round(elev, 1),
                    "name": "Illustrative Valley Elevation",
                }
            )

    return {
        "center": {"lat": lat, "lon": lon},
        "domain": domain,
        "scenario_mode": scenario_mode,
        "provenance": provenance,
        "river_paths": river_paths,
        "forest_polygons": forest_polygons,
        "reservoir_polygons": reservoir_polygons,
        "markers": markers + uploaded_points,
        "terrain_cols": terrain_cols,
        "water_level_m": round(scale * 45.0, 1) if not is_forestry else 0.0,
        "layers": {
            "terrain": True,
            "rivers": True,
            "forests": True,
            "reservoir": bool(reservoir_polygons),
            "markers": True,
        },
    }


def build_pydeck_deck(scene_data: dict[str, Any], show_layers: dict[str, bool] | None = None) -> pdk.Deck:
    """Create an interactive 3D PyDeck Deck from scene_data."""
    toggles = show_layers or {"terrain": True, "rivers": True, "forests": True, "reservoir": True, "markers": True}
    layers = []

    if toggles.get("terrain", True):
        layers.append(
            pdk.Layer(
                "ColumnLayer",
                data=scene_data["terrain_cols"],
                get_position="[lon, lat]",
                get_elevation="elevation",
                elevation_scale=2.5,
                radius=600,
                get_fill_color="[45, 70, 105, 115]",
                pickable=True,
                auto_highlight=True,
            )
        )

    if toggles.get("forests", True):
        layers.append(
            pdk.Layer(
                "PolygonLayer",
                data=scene_data["forest_polygons"],
                get_polygon="polygon",
                get_fill_color="color",
                get_line_color=[52, 211, 153, 180],
                line_width_min_pixels=1,
                pickable=True,
            )
        )

    if toggles.get("reservoir", True) and scene_data["reservoir_polygons"]:
        layers.append(
            pdk.Layer(
                "PolygonLayer",
                data=scene_data["reservoir_polygons"],
                get_polygon="polygon",
                get_fill_color="color",
                get_line_color=[56, 189, 248, 240],
                line_width_min_pixels=2,
                pickable=True,
            )
        )

    if toggles.get("rivers", True):
        layers.append(
            pdk.Layer(
                "PathLayer",
                data=scene_data["river_paths"],
                get_path="path",
                get_color="color",
                get_width="width",
                width_min_pixels=3,
                pickable=True,
            )
        )

    if toggles.get("markers", True):
        layers.append(
            pdk.Layer(
                "ColumnLayer",
                data=scene_data["markers"],
                get_position="[lon, lat]",
                get_elevation="elevation",
                elevation_scale=3.0,
                radius=450,
                get_fill_color="color",
                pickable=True,
                auto_highlight=True,
            )
        )

    center = scene_data["center"]
    view_state = pdk.ViewState(
        latitude=center["lat"],
        longitude=center["lon"],
        zoom=10.6,
        pitch=48,
        bearing=-18,
    )

    return pdk.Deck(
        layers=layers,
        initial_view_state=view_state,
        map_style="https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json",
        tooltip={"text": "{name}\n{category}"},
    )


def build_plotly_3d_terrain(inputs: dict[str, Any], scenario_mode: str = "Original Proposal") -> go.Figure:
    """
    Build an interactive Plotly 3D valley terrain surface with optional illustrative
    reservoir water plane for scenario comparison.
    """
    x = np.linspace(-5, 5, 36)
    y = np.linspace(-5, 5, 36)
    X, Y = np.meshgrid(x, y)

    valley_curve = 0.25 * X
    Z = 180 + 38 * ((Y - valley_curve) ** 2) + 12 * np.sin(X * 0.9) + 8 * np.cos(Y * 1.1) - 10 * X

    fig = go.Figure()
    is_forestry = "forest" in str(inputs.get("domain", "")).lower() or "deforestation" in str(inputs.get("domain", "")).lower()
    fig.add_trace(
        go.Surface(
            x=X,
            y=Y,
            z=Z,
            colorscale="Greens" if is_forestry else "Earth",
            opacity=0.92,
            name="Illustrative Terrain",
            showscale=False,
        )
    )

    if not is_forestry and scenario_mode not in ("No-Project Baseline", "Pre-Project Past (1990)"):
        scale = 1.0 if scenario_mode == "Original Proposal" else (0.72 if "Reduced" in scenario_mode else 0.55)
        water_z = 215.0 + 45.0 * scale
        W_Z = np.where((X <= 0.4) & (Z <= water_z), water_z, np.nan)
        fig.add_trace(
            go.Surface(
                x=X,
                y=Y,
                z=W_Z,
                colorscale=[[0, "#0284C7"], [1, "#38BDF8"]],
                opacity=0.72,
                showscale=False,
                name="Illustrative Reservoir Plane",
            )
        )

    fig.update_layout(
        title=f"3D Landscape Surface ({scenario_mode} — Illustrative)",
        paper_bgcolor="rgba(10, 15, 28, 0.0)",
        font=dict(color="#E2E8F0"),
        height=470,
        margin=dict(l=10, r=10, t=45, b=10),
        scene=dict(
            xaxis_title="Upstream ← Corridor (km) → Downstream",
            yaxis_title="Cross-Valley (km)",
            zaxis_title="Relative Elevation (m)",
            bgcolor="rgba(15, 23, 42, 0.7)",
        ),
    )
    return fig
