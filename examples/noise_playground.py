"""Editable Augraphy settings for the browser noise playground."""

from __future__ import annotations

import random
from copy import deepcopy

import numpy as np
from augraphy import (
    BindingsAndFasteners,
    BleedThrough,
    DirtyDrum,
    Folding,
    Gamma,
    InkColorSwap,
    InkMottling,
    InkShifter,
    Letterpress,
    LightingGradient,
    Markup,
    NoiseTexturize,
    NoisyLines,
    PageBorder,
    Scribbles,
    ShadowCast,
)
from augraphy.base.augmentationpipeline import AugraphyPipeline
from PIL import Image

from receiptgen import LayoutConfig, NoiseConfig, ReceiptConfig, generate_receipt

DEFAULT_EFFECTS: dict[str, dict[str, object]] = {
    "NoiseTexturize": {
        "enabled": False,
        "probability": 0.34,
        "parameters": {
            "sigma_range": [1, 2],
            "turbulence_range": [1, 3],
            "texture_width_range": [10, 300],
            "texture_height_range": [10, 300],
        },
    },
    "Scribbles": {
        "enabled": False,
        "probability": 0.5,
        "parameters": {
            "scribbles_type": "random",
            "scribbles_ink": "random",
            "scribbles_location": "random",
            "scribbles_size_range": [100, 600],
            "scribbles_count_range": [1, 6],
            "scribbles_thickness_range": [1, 3],
            "scribbles_brightness_change": [8, 16],
            "scribbles_skeletonize": 0,
            "scribbles_skeletonize_iterations": [2, 3],
            "scribbles_color": "random",
            "scribbles_text": "random",
            "scribbles_text_font": "random",
            "scribbles_text_rotate_range": [0, 360],
            "scribbles_lines_stroke_count_range": [1, 6],
        },
    },
    "NoisyLines": {
        "enabled": False,
        "probability": 0.4,
        "parameters": {
            "noisy_lines_location": "random",
            "noisy_lines_number_range": [3, 5],
            "noisy_lines_color": [0, 0, 0],
            "noisy_lines_thickness_range": [2, 2],
            "noisy_lines_random_noise_intensity_range": [0.01, 0.1],
            "noisy_lines_length_interval_range": [0, 100],
            "noisy_lines_gaussian_kernel_value_range": [3, 3],
            "noisy_lines_overlay_method": "ink_to_paper",
        },
    },
    "DirtyDrum": {
        "enabled": False,
        "probability": 0.4,
        "parameters": {
            "line_width_range": [5, 10],
            "line_concentration": 0.3,
            "noise_intensity": 0.2,
            "noise_value": [0, 10],
            "ksize": [3, 3],
            "sigmaX": 0,
        },
    },
    "Letterpress": {
        "enabled": False,
        "probability": 0.9,
        "parameters": {
            "n_samples": [50, 100],
            "n_clusters": [10, 10],
            "std_range": [100, 400],
            "value_range": [200, 255],
            "blur": 0.1,
        },
    },
    "Folding": {
        "enabled": False,
        "probability": 0.2,
        "parameters": {
            "fold_x": None,
            "fold_deviation": [0, 0],
            "fold_count": 2,
            "fold_noise": 0.01,
            "fold_angle_range": [0, 0],
            "gradient_width": [0.1, 0.2],
            "gradient_height": [0.01, 0.02],
            "backdrop_color": [0, 0, 0],
        },
    },
    "Binding and fasteners": {
        "enabled": False,
        "probability": 0.2,
        "parameters": {
            "overlay_types": "random",
            "foreground": None,
            "effect_type": "random",
            "width_range": "random",
            "height_range": "random",
            "angle_range": [-30, 30],
            "ntimes": [2, 6],
            "nscales": [1.0, 1.5],
            "edge": "random",
            "edge_offset": [5, 20],
            "use_figshare_library": 0,
        },
    },
    "Bleed through": {
        "enabled": False,
        "probability": 0.2,
        "parameters": {
            "intensity_range": [0.1, 0.9],
            "color_range": [0, 224],
            "ksize": [17, 17],
            "sigmaX": 1,
            "alpha": 0.2,
            "offsets": [20, 20],
        },
    },
    "Gamma": {"enabled": False, "probability": 0.2, "parameters": {"gamma_range": [0.5, 1.5]}},
    "Ink color swap": {
        "enabled": False,
        "probability": 0.2,
        "parameters": {
            "ink_swap_color": "random",
            "ink_swap_sequence_number_range": [5, 10],
            "ink_swap_min_width_range": [2, 3],
            "ink_swap_max_width_range": [100, 120],
            "ink_swap_min_height_range": [2, 3],
            "ink_swap_max_height_range": [100, 120],
            "ink_swap_min_area_range": [10, 20],
            "ink_swap_max_area_range": [400, 500],
        },
    },
    "Ink mottling": {
        "enabled": False,
        "probability": 0.2,
        "parameters": {
            "ink_mottling_alpha_range": [0.2, 0.3],
            "ink_mottling_noise_scale_range": [2, 2],
            "ink_mottling_gaussian_kernel_range": [3, 5],
        },
    },
    "Ink shifter": {
        "enabled": False,
        "probability": 0.2,
        "parameters": {
            "text_shift_scale_range": [18, 27],
            "text_shift_factor_range": [1, 4],
            "text_fade_range": [0, 2],
            "blur_kernel_size": [5, 5],
            "blur_sigma": 0,
            "noise_type": "random",
        },
    },
    "Lighting gradient": {
        "enabled": False,
        "probability": 0.2,
        "parameters": {
            "light_position": None,
            "direction": None,
            "max_brightness": 255,
            "min_brightness": 0,
            "mode": "gaussian",
            "linear_decay_rate": None,
            "transparency": None,
            "numba_jit": 1,
        },
    },
    "Markup": {
        "enabled": False,
        "probability": 0.2,
        "parameters": {
            "num_lines_range": [2, 7],
            "markup_length_range": [0.5, 1],
            "markup_thickness_range": [1, 3],
            "markup_type": "random",
            "markup_ink": "random",
            "markup_color": "random",
            "large_word_mode": "random",
            "single_word_mode": False,
            "repetitions": 1,
        },
    },
    "Page border": {
        "enabled": False,
        "probability": 0.2,
        "parameters": {
            "page_border_width_height": "random",
            "page_border_color": [0, 0, 0],
            "page_border_background_color": [0, 0, 0],
            "page_border_use_cache_images": 0,
            "page_border_trim_sides": [0, 0, 0, 0],
            "page_numbers": "random",
            "page_rotate_angle_in_order": 1,
            "page_rotation_angle_range": [-3, 3],
            "curve_frequency": [0, 1],
            "curve_height": [2, 4],
            "curve_length_one_side": [50, 100],
            "same_page_border": 1,
            "numba_jit": 1,
        },
    },
    "Shadow cast": {
        "enabled": False,
        "probability": 0.2,
        "parameters": {
            "shadow_side": "random",
            "shadow_vertices_range": [1, 20],
            "shadow_width_range": [0.3, 0.8],
            "shadow_height_range": [0.3, 0.8],
            "shadow_color": [0, 0, 0],
            "shadow_opacity_range": [0.2, 0.9],
            "shadow_iterations_range": [1, 2],
            "shadow_blur_kernel_range": [101, 301],
        },
    },
}

