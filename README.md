# Comma Connect GPS Extractor

- Download GPS route data from [Comma Connect](https://connect.comma.ai)
- Convert that data to GPX format

This tool allows you to export your comma.ai driving routes as GPX files that
can be imported into mapping applications like Google Earth, Strava, Garmin
Connect, and other GPS visualization tools.

## Features

- Download all routes from your comma.ai device
- Convert routes to standard GPX format
- Preserve timestamps, speed data, and track segments
- Batch process all routes at once

## Prerequisites

- Python 3.6+
- `requests` library: `pip install requests`
- A comma.ai account with routes in Comma Connect

## Authorization

You need to retrieve your JWT token from [here](https://jwt.comma.ai).

## Usage

### Download GPS Data

Download all routes from Comma Connect API.

```bash
./download_gps.py
```

Refer to script `--help`.

**Example output:**
```
Enter your JWT token: eyJ2eXburgerJKS1Q...

Found 2 devices:
  1. My Comma 3X (8C489F07CCD67)
  2. Work Car (a1b2c3d4e5f67890)

Select device number: 1

My Comma 3X

Fetching routes from https://api.commadotai.com/v1/devices/8C489F07CCD67/routes_segments...
Found 212 routes
Saved routes metadata to gps_data/routes.json

Downloading coordinates for 6784 segments across 212 routes...

Route 1/212: 8C489F07CCD67|0000053a--973454a81f
  Date: 2025-10-07T14:54:00
  Distance: 16.6 km (10.3 mi)
  Duration: 32 minutes
  Platform: RIVIAN_R1_GEN1
  Segments: 32
  Progress: 32/6784 segments

...

Complete! Downloaded 6784 segments to /Users/you/connect-gps-extractor/gps_data
```

### Generate GPX Files

Convert the downloaded data to GPX format:

```bash
./generate_gpx.py
```

Refer to script `--help`.

**Example output:**
```
Processing 212 routes...
Generated: gps_data/8C489F07CCD67_0000053c--randomasdf/8C489F07CCD67_0000053c--randomasdf.gpx
Generated: gps_data/8C489F07CCD67_0000053b--randomasdf/8C489F07CCD67_0000053b--randomasdf.gpx
Generated: gps_data/8C489F07CCD67_0000053a--randomasdf/8C489F07CCD67_0000053a--randomasdf.gpx
...

Done! GPX files saved to route subdirectories in gps_data/
```

## Output Format

### Directory Structure

```
connect-gps-extractor/
├── download_gps.py          # Download script
├── generate_gpx.py          # GPX generation script
└── gps_data/                # Downloaded GPS data
    ├── routes.json          # Route metadata
    └── 8C489F07CCD67_0000053c--randomasdf/
        ├── all_coords.json  # Coordinates for route
        └── 8C489F07CCD67_0000053c--randomasdf.gpx  # Generated GPX file
```

### GPX File Contents

Each GPX file contains:
- **Track segments**: One per comma.ai segment (typically ~60 seconds each)
- **Coordinates**: Latitude and longitude for each GPS point
- **Timestamps**: UTC time for each point
- **Speed data**: Stored in GPX extensions (m/s)
