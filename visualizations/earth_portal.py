import plotly.graph_objects as go


def build_3d_earth_portal(
    lat: float = 19.4856,
    lon: float = 75.3706,
    location_name: str = "Jayakwadi Dam, Paithan",
    rotation_offset: float = 0.0,
) -> go.Figure:
    """
    Lightweight Plotly 3D Orthographic Earth with a glowing location marker.
    Works on any Windows 11 laptop without a dedicated GPU.
    """
    fig = go.Figure()

    # Outer glow ring
    fig.add_trace(
        go.Scattergeo(
            lat=[lat],
            lon=[lon],
            mode="markers",
            marker=dict(size=24, color="rgba(34, 211, 238, 0.28)", line=dict(width=1.5, color="#22D3EE")),
            hoverinfo="skip",
            showlegend=False,
        )
    )

    # Core glowing marker
    fig.add_trace(
        go.Scattergeo(
            lat=[lat],
            lon=[lon],
            mode="markers+text",
            text=[f"  {location_name}"],
            textposition="middle right",
            textfont=dict(color="#ECFDF5", size=12, family="Space Grotesk, sans-serif"),
            marker=dict(size=11, color="#10B981", line=dict(width=2, color="#ECFDF5")),
            hovertemplate=f"<b>{location_name}</b><br>Lat: {lat:.4f}, Lon: {lon:.4f}<extra></extra>",
            showlegend=False,
        )
    )

    fig.update_geos(
        projection_type="orthographic",
        projection_rotation=dict(lon=lon + rotation_offset, lat=max(-45.0, min(45.0, lat)), roll=0),
        showland=True,
        landcolor="#0F2920",
        showocean=True,
        oceancolor="#06131A",
        showlakes=True,
        lakecolor="#0E7490",
        showrivers=True,
        rivercolor="#22D3EE",
        showcountries=True,
        countrycolor="rgba(45, 212, 191, 0.28)",
        coastlinecolor="rgba(45, 212, 191, 0.45)",
        bgcolor="rgba(0,0,0,0)",
    )

    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        geo_bgcolor="rgba(0,0,0,0)",
        height=400,
        margin=dict(l=0, r=0, t=10, b=10),
    )
    return fig
