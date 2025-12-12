#!/usr/bin/env python3
"""Test if BBT's item.export accepts item keys"""
import requests
import json

BBT_ENDPOINT = "http://localhost:23119/better-bibtex/json-rpc"

def test_item_export_by_key(item_key):
    """Test if item.export works with item keys"""
    print(f"\n{'='*60}")
    print(f"Testing item.export with item key: {item_key}")
    print('='*60)

    payload = {
        "jsonrpc": "2.0",
        "method": "item.export",
        "params": [[item_key], "csljson"],  # Export by item key to CSL-JSON
        "id": 1
    }

    try:
        print(f"Sending request to BBT...")
        resp = requests.post(BBT_ENDPOINT, json=payload, timeout=10)
        resp.raise_for_status()
        result = resp.json()

        if 'error' in result:
            print(f"❌ BBT Error: {result['error']}")
            return None

        if 'result' in result and result['result']:
            print(f"✅ Success! Got result:")
            # Parse the CSL-JSON result
            items = json.loads(result['result'])
            if items:
                item = items[0]
                print(f"   Title: {item.get('title', 'N/A')[:60]}...")
                print(f"   Item ID: {item.get('id', 'N/A')}")
                print(f"   Citekey: {item.get('citekey') or item.get('citation-key', 'N/A')}")
                return item
            else:
                print(f"❌ No items in result")
                return None
        else:
            print(f"❌ No result in response")
            return None

    except requests.exceptions.Timeout:
        print(f"❌ Request timed out")
        return None
    except Exception as e:
        print(f"❌ Error: {e}")
        return None

# Test with known item keys from Ubuntu's examples
print("Testing BBT item.export method with item keys")
print("\nItem keys from Ubuntu's examples:")
print("- BQXYEY9E (Hijmans et al., 2005)")
print("- EAZ6DMHC (unknown)")
print("- 3VKIV5BL (unknown)")
print("- VZ9JRQX6 (from our earlier test)")

# Test each one
test_keys = ["BQXYEY9E", "VZ9JRQX6", "EAZ6DMHC", "3VKIV5BL"]
successful = []

for key in test_keys:
    result = test_item_export_by_key(key)
    if result:
        successful.append(key)

print(f"\n{'='*60}")
print(f"Summary: {len(successful)}/{len(test_keys)} item keys successfully exported")
if successful:
    print(f"✅ item.export WORKS with item keys!")
    print(f"   Successful keys: {', '.join(successful)}")
else:
    print(f"❌ item.export does NOT work with item keys")
    print(f"   Will need alternative approach")
print('='*60)
