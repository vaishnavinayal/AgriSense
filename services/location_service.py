"""
AgriSense - Location Service
Indian state/district mapping with coordinates for weather integration.
"""
import os
import json

import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import config

_locations_data = None


def _load_locations():
    global _locations_data
    if _locations_data is not None:
        return _locations_data
    try:
        with open(config.LOCATIONS_FILE, 'r', encoding='utf-8') as f:
            _locations_data = json.load(f)
    except Exception:
        _locations_data = {"states": {}}
    return _locations_data


def get_states():
    """Get list of all Indian states."""
    data = _load_locations()
    return sorted(data.get('states', {}).keys())


def get_districts(state):
    """Get districts for a given state."""
    data = _load_locations()
    state_data = data.get('states', {}).get(state, {})
    districts = state_data.get('districts', {})
    return sorted(districts.keys())


def get_location_coords(state, district):
    """
    Get latitude/longitude for a state+district combination.

    Returns:
        dict with lat, lon or None if not found
    """
    data = _load_locations()
    state_data = data.get('states', {}).get(state, {})
    district_data = state_data.get('districts', {}).get(district)
    if district_data:
        return {
            'latitude': district_data.get('lat'),
            'longitude': district_data.get('lon'),
            'state': state,
            'district': district
        }
    return None