LOAD_DEFAULTS = deepcopy(DEFAULT_EFFECTS)
LOAD_DEFAULTS["DirtyDrum"]["enabled"] = True
LOAD_DEFAULTS["Letterpress"]["enabled"] = True
LOAD_DEFAULTS["Letterpress"]["parameters"]["blur"] = 0

_LIST_ARGUMENTS = {"scribbles_brightness_change"}


def _effects_from_payload(payload: dict[str, object]) -> dict[str, dict[str, object]]:
    """Validate effect names and fill missing values from safe defaults."""
    effects: dict[str, dict[str, object]] = {}
    for name, default in DEFAULT_EFFECTS.items():
        posted = payload.get(name, {})
        if not isinstance(posted, dict):
            raise ValueError(f"Settings for {name} must be an object")
        parameters = posted.get("parameters", {})
        if not isinstance(parameters, dict):
            raise ValueError(f"Parameters for {name} must be an object")
        clean_parameters = dict(default["parameters"])
        for key, value in parameters.items():
            if key not in clean_parameters:
                raise ValueError(f"Unknown {name} parameter: {key}")
            if isinstance(value, list) and key not in _LIST_ARGUMENTS:
                value = tuple(value)
            clean_parameters[key] = value
        effects[name] = {
            "enabled": bool(posted.get("enabled", default["enabled"])),
            "probability": max(
                0.0, min(1.0, float(posted.get("probability", default["probability"])))
            ),
            "parameters": clean_parameters,
        }
    return effects


def render_noise_playground(
    payload: dict[str, object], *, receipt_seed: int = 7, noise_seed: int = 7
) -> Image.Image:
    """Render one fixed receipt using the editable noise effect settings."""
    effects = _effects_from_payload(payload)
    receipt = generate_receipt(
        ReceiptConfig(layout=LayoutConfig.retail(), noise=NoiseConfig(enabled=False)),
        seed=receipt_seed,
    )
    rng = random.Random(noise_seed)

    def chance(name: str) -> float:
        effect = effects[name]
        return float(effect["probability"]) if effect["enabled"] else 0.0

    ink_phase = [
        NoiseTexturize(**effects["NoiseTexturize"]["parameters"], p=chance("NoiseTexturize")),
        Scribbles(**effects["Scribbles"]["parameters"], p=chance("Scribbles")),
        NoisyLines(
            noisy_lines_direction=rng.choice([0, 1]),
            **effects["NoisyLines"]["parameters"],
            p=chance("NoisyLines"),
        ),
        DirtyDrum(
            direction=rng.choice([0, 1]),
            **effects["DirtyDrum"]["parameters"],
            p=chance("DirtyDrum"),
        ),
        Letterpress(**effects["Letterpress"]["parameters"], p=chance("Letterpress")),
    ]
    additional = {
        "Folding": Folding,
        "Binding and fasteners": BindingsAndFasteners,
        "Bleed through": BleedThrough,
        "Gamma": Gamma,
        "Ink color swap": InkColorSwap,
        "Ink mottling": InkMottling,
        "Ink shifter": InkShifter,
        "Lighting gradient": LightingGradient,
        "Markup": Markup,
        "Page border": PageBorder,
        "Shadow cast": ShadowCast,
    }
    ink_phase.extend(
        augmentation(**effects[name]["parameters"], p=chance(name))
        for name, augmentation in additional.items()
    )
    pipeline = AugraphyPipeline(ink_phase=ink_phase, random_seed=(noise_seed % (2**31 - 1)) or 1)
    return Image.fromarray(pipeline(np.asarray(receipt.image.convert("RGB"))))
