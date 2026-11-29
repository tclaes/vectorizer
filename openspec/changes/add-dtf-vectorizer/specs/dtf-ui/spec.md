# Spec Delta

## Purpose

Describes the minimal browser page that lets a user upload artwork, tune a few options, preview results, and download print-ready files.

## ADDED Requirements

### Requirement: Artwork upload

The system SHALL let a user pick or drop a PNG or JPEG file and show the selected file name before processing.

#### Scenario: File picker selection

- **WHEN** the user chooses a PNG or JPEG with the file picker
- **THEN** the file name is displayed and processing becomes available

#### Scenario: Drag and drop selection

- **WHEN** the user drops a PNG or JPEG onto the page
- **THEN** the file name is displayed and processing becomes available

#### Scenario: Unsupported file selection

- **WHEN** the user selects a file of another type
- **THEN** an inline error is shown and processing is not started

### Requirement: Processing controls

The system SHALL offer a print-size preset defaulting to 12×12 inches, a background tolerance control, and a color detail control.

#### Scenario: Default controls

- **WHEN** the page is first loaded
- **THEN** the size preset reads 12×12 inches and the tolerance and color detail controls show documented defaults

#### Scenario: Changed controls

- **WHEN** the user changes tolerance or color detail and processes again
- **THEN** the new values are used for that run

#### Scenario: Custom print size

- **WHEN** the user selects a custom size
- **THEN** width and height inputs appear and determine the output canvas

### Requirement: Result preview and downloads

The system SHALL display previews of both results and provide separate download actions for the SVG and PNG.

#### Scenario: Successful preview

- **WHEN** processing succeeds
- **THEN** previews of the SVG and the PNG are displayed

#### Scenario: Downloads

- **WHEN** the user activates the SVG and PNG download actions
- **THEN** files with `.svg` and `.png` extensions are downloaded

#### Scenario: Failed processing

- **WHEN** processing fails
- **THEN** an error message is shown and no stale results are presented as current

### Requirement: Local-only privacy

The system SHALL process images only on the local machine and SHALL NOT contact external domains.

#### Scenario: Local network traffic only

- **WHEN** the page is loaded and a job is processed
- **THEN** browser network requests target only the local server

#### Scenario: No third-party upload

- **WHEN** an image is selected and processed
- **THEN** image data is sent only to the local API
