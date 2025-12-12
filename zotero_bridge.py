# zotero_bridge.py
from flask import Flask, jsonify, request
import requests
import json
import re
import logging

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BBT_ENDPOINT = "http://localhost:23119/better-bibtex/json-rpc"

def bbt_call(method, params=None):
    """Make a JSON-RPC call to Better BibTeX"""
    payload = {
        "jsonrpc": "2.0",
        "method": method,
        "params": params if params is not None else {},
        "id": 1
    }
    try:
        resp = requests.post(BBT_ENDPOINT, json=payload, timeout=30)
        resp.raise_for_status()
        result = resp.json()
        if 'error' in result:
            logger.error(f"BBT error: {result['error']}")
            return None, result['error']
        return result.get('result'), None
    except requests.exceptions.ConnectionError:
        return None, {"message": "Cannot connect to Zotero. Is it running?"}
    except requests.exceptions.Timeout:
        return None, {"message": "Zotero request timed out"}
    except Exception as e:
        return None, {"message": str(e)}

def get_item_by_citekey(citekey):
    """Get item data by citation key using BBT search"""
    # Search for the specific citekey
    results, err = bbt_call("item.search", {"terms": citekey})
    if err:
        return None, err

    # Find exact match
    for item in (results or []):
        if item.get('citekey') == citekey or item.get('citation-key') == citekey:
            return item, None

    return None, {"message": f"No item found with citekey: {citekey}"}

def format_scannable_cite(item, csl_format=True):
    """Format item as ODF scannable cite - EXACT format verified from working ODT files

    This follows the exact Scannable Cite format used by the Zotero ODF Scan plugin.
    Format: {  | (Author, Year) |  |  |zu:LIBID:ITEMKEY}

    Note the exact spacing:
    - Opening: {  | (two spaces after brace)
    - Separators: |  |  | (pipe + two spaces, repeated)

    Args:
        item: Item data (CSL-JSON or Zotero format)
        csl_format: If True, expects CSL-JSON format from BBT
    """
    if csl_format:
        # CSL-JSON format from BBT
        authors = item.get('author', [])
        if authors:
            first_author = authors[0].get('family', 'Unknown')
            if len(authors) > 2:
                # 3+ authors: "Author et al." (NO comma before et al.)
                author_str = f"{first_author} et al."
            elif len(authors) == 2:
                # 2 authors: "Author1 and Author2" (use "and" not "&")
                second_author = authors[1].get('family', '')
                author_str = f"{first_author} and {second_author}"
            else:
                # 1 author: just the name
                author_str = first_author
        else:
            author_str = 'Unknown'

        issued = item.get('issued', {})
        date_parts = issued.get('date-parts', [[]])
        year = str(date_parts[0][0]) if date_parts and date_parts[0] else 'n.d.'

        # Extract item key and library info from 'id' field
        # id format: "http://zotero.org/users/2217144/items/BQXYEY9E"
        #            "http://zotero.org/users/local/items/ABC123"
        #            "http://zotero.org/groups/12345/items/XYZ789"
        item_id = item.get('id', '')

        # Parse the URI to extract library type, ID, and item key
        uri_match = re.match(r'http://zotero\.org/(users|groups)/([^/]+)/items/(.+)', item_id)

        if uri_match:
            entity_type = uri_match.group(1)  # 'users' or 'groups'
            lib_id = uri_match.group(2)       # '2217144', 'local', or group ID
            item_key = uri_match.group(3)     # 'BQXYEY9E'

            if entity_type == 'users':
                prefix = 'zu'
                if lib_id == 'local':
                    lib_id = '0'
            else:  # groups
                prefix = 'zg'
        else:
            # Fallback if ID format is unexpected
            prefix = 'zu'
            lib_id = '0'
            item_key = item_id.split('/')[-1] if item_id else 'UNKNOWN'

        # Build scannable cite in EXACT ODF Scan format
        # Format: {  | (Author, Year) |  |  |zu:lib:key}
        # Note: TWO spaces after { and after each |
        return f"{{  | ({author_str}, {year}) |  |  |{prefix}:{lib_id}:{item_key}}}"

    else:
        # Original Zotero format (legacy support)
        creators = item.get('creators', [])
        if creators:
            first = creators[0]
            author = first.get('lastName') or first.get('name', 'Unknown')
        else:
            author = 'Unknown'

        date = item.get('date', '')
        match = re.search(r'\d{4}', str(date))
        year = match.group() if match else 'n.d.'

        # Try to parse key from item if available
        key = item.get('key', 'UNKNOWN')

        # Use exact format
        return f"{{  | ({author}, {year}) |  |  |zu:0:{key}}}"

