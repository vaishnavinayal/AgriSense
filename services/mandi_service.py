"""
AgriSense - Mandi Price Intelligence Service
Provides agricultural market price data from sample historical dataset.
NO LLM APIs. All data processing is deterministic.
"""
import os
import csv
from datetime import datetime, timedelta
from collections import defaultdict

import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import config


def _load_mandi_data():
    """Load mandi price data from CSV file."""
    data = []
    if not os.path.exists(config.MANDI_DATA_FILE):
        return data
    try:
        with open(config.MANDI_DATA_FILE, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                row['min_price'] = float(row.get('min_price', 0))
                row['max_price'] = float(row.get('max_price', 0))
                row['modal_price'] = float(row.get('modal_price', 0))
                data.append(row)
    except Exception as e:
        print(f"Error loading mandi data: {e}")
    return data


_mandi_data = None
_mandi_mtime = None

def _get_data():
    global _mandi_data, _mandi_mtime
    try:
        mtime = os.path.getmtime(config.MANDI_DATA_FILE)
        if _mandi_data is not None and _mandi_mtime == mtime:
            return _mandi_data
        _mandi_data = _load_mandi_data()
        _mandi_mtime = mtime
    except OSError:
        if _mandi_data is None:
            _mandi_data = _load_mandi_data()
    return _mandi_data


def get_states():
    """Get list of available states."""
    data = _get_data()
    states = sorted(set(row['state'] for row in data if row.get('state')))
    return states


def get_districts(state):
    """Get districts for a given state."""
    data = _get_data()
    districts = sorted(set(row['district'] for row in data
                           if row.get('state') == state and row.get('district')))
    return districts


def get_commodities():
    """Get list of available commodities."""
    data = _get_data()
    commodities = sorted(set(row['commodity'] for row in data if row.get('commodity')))
    return commodities


def get_mandi_prices(state=None, district=None, commodity=None, limit=50):
    """
    Get mandi prices with optional filters.

    Returns:
        dict with prices list, stats, and metadata
    """
    data = _get_data()
    filtered = data

    if state:
        filtered = [r for r in filtered if r.get('state') == state]
    if district:
        filtered = [r for r in filtered if r.get('district') == district]
    if commodity:
        filtered = [r for r in filtered if r.get('commodity') == commodity]

    # Sort by date descending
    filtered.sort(key=lambda x: x.get('date', ''), reverse=True)
    filtered = filtered[:limit]

    # Compute stats
    if filtered:
        modal_prices = [r['modal_price'] for r in filtered]
        stats = {
            'count': len(filtered),
            'avg_price': round(sum(modal_prices) / len(modal_prices), 2),
            'min_price': min(r['min_price'] for r in filtered),
            'max_price': max(r['max_price'] for r in filtered),
            'date_range': {
                'from': min(r.get('date', '') for r in filtered),
                'to': max(r.get('date', '') for r in filtered)
            }
        }
    else:
        stats = {'count': 0, 'avg_price': 0, 'min_price': 0, 'max_price': 0}

    return {
        'success': True,
        'prices': filtered,
        'stats': stats,
        'is_sample_data': True,
        'data_source': 'Sample historical data for demonstration',
        'disclaimer': 'This is sample historical data for demonstration purposes. It does not represent real-time market prices. For live prices, visit agmarknet.gov.in',
        'last_updated': '2024-10-15',
        'unit': '₹/Quintal'
    }


def get_price_trend(state=None, commodity=None, days=90):
    """
    Get price trend data for charting.

    Returns:
        dict with dates and average prices for trend visualization
    """
    data = _get_data()
    filtered = data

    if state:
        filtered = [r for r in filtered if r.get('state') == state]
    if commodity:
        filtered = [r for r in filtered if r.get('commodity') == commodity]

    # Group by date
    by_date = defaultdict(list)
    for r in filtered:
        date = r.get('date', '')
        if date:
            by_date[date].append(r['modal_price'])

    # Compute daily averages
    trend = []
    for date in sorted(by_date.keys()):
        prices = by_date[date]
        trend.append({
            'date': date,
            'avg_price': round(sum(prices) / len(prices), 2),
            'count': len(prices)
        })

    # Limit to requested days
    trend = trend[-days:] if len(trend) > days else trend

    return {
        'success': True,
        'trend': trend,
        'commodity': commodity,
        'state': state,
        'is_sample_data': True,
        'data_source': 'Sample historical data for demonstration'
    }
