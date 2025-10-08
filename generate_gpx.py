#!/usr/bin/env python3
"""
Generate GPX files from downloaded GPS route data.
"""

import argparse
import json
import os
from pathlib import Path
from datetime import datetime, timezone

def create_gpx(route_name, coords_data, route_info):
    """Create GPX XML content from coordinates data."""

    # GPX header
    gpx = ['<?xml version="1.0" encoding="UTF-8"?>']
    gpx.append('<gpx version="1.1" creator="connect-gps-extractor"')
    gpx.append('  xmlns="http://www.topografix.com/GPX/1/1"')
    gpx.append('  xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"')
    gpx.append('  xsi:schemaLocation="http://www.topografix.com/GPX/1/1 http://www.topografix.com/GPX/1/1/gpx.xsd">')

    # Metadata
    gpx.append(f'  <metadata>')
    gpx.append(f'    <name>{route_name}</name>')
    gpx.append(f'  </metadata>')

    # Track
    gpx.append('  <trk>')
    gpx.append(f'    <name>{route_name}</name>')

    # Get segment start times from route info
    segment_start_times = route_info.get('segment_start_times', [])

    # Process each segment
    for segment_data in coords_data:
        segment_num = segment_data.get('segment', 0)
        coords = segment_data.get('coords', [])

        if not coords:
            continue

        # Get base timestamp for this segment (in milliseconds)
        base_timestamp_ms = segment_start_times[segment_num] if segment_num < len(segment_start_times) else None

        gpx.append(f'    <trkseg>')

        for point in coords:
            lat = point.get('lat')
            lng = point.get('lng')

            if lat is None or lng is None:
                continue

            gpx.append(f'      <trkpt lat="{lat}" lon="{lng}">')

            # Add elevation if available
            if 'alt' in point:
                gpx.append(f'        <ele>{point["alt"]}</ele>')

            # Add time if available
            if 't' in point and base_timestamp_ms is not None:
                # 't' is relative seconds from segment start
                timestamp_ms = base_timestamp_ms + (point['t'] * 1000)
                timestamp = datetime.fromtimestamp(timestamp_ms / 1000, tz=timezone.utc)
                gpx.append(f'        <time>{timestamp.isoformat()}</time>')

            # Add speed as extension if available
            if 'speed' in point:
                gpx.append(f'        <extensions>')
                gpx.append(f'          <speed>{point["speed"]}</speed>')
                gpx.append(f'        </extensions>')

            gpx.append(f'      </trkpt>')

        gpx.append(f'    </trkseg>')

    gpx.append('  </trk>')
    gpx.append('</gpx>')

    return '\n'.join(gpx)

def main():
    """Process all routes and generate GPX files."""
    parser = argparse.ArgumentParser(
        description='Generate GPX files from downloaded GPS route data.',
        epilog='Run download_gps.py first to download route data from Comma Connect API.'
    )
    parser.add_argument(
        '--input',
        help='Input directory containing GPS data (default: gps_data)',
        default='gps_data'
    )

    args = parser.parse_args()

    gps_data_dir = Path(args.input)
    routes_file = gps_data_dir / 'routes.json'

    if not gps_data_dir.exists():
        print(f"Error: {gps_data_dir} directory not found")
        return

    if not routes_file.exists():
        print(f"Error: {routes_file} not found")
        return

    # Load routes metadata
    with open(routes_file, 'r') as f:
        routes_info = json.load(f)

    # Create a lookup dictionary by fullname
    routes_lookup = {}
    for route in routes_info:
        fullname = route.get('fullname', '')
        if fullname:
            dir_name = fullname.replace('|', '_')
            routes_lookup[dir_name] = route

    # Process each route directory
    route_dirs = [d for d in gps_data_dir.iterdir() if d.is_dir()]

    print(f"Processing {len(route_dirs)} routes...")

    for route_dir in sorted(route_dirs):
        coords_file = route_dir / 'all_coords.json'

        if not coords_file.exists():
            print(f"Skipping {route_dir.name}: no all_coords.json found")
            continue

        # Find route info
        route_info = routes_lookup.get(route_dir.name, {})

        try:
            # Read coordinates data
            with open(coords_file, 'r') as f:
                coords_data = json.load(f)

            # Generate GPX content
            gpx_content = create_gpx(route_dir.name, coords_data, route_info)

            # Write GPX file in the same directory as the route data
            output_file = route_dir / f"{route_dir.name}.gpx"
            with open(output_file, 'w') as f:
                f.write(gpx_content)

            print(f"Generated: {output_file}")

        except Exception as e:
            print(f"Error processing {route_dir.name}: {e}")

    print(f"\nDone! GPX files saved to route subdirectories in {gps_data_dir}/")

if __name__ == '__main__':
    main()
