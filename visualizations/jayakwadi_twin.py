from typing import Any
import numpy as np
import plotly.graph_objects as go
import pydeck as pdk


def build_jayakwadi_pydeck(
    water_level_pct: float = 65.0,
    perspective: str = "Aerial",
    layers_toggle: dict[str, bool] | None = None,
) -> pdk.Deck:
    """
    Lightweight PyDeck 3D Conceptual Reconstruction of Jayakwadi Dam & Nathsagar Reservoir
    (Paithan, Maharashtra: 19.4856, 75.3706).
    """
    lat, lon = 19.4856, 75.3706
    toggles = layers_toggle or {"water": True, "vegetation": True, "agriculture": True, "settlements": True}
    scale = max(0.25, min(1.15, water_level_pct / 75.0))

    layers = []

    # Surrounding terrain columns
    rng = np.random.default_rng(19)
    terrain = []
    for dx in np.linspace(-0.14, 0.14, 8):
        for dy in np.linspace(-0.09, 0.09, 6):
            elev = max(40.0, 110.0 + abs(dy) * 1800.0 + float(rng.normal(0, 20)))
            terrain.append({"lon": lon + float(dx), "lat": lat + float(dy), "elevation": round(elev, 1), "name": "Deccan Plateau Terrain (Conceptual)"})

    layers.append(
        pdk.Layer(
            "ColumnLayer",
            data=terrain,
            get_position="[lon, lat]",
            get_elevation="elevation",
            elevation_scale=2.0,
            radius=650,
            get_fill_color="[24, 48, 40, 105]",
            pickable=True,
        )
    )

    if toggles.get("agriculture", True):
        ag_polys = [
            {
                "name": "Paithan Left & Right Bank Agricultural Command Area",
                "polygon": [[lon + 0.01, lat - 0.01], [lon + 0.12, lat - 0.02], [lon + 0.11, lat - 0.08], [lon + 0.02, lat - 0.07]],
                "color": [217, 119, 6, 85],
            }
        ]
        layers.append(pdk.Layer("PolygonLayer", data=ag_polys, get_polygon="polygon", get_fill_color="color", pickable=True))

    if toggles.get("vegetation", True):
        veg_polys = [
            {
                "name": "Jayakwadi Bird Sanctuary & Riparian Vegetation",
                "polygon": [[lon - 0.09, lat + 0.03], [lon - 0.02, lat + 0.06], [lon - 0.01, lat + 0.02], [lon - 0.07, lat + 0.01]],
                "color": [16, 185, 129, 115],
            }
        ]
        layers.append(pdk.Layer("PolygonLayer", data=veg_polys, get_polygon="polygon", get_fill_color="color", pickable=True))

    if toggles.get("water", True):
        # Nathsagar Reservoir extent scales with water_level_pct
        res_polys = [
            {
                "name": f"Nathsagar Reservoir (Conceptual Level: {water_level_pct:.0f}%)",
                "polygon": [
                    [lon - 0.11 * scale, lat + 0.025 * scale],
                    [lon - 0.03 * scale, lat + 0.04 * scale],
                    [lon, lat],
                    [lon - 0.025 * scale, lat - 0.03 * scale],
                    [lon - 0.10 * scale, lat - 0.015 * scale],
                ],
                "color": [14, 165, 233, 165],
            }
        ]
        layers.append(pdk.Layer("PolygonLayer", data=res_polys, get_polygon="polygon", get_fill_color="color", get_line_color=[34, 211, 238, 220], line_width_min_pixels=2, pickable=True))

        rivers = [
            {"name": "Godavari River (Upstream)", "path": [[lon - 0.16, lat + 0.04], [lon - 0.08, lat + 0.015], [lon, lat]], "color": [34, 211, 238, 220], "width": 200},
            {"name": "Godavari River (Downstream)", "path": [[lon, lat], [lon + 0.06, lat - 0.025], [lon + 0.15, lat - 0.05]], "color": [56, 189, 248, 190], "width": int(110 + 90 * scale)},
            {"name": "Paithan Irrigation Canals", "path": [[lon, lat], [lon + 0.04, lat - 0.05], [lon + 0.10, lat - 0.07]], "color": [45, 212, 191, 180], "width": 85},
        ]
        layers.append(pdk.Layer("PathLayer", data=rivers, get_path="path", get_color="color", get_width="width", width_min_pixels=2, pickable=True))

    if toggles.get("settlements", True):
        markers = [
            {"name": "Jayakwadi Dam Wall (Paithan)", "lon": lon, "lat": lat, "elevation": 650, "color": [251, 191, 36, 240]},
            {"name": "Paithan Town Settlement", "lon": lon + 0.028, "lat": lat - 0.012, "elevation": 320, "color": [244, 114, 182, 220]},
            {"name": "Upstream Rural Cluster", "lon": lon - 0.085, "lat": lat + 0.042, "elevation": 260, "color": [167, 139, 250, 210]},
        ]
        layers.append(pdk.Layer("ColumnLayer", data=markers, get_position="[lon, lat]", get_elevation="elevation", elevation_scale=2.5, radius=420, get_fill_color="color", pickable=True))

    pitch = 42 if perspective == "Aerial" else 68
    zoom = 10.6 if perspective == "Aerial" else 11.8
    return pdk.Deck(
        layers=layers,
        initial_view_state=pdk.ViewState(latitude=lat, longitude=lon, zoom=zoom, pitch=pitch, bearing=-20),
        map_style="https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json",
        tooltip={"text": "{name}"},
    )


def build_jayakwadi_plotly_3d(water_level_pct: float = 65.0) -> go.Figure:
    """Lightweight Plotly 3D Conceptual Terrain & Nathsagar Water Surface (no GPU needed)."""
    x = np.linspace(-4, 4, 30)
    y = np.linspace(-4, 4, 30)
    X, Y = np.meshgrid(x, y)
    Z = 415 + 14 * (Y ** 2) - 4 * X + 5 * np.sin(X)

    water_elev = 422.0 + (water_level_pct / 100.0) * 32.0
    W_Z = np.where((X <= 0.2) & (Z <= water_elev), water_elev, np.nan)

    fig = go.Figure()
    fig.add_trace(go.Surface(x=X, y=Y, z=Z, colorscale="Greens", opacity=0.9, showscale=False, name="Terrain"))
    fig.add_trace(
        go.Surface(
            x=X,
            y=Y,
            z=W_Z,
            colorscale=[[0, "#0284C7"], [1, "#22D3EE"]],
            opacity=0.78,
            showscale=False,
            name="Nathsagar Water Plane",
        )
    )
    fig.update_layout(
        title=f"Jayakwadi 3D Conceptual Terrain & Reservoir Level ({water_level_pct:.0f}%)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#E2EFE9"),
        height=420,
        margin=dict(l=0, r=0, t=45, b=0),
        scene=dict(
            xaxis_title="Upstream ← Godavari → Downstream",
            yaxis_title="Cross-Valley (km)",
            zaxis_title="Relative Elevation (m)",
            bgcolor="rgba(6, 17, 13, 0.8)",
        ),
    )
    return fig
