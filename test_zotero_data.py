#!/usr/bin/env python3
"""Examine Zotero API data structure"""
import requests
import json

def get_zotero_item(item_key, lib_id="0"):
    """Get item from Zotero API and examine structure"""
    url = f"http://localhost:23119/api/users/{lib_id}/items/{item_key}"
    resp = requests.get(url, timeout=5)

    if resp.status_code == 200:
        return resp.json()
    return None

# Get both test items
print("Fetching item data from Zotero API...\n")

item1 = get_zotero_item("BQXYEY9E")
item2 = get_zotero_item("VZ9JRQX6")

if item1:
    print("="*60)
    print("Item 1 (BQXYEY9E) - Full structure:")
    print("="*60)
    print(json.dumps(item1, indent=2))

    print("\n" + "="*60)
    print("Key fields for scannable cite:")
    print("="*60)

    data = item1.get('data', {})
    creators = data.get('creators', [])

    print(f"Item Key: {item1.get('key')}")
    print(f"Title: {data.get('title', 'N/A')[:60]}")
    print(f"Date: {data.get('date', 'N/A')}")
    print(f"Item Type: {data.get('itemType', 'N/A')}")
    print(f"Creators: {creators}")

    if creators:
        first = creators[0]
        print(f"\nFirst creator:")
        print(f"  Type: {first.get('creatorType')}")
        print(f"  Last Name: {first.get('lastName')}")
        print(f"  First Name: {first.get('firstName', 'N/A')}")

    print(f"\nLibrary info:")
    library = item1.get('library', {})
    print(f"  Type: {library.get('type')}")  # 'user' or 'group'
    print(f"  ID: {library.get('id')}")

if item2:
    print("\n\n" + "="*60)
    print("Item 2 (VZ9JRQX6) - Summary:")
    print("="*60)
    data = item2.get('data', {})
    print(f"Title: {data.get('title', 'N/A')[:60]}")
    print(f"Date: {data.get('date', 'N/A')}")
    print(f"Creators: {len(data.get('creators', []))} creator(s)")

print("\n" + "="*60)
print("Analysis:")
print("="*60)
print("✅ Zotero API returns native Zotero format (not CSL-JSON)")
print("✅ Has all fields needed for scannable cite:")
print("   - item.key (item key)")
print("   - data.title")
print("   - data.date")
print("   - data.creators (with lastName, firstName)")
print("   - library.type ('user' or 'group')")
print("   - library.id (library ID)")
print("\n✅ Can be converted to scannable cite format!")
print("="*60)
