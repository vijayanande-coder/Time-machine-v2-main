from abc import ABC, abstractmethod
from typing import Any


class GeospatialEngineAdapter(ABC):
    """
    Future-compatible geospatial rendering interface.
    Allows swapping or extending PyDeck with CesiumJS or Three.js without
    changing simulation or domain logic.
    """

    @property
    @abstractmethod
    def engine_name(self) -> str:
        """Identifier of the rendering backend."""

    @abstractmethod
    def export_scene_spec(self, scene_data: dict[str, Any]) -> dict[str, Any]:
        """Convert normalized spatial layers into engine-specific scene configuration."""


class PyDeckAdapter(GeospatialEngineAdapter):
    engine_name = "pydeck"

    def export_scene_spec(self, scene_data: dict[str, Any]) -> dict[str, Any]:
        return {
            "engine": self.engine_name,
            "center": scene_data.get("center", {"lat": 30.3753, "lon": 78.4804}),
            "layers": list(scene_data.get("layers", {}).keys()),
            "provenance": scene_data.get("provenance", "ILLUSTRATIVE_REFERENCE"),
        }


class CesiumJSAdapterSpec(GeospatialEngineAdapter):
    """Future integration spec for CesiumJS 3D Tiles / Terrain."""

    engine_name = "cesiumjs-spec-v1"

    def export_scene_spec(self, scene_data: dict[str, Any]) -> dict[str, Any]:
        center = scene_data.get("center", {"lat": 30.3753, "lon": 78.4804})
        return {
            "engine": self.engine_name,
            "status": "architecture_ready",
            "camera_destination": {
                "longitude": center["lon"],
                "latitude": center["lat"],
                "height_m": 18000,
            },
            "entities": scene_data.get("markers", []),
            "note": "Connect Cesium Ion token & terrain provider in a dedicated component to activate.",
        }


class ThreeJSAdapterSpec(GeospatialEngineAdapter):
    """Future integration spec for Three.js WebGL mesh scenes."""

    engine_name = "threejs-spec-v1"

    def export_scene_spec(self, scene_data: dict[str, Any]) -> dict[str, Any]:
        return {
            "engine": self.engine_name,
            "status": "architecture_ready",
            "terrain_grid_resolution": "36x36",
            "water_level_m": scene_data.get("water_level_m", 0.0),
            "note": "Exports heightfield & vector overlays for custom WebGL/Three.js canvas.",
        }
