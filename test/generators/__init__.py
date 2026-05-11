"""
SciVis Test Data Generators Package
"""

from .base_generator import BaseGenerator, BACKGROUND_PRESETS, COLORMAP_CATEGORIES
from .streamlines import StreamlinesGenerator, generate_streamlines_samples
from .glyphs import GlyphsGenerator, generate_glyphs_samples
from .volume import VolumeGenerator, generate_volume_samples
from .two_d import TwoDGenerator, generate_2d_samples
from .surface import SurfaceGenerator, generate_surface_samples
from .wireframe import WireframeGenerator, generate_wireframe_samples
from .points import PointsGenerator, generate_points_samples

__all__ = [
    'BaseGenerator',
    'BACKGROUND_PRESETS',
    'COLORMAP_CATEGORIES',
    'StreamlinesGenerator', 'generate_streamlines_samples',
    'GlyphsGenerator', 'generate_glyphs_samples',
    'VolumeGenerator', 'generate_volume_samples',
    'TwoDGenerator', 'generate_2d_samples',
    'SurfaceGenerator', 'generate_surface_samples',
    'WireframeGenerator', 'generate_wireframe_samples',
    'PointsGenerator', 'generate_points_samples',
]

