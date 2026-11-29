# Spec Delta

## Purpose

Defines the local HTTP contract that lets the browser submit artwork, retrieve generated files, and understand failures.

## ADDED Requirements

### Requirement: Vectorize endpoint

The system SHALL expose a multipart POST endpoint that accepts artwork and processing options and returns artifact URLs with metadata.

#### Scenario: Successful processing

- **WHEN** a valid image and valid options are posted
- **THEN** the response contains an SVG URL, a PNG URL, pixel dimensions, and a path count

#### Scenario: Missing image

- **WHEN** a request contains no image file
- **THEN** the system returns a client error identifying the missing file field

#### Scenario: Invalid option value

- **WHEN** an option such as tolerance or print size is outside its allowed range
- **THEN** the system returns a client error naming the invalid field

### Requirement: Artifact retrieval

The system SHALL serve each generated artifact at its returned URL and isolate artifacts belonging to different requests.

#### Scenario: Retrieve SVG

- **WHEN** the returned SVG URL is requested
- **THEN** the system returns an SVG document

#### Scenario: Retrieve PNG

- **WHEN** the returned PNG URL is requested
- **THEN** the system returns a PNG image

#### Scenario: Unknown artifact

- **WHEN** a URL with an unknown request identifier is requested
- **THEN** the system returns a not-found response

### Requirement: Artifact lifecycle

The system SHALL remove temporary artifacts after a time-to-live and on server startup, and SHALL NOT keep returning URLs for removed artifacts.

#### Scenario: Expired artifact

- **WHEN** an artifact older than the configured time-to-live is requested
- **THEN** the system returns a not-found response

#### Scenario: Startup cleanup

- **WHEN** the server starts
- **THEN** output directories left over from a previous run are removed