@app.route('/health', methods=['GET'])
def health_check():
    """Check if Zotero and BBT are accessible"""
    result, err = bbt_call("item.search", {"terms": "test"})
    if err:
        return jsonify({"status": "error", "zotero": False, "error": err}), 503
    return jsonify({"status": "ok", "zotero": True})

@app.route('/search', methods=['GET'])
def search_items():
    """Search library and return items with scannable cites"""
    query = request.args.get('q', '')
    if not query:
        return jsonify({"error": "Missing query parameter 'q'"}), 400

    logger.info(f"Searching for: {query}")

    # Use BBT's item.search - returns CSL-JSON format
    results, err = bbt_call("item.search", {"terms": query})
    if err:
        return jsonify({"error": err}), 500

    items = []
    for item in (results or []):
        # Extract item key from ID URL
        item_id = item.get('id', '')
        key = item_id.split('/')[-1] if item_id else ''

        # Get year from issued date
        issued = item.get('issued', {})
        date_parts = issued.get('date-parts', [[]])
        year = str(date_parts[0][0]) if date_parts and date_parts[0] else None

        # Convert CSL-JSON author format to simplified creators format
        authors = item.get('author', [])
        creators = []
        for author in authors:
            creator = {}
            if 'family' in author:
                creator['lastName'] = author['family']
            if 'given' in author:
                creator['firstName'] = author['given']
            if creator:
                creators.append(creator)

        items.append({
            'key': key,
            'citekey': item.get('citekey') or item.get('citation-key'),
            'title': item.get('title', ''),
            'abstract': item.get('abstract', ''),
            'creators': creators,
            'date': year,
            'itemType': item.get('type'),
            'scannable': format_scannable_cite(item, csl_format=True)
        })

    logger.info(f"Found {len(items)} items")
    return jsonify(items)

@app.route('/cite/<citekey>', methods=['GET'])
def get_scannable_cite(citekey):
    """Get scannable cite for a specific citation key"""
    logger.info(f"Getting scannable cite for: {citekey}")

    item, err = get_item_by_citekey(citekey)
    if err:
        return jsonify({"error": err}), 404 if "not found" in str(err).lower() else 500

    scannable = format_scannable_cite(item, csl_format=True)
    return jsonify({"citekey": citekey, "scannable": scannable})

@app.route('/cite/batch', methods=['POST'])
def get_scannable_cites_batch():
    """Get scannable cites for multiple citation keys"""
    data = request.json
    if not data:
        return jsonify({"error": "Missing JSON body"}), 400

    citekeys = data.get('citekeys', [])
    if not citekeys:
        return jsonify({"error": "Missing 'citekeys' array"}), 400

    logger.info(f"Getting scannable cites for {len(citekeys)} items")

    cites = []
    for citekey in citekeys:
        item, err = get_item_by_citekey(citekey)
        if err:
            logger.warning(f"Could not find item with citekey {citekey}: {err}")
            continue

        scannable = format_scannable_cite(item, csl_format=True)
        cites.append({
            "citekey": citekey,
            "scannable": scannable
        })

    return jsonify({"cites": cites})

@app.route('/item/<citekey>', methods=['GET'])
def get_item_full(citekey):
    """Get full item metadata by citation key"""
    logger.info(f"Getting full metadata for: {citekey}")

    item, err = get_item_by_citekey(citekey)
    if err:
        return jsonify({"error": err}), 404 if "not found" in str(err).lower() else 500

    return jsonify(item)

