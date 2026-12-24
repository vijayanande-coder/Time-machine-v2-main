import math
from typing import Any
import folium


def build_folium_map(
    lat: float,
    lon: float,
    project_name: str,
    location_label: str,
    category: str = "Water and dams",
    scale_area_ha: float = 3500.0,
) -> folium.Map:
    """
    Build a clean, light-themed Folium map showing the project location,
    illustrative affected footprint radius, and nearby river/settlement reference markers.
    """
    m = folium.Map(location=[lat, lon], zoom_start=11, tiles="OpenStreetMap")

    # Project marker
    folium.Marker(
        location=[lat, lon],
        popup=folium.Popup(f"<b>{project_name}</b><br>{location_label}<br>Category: {category}", max_width=260),
        tooltip=f"Project Site: {project_name}",
        icon=folium.Icon(color="darkgreen", icon="leaf", prefix="fa"),
    ).add_to(m)

    # Illustrative footprint / impact radius (1 ha = 10,000 m^2 -> radius = sqrt(area / pi))
    if scale_area_ha > 0:
        radius_m = max(400.0, min(15000.0, math.sqrt((scale_area_ha * 10000.0) / math.pi)))
        folium.Circle(
            location=[lat, lon],
            radius=radius_m,
            color="#1B4332",
            weight=2,
            fill=True,
            fill_color="#2D6A4F",
            fill_opacity=0.18,
            tooltip=f"Illustrative Project Footprint (~{scale_area_ha:,.0f} ha)",
        ).add_to(m)

    # Illustrative upstream/downstream or surrounding context markers
    folium.CircleMarker(
        location=[lat + 0.035, lon - 0.055],
        radius=6,
        color="#0284C7",
        fill=True,
        fill_opacity=0.85,
        tooltip="Upstream / Catchment Context",
    ).add_to(m)
    folium.CircleMarker(
        location=[lat - 0.04, lon + 0.06],
        radius=6,
        color="#D97706",
        fill=True,
        fill_opacity=0.85,
        tooltip="Downstream / Nearby Settlement Context",
    ).add_to(m)

    return m
