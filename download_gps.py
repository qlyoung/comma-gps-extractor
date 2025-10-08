#!/usr/bin/env python3
"""
Download GPS coordinates from Comma Connect API.
"""

import argparse
import requests
import json
import time
import os
import sys
import signal
from datetime import datetime
from pathlib import Path


def get_current_time_millis():
    """Get current Unix timestamp in milliseconds."""
    return int(time.time() * 1000)


def fetch_devices(jwt):
    """Fetch all devices for the authenticated user."""
    url = "https://api.commadotai.com/v1/me/devices/"
    headers = {
        "Authorization": f"JWT {jwt}"
    }

    response = requests.get(url, headers=headers)
    response.raise_for_status()
    return response.json()


def select_device(jwt):
    """Fetch devices and let user select one if multiple exist."""
    devices = fetch_devices(jwt)

    if not devices:
        print("Error: No devices found for this account")
        return None, None

    if len(devices) == 1:
        device = devices[0]
        return device['dongle_id'], device.get('alias', 'Unknown Device')

    # Multiple devices - prompt user to select
    print(f"\nFound {len(devices)} devices:")
    for idx, device in enumerate(devices, 1):
        alias = device.get('alias', 'Unknown')
        dongle_id = device.get('dongle_id', 'Unknown ID')
        print(f"  {idx}. {alias} ({dongle_id})")

    while True:
        try:
            choice = input("\nSelect device number: ").strip()
            device_idx = int(choice) - 1
            if 0 <= device_idx < len(devices):
                device = devices[device_idx]
                return device['dongle_id'], device.get('alias', 'Unknown Device')
            else:
                print("Invalid selection. Please try again.")
        except (ValueError, KeyboardInterrupt):
            print("\nError: Invalid input")
            return None, None


def fetch_routes(jwt, dongle_id):
    """Fetch all routes for a given dongle ID."""
    now_millis = get_current_time_millis()
    url = f"https://api.commadotai.com/v1/devices/{dongle_id}/routes_segments"
    params = {
        "end": now_millis,
        "start": 0
    }
    headers = {
        "Authorization": f"JWT {jwt}"
    }

    print(f"Fetching routes from {url}...")
    response = requests.get(url, params=params, headers=headers)
    response.raise_for_status()

    routes = response.json()
    print(f"Found {len(routes)} routes")
    return routes


def download_segment_coords(route_url, segment_number, output_dir):
    """
    Download coordinates for a specific segment.

    According to how-to-get.txt:
    If route URL is: https://.../.../route_name
    Then segment 0 coords are: https://.../.../route_name/0/coords.json
    """
    coords_url = f"{route_url}/{segment_number}/coords.json"

    try:
        response = requests.get(coords_url, timeout=30)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"  Warning: Failed to download segment {segment_number}: {e}")
        return None


def main():
    parser = argparse.ArgumentParser(
        description='Download GPS coordinates from Comma Connect API.',
        epilog='You can find your JWT token by logging into connect.comma.ai and inspecting browser cookies or API requests.'
    )
    parser.add_argument(
        '--jwt',
        help='JWT authentication token (will prompt if not provided)',
        default=None
    )
    parser.add_argument(
        '--output',
        help='Output directory for GPS data (default: gps_data)',
        default='gps_data'
    )

    args = parser.parse_args()

    # Get JWT token
    if args.jwt:
        jwt = args.jwt
    else:
        jwt = input("Enter your JWT token: ").strip()

    if not jwt:
        print("Error: JWT token is required")
        return

    # Fetch and select device
    try:
        dongle_id, device_name = select_device(jwt)
        if not dongle_id:
            return
    except requests.exceptions.RequestException as e:
        print(f"Error fetching devices: {e}")
        return

    # Print device name in bold green
    print(f"\n\033[1;32m{device_name}\033[0m\n")

    # Create output directory
    output_dir = Path(args.output)
    output_dir.mkdir(exist_ok=True)

    # Fetch all routes
    try:
        routes = fetch_routes(jwt, dongle_id)
    except requests.exceptions.RequestException as e:
        print(f"Error fetching routes: {e}")
        return

    # Save routes metadata
    routes_file = output_dir / "routes.json"
    with open(routes_file, 'w') as f:
        json.dump(routes, f, indent=2)
    print(f"Saved routes metadata to {routes_file}")

    # Download coordinates for each route and segment
    total_segments = sum(len(route.get('segment_numbers', [])) for route in routes)
    processed = 0

    print(f"\nDownloading coordinates for {total_segments} segments across {len(routes)} routes...")

    for route_idx, route in enumerate(routes, 1):
        route_url = route.get('url')
        segment_numbers = route.get('segment_numbers', [])
        fullname = route.get('fullname', f'route_{route_idx}')

        if not route_url or not segment_numbers:
            print(f"Skipping route {route_idx}: missing URL or segment numbers")
            continue

        # Extract route details
        start_time = route.get('start_time', 'Unknown')
        distance_km = route.get('distance', 0)
        distance_miles = distance_km * 0.621371 if distance_km else 0
        duration_secs = (route.get('end_time_utc_millis', 0) - route.get('start_time_utc_millis', 0)) / 1000
        duration_mins = int(duration_secs / 60) if duration_secs else 0
        platform = route.get('platform', 'Unknown')

        print(f"\nRoute {route_idx}/{len(routes)}: {fullname}")
        print(f"  Date: {start_time}")
        print(f"  Distance: {distance_km:.1f} km ({distance_miles:.1f} mi)")
        print(f"  Duration: {duration_mins} minutes")
        print(f"  Platform: {platform}")
        print(f"  Segments: {len(segment_numbers)}")

        # Create directory for this route
        route_dir = output_dir / fullname.replace('|', '_')
        route_dir.mkdir(exist_ok=True)

        # Download each segment
        route_coords = []
        for seg_num in segment_numbers:
            coords = download_segment_coords(route_url, seg_num, route_dir)
            if coords:
                route_coords.append({
                    'segment': seg_num,
                    'coords': coords
                })
            processed += 1
            print(f"  Progress: {processed}/{total_segments} segments", end='\r')

        # Save all coordinates for this route
        if route_coords:
            coords_file = route_dir / "all_coords.json"
            with open(coords_file, 'w') as f:
                json.dump(route_coords, f, indent=2)

    print(f"\n\nComplete! Downloaded {processed} segments to {output_dir.absolute()}")


if __name__ == "__main__":
    main()
