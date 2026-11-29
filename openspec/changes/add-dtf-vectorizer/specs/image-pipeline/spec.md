# Spec Delta

## Purpose

Transforms uploaded artwork into the two artifacts needed for DTF printing: a faithful transparent print image and an editable vector approximation.

## ADDED Requirements

### Requirement: Input artwork validation

The system SHALL accept PNG and JPEG uploads up to 20 MB with at most 4000 pixels on either side, and SHALL reject other inputs with an actionable message.

#### Scenario: Supported image accepted

- **WHEN** a PNG or JPEG within both limits is submitted
- **THEN** the system decodes it and continues processing

#### Scenario: Unsupported format rejected

- **WHEN** a file that is not PNG or JPEG is submitted
- **THEN** the system reports an error naming the accepted formats

#### Scenario: Oversized file rejected

- **WHEN** a file larger than 20 MB is submitted
- **THEN** the system reports an error stating the file size limit

#### Scenario: Oversized dimensions rejected

- **WHEN** an image wider or taller than 4000 pixels is submitted
- **THEN** the system reports an error stating the dimension limit

### Requirement: Flat-art background cutout

The system SHALL convert all pixels matching the near-uniform background color into transparency, including pockets enclosed by the artwork, while preserving the subject, using a configurable tolerance.

#### Scenario: White background removed

- **WHEN** flat art on a white background is processed with the default tolerance
- **THEN** the background is transparent and the subject remains opaque

#### Scenario: Colored uniform background removed

- **WHEN** flat art on a solid non-white background is processed
- **THEN** all background-colored regions become transparent

#### Scenario: Enclosed background removed

- **WHEN** the artwork encloses a pocket of the background color that does not touch the image border
- **THEN** that pocket becomes transparent

#### Scenario: Existing transparency preserved

- **WHEN** an input already contains transparent regions
- **THEN** those regions remain transparent in both outputs

### Requirement: Clean cutout edges

The system SHALL feather the alpha at the boundary between subject and background and SHALL remove the background contribution from partially transparent edge pixels so no opaque halo remains.

#### Scenario: Anti-aliased edge has no halo

- **WHEN** the source has anti-aliased pixels blending the subject into the background
- **THEN** those pixels have partial alpha and no fully opaque pixel retains a near-background color from the blend

#### Scenario: Subject interior stays opaque

- **WHEN** a pixel is well inside the subject
- **THEN** its alpha remains fully opaque

### Requirement: Print canvas fitting

The system SHALL fit artwork into the selected print size at 300 DPI, preserving aspect ratio and centering the artwork with transparent padding.

#### Scenario: Default canvas

- **WHEN** no print size is specified
- **THEN** the canvas is 30×30 cm, equivalent to 3543×3543 pixels at 300 DPI

#### Scenario: Non-square source artwork

- **WHEN** wide or tall artwork is processed with a square canvas
- **THEN** it is scaled to fit, centered, and surrounded by transparent padding

#### Scenario: Custom print size

- **WHEN** a custom size in centimeters is specified
- **THEN** the canvas pixel dimensions equal the centimeter values multiplied by 300 ÷ 2.54

### Requirement: Print PNG export

The system SHALL export an RGBA PNG with a transparent background and embedded 300 DPI resolution metadata.

#### Scenario: Print PNG metadata

- **WHEN** the print PNG is downloaded
- **THEN** it contains an alpha channel and reports 300 DPI in its metadata

#### Scenario: Transparent pixels preserved

- **WHEN** cutout artwork is exported
- **THEN** fully transparent background pixels remain fully transparent in the PNG

### Requirement: Vector SVG export

The system SHALL export a layered SVG whose colored paths approximate the cutout artwork and whose path count respects a configurable cap.

#### Scenario: Valid SVG produced

- **WHEN** vector export completes
- **THEN** the result is parseable SVG containing at least one colored path

#### Scenario: Colors preserved

- **WHEN** the source artwork contains multiple distinct colors
- **THEN** the SVG contains paths filled with those colors

#### Scenario: Path cap enforced

- **WHEN** tracing would produce more paths than the configured maximum
- **THEN** the system simplifies the trace until the path count is within the maximum

#### Scenario: Transparent SVG background

- **WHEN** the SVG is rendered
- **THEN** the background is transparent rather than filled white
