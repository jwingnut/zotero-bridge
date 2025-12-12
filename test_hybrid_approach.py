#!/usr/bin/env python3
"""Test the hybrid approach by importing and calling functions directly"""
import sys
sys.path.insert(0, 'C:\\Users\\jayw\\Projects\\zotero-bridge')

# Import the updated functions
from zotero_bridge import (
    get_item_by_zotero_api,
    format_scannable_cite_from_zotero_api,
    is_item_key
)

print("=" * 60)
print("Testing Hybrid Approach Functions")
print("=" * 60)

# Test 1: is_item_key detection
print("\n1. Testing item key detection:")
test_keys = [
    ("BQXYEY9E", True, "8-char uppercase item key"),
    ("VZ9JRQX6", True, "8-char uppercase item key"),
    ("3VKIV5BL", True, "8-char mixed item key"),
    ("hijmansVeryHighResolution2005", False, "Long camelCase citation key"),
    ("smithAnalysis2020", False, "Mixed case citation key"),
]

for key, expected, description in test_keys:
    result = is_item_key(key)
    status = "✅" if result == expected else "❌"
    print(f"  {status} '{key}' → {result} ({description})")

# Test 2: Get item by item key from Zotero API
print("\n2. Testing Zotero API item retrieval:")
test_item_keys = ["BQXYEY9E", "VZ9JRQX6"]

for item_key in test_item_keys:
    print(f"\n  Testing: {item_key}")
    item, err = get_item_by_zotero_api(item_key)

    if err:
        print(f"    ❌ Error: {err}")
    else:
        data = item.get('data', {})
        print(f"    ✅ Success!")
        print(f"       Title: {data.get('title', 'N/A')[:50]}...")
        print(f"       Date: {data.get('date', 'N/A')}")
        print(f"       Creators: {len(data.get('creators', []))} creator(s)")

        # Test 3: Format as scannable cite
        scannable = format_scannable_cite_from_zotero_api(item)
        print(f"       Scannable cite: {scannable}")

        # Verify format
        if scannable.startswith("{  | (") and "|  |  |zu:" in scannable:
            print(f"       ✅ Format correct!")
        else:
            print(f"       ❌ Format incorrect!")

print("\n" + "=" * 60)
print("All tests complete!")
print("=" * 60)