@app.route('/item/<citekey>/abstract', methods=['GET'])
def get_abstract(citekey):
    """Get just the abstract for an item"""
    logger.info(f"Getting abstract for: {citekey}")

    item, err = get_item_by_citekey(citekey)
    if err:
        return jsonify({"error": err}), 404 if "not found" in str(err).lower() else 500

    return jsonify({
        "citekey": citekey,
        "title": item.get('title', ''),
        "abstract": item.get('abstract', '')
    })

@app.route('/bibliography', methods=['POST'])
def generate_bibliography():
    """Generate formatted bibliography from citekeys"""
    data = request.json
    if not data:
        return jsonify({"error": "Missing JSON body"}), 400

    citekeys = data.get('citekeys', [])
    style = data.get('style', 'apa')
    content_type = data.get('contentType', 'html')

    if not citekeys:
        return jsonify({"error": "Missing 'citekeys' array"}), 400

    logger.info(f"Generating {style} bibliography for {len(citekeys)} items")

    # BBT expects format object with id pointing to CSL style URL
    format_obj = {
        "id": f"http://www.zotero.org/styles/{style}",
        "contentType": content_type
    }

    result, err = bbt_call("item.bibliography", {
        "citekeys": citekeys,
        "format": format_obj
    })
    if err:
        return jsonify({"error": err}), 500

    return jsonify({"bibliography": result, "style": style})

@app.route('/collections', methods=['GET'])
def list_collections():
    """List all Zotero collections"""
    logger.info("Listing collections")

    result, err = bbt_call("user.groups")
    if err:
        # Try alternative method
        result, err = bbt_call("item.collections")

    if err:
        return jsonify({"error": err}), 500

    return jsonify(result or [])

@app.route('/collection/<path:collection_path>', methods=['GET'])
def get_collection_items(collection_path):
    """Get all items in a collection as scannable cites"""
    logger.info(f"Getting items from collection: {collection_path}")

    # Get optional limit parameter (default 50, max 200)
    limit = min(int(request.args.get('limit', 50)), 200)

    # Special handling for "My Library" - it's the root library, not a collection
    # BBT doesn't support listing all items efficiently, so we'll return an informative message
    if collection_path.lower() in ['my library', 'my%20library']:
        return jsonify({
            "collection": collection_path,
            "items": [],
            "count": 0,
            "note": "My Library is the root library. Use /search to find items, or query a specific sub-collection. Use /collections to list available collections."
        })

    # For real collections, search by collection name or path
    result, err = bbt_call("item.search", {"terms": collection_path})

    if err:
        return jsonify({"error": err}), 500

    cites = []
    # Limit items for performance
    for item in (result or [])[:limit]:
        # Extract item key from ID URL
        item_id = item.get('id', '')
        key = item_id.split('/')[-1] if item_id else ''

        cites.append({
            "citekey": item.get('citekey') or item.get('citation-key'),
            "title": item.get('title', ''),
            "scannable": format_scannable_cite(item, csl_format=True)
        })

    return jsonify({"collection": collection_path, "items": cites, "count": len(cites)})

if __name__ == '__main__':
    print("=" * 60)
    print("Zotero Bridge Server")
    print("=" * 60)
    print("Endpoints:")
    print("  GET  /health              - Health check")
    print("  GET  /search?q=<query>    - Search Zotero")
    print("  GET  /cite/<citekey>      - Get scannable cite")
    print("  POST /cite/batch          - Get multiple scannable cites")
    print("  GET  /item/<citekey>      - Get full metadata")
    print("  GET  /item/<citekey>/abstract - Get abstract")
    print("  POST /bibliography        - Generate bibliography")
    print("  GET  /collections         - List collections")
    print("  GET  /collection/<path>   - Get collection items")
    print("=" * 60)
    print("Make sure Zotero is running with Better BibTeX installed!")
    print("Listening on http://0.0.0.0:5555")
    print("=" * 60)
    app.run(host='0.0.0.0', port=5555, debug=True)
