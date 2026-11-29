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

The system SHALL convert all pixels matching the near-uniform background color into transparency, including pockets enclosed by the artwork, while preserving the subject, using a configurable tolerance. The system SHALL also remove near-background pixels connected to the image border and tiny neutral dark specks that remain as background residue, without removing larger deliberate dark artwork.

#### Scenario: White background removed

- **WHEN** flat art on a white background is processed with the default tolerance
- **THEN** the background is transparent and the subject remains opaque

#### Scenario: Colored uniform background removed

- **WHEN** flat art on a solid non-white background is processed
- **THEN** all background-colored regions become transparent

#### Scenario: Enclosed background removed

- **WHEN** the artwork encloses a pocket of the background color that does not touch the image border
- **THEN** that pocket becomes transparent

#### Scenario: Border-connected dark residue removed

- **WHEN** pixels close to the sampled background color remain connected to the image border
- **THEN** those pixels become transparent

#### Scenario: Tiny dark residue removed

- **WHEN** a small neutral dark speck is left behind inside the artwork
- **THEN** that speck becomes transparent while a larger deliberate dark shape stays opaque

#### Scenario: Existing transparency preserved

- **WHEN** an input already contains transparent regions
- **THEN** those regions remain transparent in both outputs

### Requirement: Clean cutout edges

The system SHALL recover edge coverage by comparing each pixel against a palette of sampled subject colors and the background, so anti-aliased pixels receive partial alpha instead of opaque gray lines. The system SHALL NOT modify the RGB channels of visible pixels.

#### Scenario: Anti-aliased edge has no halo

- **WHEN** the source has anti-aliased pixels blending the subject into the background
- **THEN** those pixels have partial alpha and no fully opaque pixel retains a near-background color from the blend

#### Scenario: White letters on dark artwork have no gray outline

- **WHEN** white lettering on a dark background is anti-aliased into gray edge pixels
- **THEN** those pixels keep their original RGB but receive partial alpha, and semi-transparent neutral gray pixels are dropped so no thin gray line remains

#### Scenario: Subject interior stays opaque

- **WHEN** a pixel is well inside the subject
- **THEN** its alpha remains fully opaque

### Requirement: Print canvas fitting

The system SHALL use the source pixel dimensions by default and SHALL embed 300 DPI metadata. When an explicit print size is selected, the system SHALL fit the artwork into that size at 300 DPI, preserving aspect ratio and centering it with transparent padding.

#### Scenario: Default canvas

- **WHEN** no print size is specified
- **THEN** the canvas keeps the source pixel dimensions and reports 300 DPI

#### Scenario: Explicit print size

- **WHEN** 30×30 cm is selected
- **THEN** the canvas is 3543×3543 pixels at 300 DPI

#### Scenario: Non-square source artwork

- **WHEN** wide or tall artwork is processed with a square canvas
- **THEN** it is scaled to fit, centered, and surrounded by transparent padding

#### Scenario: Transparent edges have no dark fringe

- **WHEN** cutout artwork with transparent black background pixels is scaled to the print canvas
- **THEN** no visible near-black pixels are introduced along the edges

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

#### Scenario: Original colors preserved

- **WHEN** a pixel remains visible after background removal
- **THEN** its PNG RGB values equal the source RGB values exactly

### Requirement: CMYK print PDF

The system SHALL generate a `DeviceCMYK` PDF by default, at the same pixel dimensions as the PNG, for print workflows that do not accept RGB. The PDF SHALL be flattened onto white because CMYK PDF images cannot carry alpha. Selecting RGB color mode SHALL skip the PDF.

#### Scenario: CMYK PDF generated

- **WHEN** vectorization runs with default options
- **THEN** the response includes a PDF URL and the PDF uses the `DeviceCMYK` color space

#### Scenario: Transparent artwork in PDF

- **WHEN** the cutout contains transparent regions
- **THEN** the PDF composites those regions onto white while the PNG keeps them transparent

#### Scenario: RGB mode skips PDF

- **WHEN** `color_mode=rgb` is submitted
- **THEN** the response contains no PDF URL

### Requirement: Vector SVG export

The system SHALL export a layered SVG whose colored paths follow the cutout artwork closely, use at most a configurable number of colors (256 by default), exclude paths filled with the removed background color, and respect a configurable path cap (10000 by default).

#### Scenario: Valid SVG produced

- **WHEN** vector export completes
- **THEN** the result is parseable SVG containing at least one colored path

#### Scenario: Colors preserved

- **WHEN** the source artwork contains multiple distinct colors
- **THEN** the SVG contains paths filled with those colors

#### Scenario: High color fidelity by default

- **WHEN** vector export runs with the default settings
- **THEN** the SVG uses as many distinct fill colors as the trace needs, up to 256

#### Scenario: Color palette capped on request

- **WHEN** vector export runs with `max_colors=16`
- **THEN** the SVG uses no more than 16 distinct fill colors

#### Scenario: Background-colored paths excluded

- **WHEN** tracing would produce a path filled with the removed background color
- **THEN** that path is omitted from the SVG

#### Scenario: Path cap enforced

- **WHEN** tracing would produce more paths than the configured maximum
- **THEN** the system simplifies the trace until the path count is within the maximum

#### Scenario: Transparent SVG background

- **WHEN** the SVG is rendered
- **THEN** the background is transparent rather than filled white
