"""Editable Augraphy settings for the browser noise playground."""

from __future__ import annotations

import random

import numpy as np
from augraphy import DirtyDrum, Letterpress, NoiseTexturize, NoisyLines, Scribbles
from augraphy.base.augmentationpipeline import AugraphyPipeline
from PIL import Image

from receiptgen import LayoutConfig, NoiseConfig, ReceiptConfig, generate_receipt

DEFAULT_EFFECTS: dict[str, dict[str, object]] = {
    "NoiseTexturize": {
        "enabled": True,
        "probability": 0.34,
        "parameters": {
            "sigma_range": [1, 2],
            "turbulence_range": [1, 3],
            "texture_width_range": [10, 300],
            "texture_height_range": [10, 300],
        },
    },
    "Scribbles": {
        "enabled": True,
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
        "enabled": True,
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
        "enabled": True,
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
        "enabled": True,
        "probability": 0.9,
        "parameters": {
            "n_samples": [50, 100],
            "n_clusters": [10, 10],
            "std_range": [100, 400],
            "value_range": [200, 255],
            "blur": 0.1,
        },
    },
}

_TUPLE_KEYS = {
    "noise_value",
    "noisy_lines_color",
    "ksize",
    "scribbles_skeletonize_iterations",
}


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
            if key.endswith("_range") or key in _TUPLE_KEYS:
                if not isinstance(value, list) or len(value) not in (2, 3):
                    raise ValueError(f"{name}.{key} must be a numeric list")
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


def render_noise_playground(payload: dict[str, object], *, seed: int = 7) -> Image.Image:
    """Render one fixed receipt using the editable noise effect settings."""
    effects = _effects_from_payload(payload)
    receipt = generate_receipt(
        ReceiptConfig(layout=LayoutConfig.retail(), noise=NoiseConfig(enabled=False)),
        seed=seed,
    )
    rng = random.Random(seed ^ 0xD3634A3)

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
    pipeline = AugraphyPipeline(ink_phase=ink_phase, random_seed=(seed % (2**31 - 1)) or 1)
    return Image.fromarray(pipeline(np.asarray(receipt.image.convert("RGB"))))
