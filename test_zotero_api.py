#!/usr/bin/env python3
"""Test Zotero's local API for item key lookups"""
import requests
import json

def test_zotero_local_api(item_key, lib_id="0"):
    """Test Zotero's local API endpoint"""
    print(f"\n{'='*60}")
    print(f"Testing Zotero API with item key: {item_key}")
    print('='*60)

    # Try different URL patterns
    urls_to_test = [
        f"http://localhost:23119/api/users/{lib_id}/items/{item_key}",
        f"http://localhost:23119/api/items/{item_key}",
        f"http://localhost:23119/better-bibtex/cayw?format=json&select={item_key}",
    ]

    for url in urls_to_test:
        print(f"\nTrying: {url}")
        try:
            resp = requests.get(url, timeout=5)
            print(f"   Status: {resp.status_code}")

            if resp.status_code == 200:
                try:
                    data = resp.json()
                    print(f"   ✅ Success! Got JSON response")
                    print(f"   Keys in response: {list(data.keys())[:5]}")
                    if 'title' in data:
                        print(f"   Title: {data.get('title', 'N/A')[:60]}...")
                    return url, data
                except:
                    print(f"   Response text: {resp.text[:200]}...")
            else:
                print(f"   ❌ Failed: {resp.text[:100]}")
        except requests.exceptions.ConnectionError:
            print(f"   ❌ Connection refused")
        except requests.exceptions.Timeout:
            print(f"   ❌ Timeout")
        except Exception as e:
            print(f"   ❌ Error: {e}")

    return None, None

# Test with known item keys
print("Testing Zotero Local API")
print("\nChecking if Zotero Connector is running on port 23119...")

test_keys = ["BQXYEY9E", "VZ9JRQX6"]
successful = []

for key in test_keys:
    url, data = test_zotero_local_api(key)
    if url and data:
        successful.append((key, url))

print(f"\n{'='*60}")
if successful:
    print(f"✅ Found working API endpoint!")
    for key, url in successful:
        print(f"   {key}: {url}")
else:
    print(f"❌ No working API endpoints found")
    print(f"\nPossible reasons:")
    print(f"1. Zotero Connector not running/installed")
    print(f"2. Different port or URL pattern needed")
    print(f"3. API requires authentication")
    print(f"\nWill need to use search+filter approach instead")
print('='*60)
