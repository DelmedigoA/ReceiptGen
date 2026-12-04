# Receipt and Camera Configuration Plan

Give each receipt generation call clear, grouped controls for document effects and camera effects. Keep clean document generation as the default, while making the approved tabletop treatment and camera level noise explicit options.

## In scope

- Put document noise, wrinkles, and rotation settings under one `NoiseConfig` accepted by receipt generation.
- Add a `CameraConfig` accepted by receipt generation. Put camera level noise inside it, separate from document noise.
- Keep the approved light wood tabletop as the only supported camera background for this change.
- Update the Python SDK, CLI, catalog API and UI, documentation, metadata, and tests to use the grouped settings.
- Let users open a cataloged layout preview at a larger size to inspect it closely.
- Keep document noise, rotation, wrinkles, camera treatment, and camera level noise off by default. Enabling camera treatment alone leaves its nested camera noise disabled.

## Design decisions

- Camera level noise stays off when `CameraConfig` is enabled; callers opt in to it separately.

## Design sketch

```python
ReceiptConfig(
    noise=NoiseConfig(
        enabled=True,
        rotation=RotationConfig(...),
        wrinkles=WrinkleConfig(...),
    ),
    camera=CameraConfig(
        enabled=True,
        noise=CameraNoiseConfig(...),
    ),
)
```

Document level effects belong to `NoiseConfig`; camera capture and camera level noise belong to `CameraConfig`. A single generation call receives both, so layouts share the same effect pipeline.

## Acceptance

- The basic SDK generator produces a clean, unrotated, unwrinkled document with camera treatment disabled.
- Enabling document noise can apply scanner noise, rotation, and wrinkles through the nested document settings.
- Camera settings can be enabled independently and accept a separate camera noise setting.
- The SDK, CLI, API, and catalog express the same behavior and defaults.
- Selecting a catalog layout opens a close view of its receipt preview.
- Regression tests verify deterministic seeds and independent document and camera noise controls.
