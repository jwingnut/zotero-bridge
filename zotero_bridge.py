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
ZOTERO_API_BASE = "http://localhost:23119/api"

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

def get_item_by_zotero_api(item_key, lib_id=None):
    """Get item from Zotero API by item key (HYBRID APPROACH)

    Uses Zotero 7's local API for direct item key lookups.
    This is faster and more reliable than searching via BBT.

    Args:
        item_key: Zotero item key (e.g., 'BQXYEY9E', 'VZ9JRQX6')
        lib_id: Library ID (defaults to '0' for local library)

    Returns:
        Tuple of (item_data, error) where item_data is in Zotero format (not CSL-JSON)
    """
    if lib_id is None:
        lib_id = "2217144"  # Default user library

    url = f"{ZOTERO_API_BASE}/users/{lib_id}/items/{item_key}"

    try:
        logger.info(f"Fetching item from Zotero API: {item_key}")
        resp = requests.get(url, timeout=10)

        if resp.status_code == 404:
            return None, {"message": f"Item not found: {item_key}"}

        resp.raise_for_status()
        return resp.json(), None

    except requests.exceptions.ConnectionError:
        return None, {"message": "Cannot connect to Zotero. Is it running?"}
    except requests.exceptions.Timeout:
        return None, {"message": "Zotero request timed out"}
    except Exception as e:
        return None, {"message": str(e)}

def format_scannable_cite_from_zotero_api(item_data):
    """Format Zotero API response as scannable cite

    Args:
        item_data: Item in Zotero API format (has 'data', 'library', 'key' fields)

    Returns:
        Scannable cite string in exact ODF format
    """
    data = item_data.get('data', {})
    library = item_data.get('library', {})

    # Extract creators
    creators = data.get('creators', [])
    if creators:
        first_creator = creators[0]
        last_name = first_creator.get('lastName', 'Unknown')

        if len(creators) > 2:
            # 3+ authors: "Author et al." (NO comma before et al.)
            author_str = f"{last_name} et al."
        elif len(creators) == 2:
            # 2 authors: "Author1 and Author2" (use "and" not "&")
            second = creators[1].get('lastName', '')
            author_str = f"{last_name} and {second}"
        else:
            # 1 author: just the name
            author_str = last_name
    else:
        author_str = 'Unknown'

    # Extract year from date field
    date = data.get('date', '')
    year_match = re.search(r'(\d{4})', str(date))
    year = year_match.group(1) if year_match else 'n.d.'

    # Extract library info
    lib_type = library.get('type', 'user')  # 'user' or 'group'
    lib_id = str(library.get('id', '0'))
    item_key = item_data.get('key', 'UNKNOWN')

    prefix = 'zu' if lib_type == 'user' else 'zg'

    # Build scannable cite in EXACT ODF Scan format
    # Format: {  | (Author, Year) |  |  |zu:lib:key}
    # Note: TWO spaces after { and after each |
    return f"{{  | ({author_str}, {year}) |  |  |{prefix}:{lib_id}:{item_key}}}"

def is_item_key(key_string):
    """Detect if a string looks like an item key vs citation key

    Item keys are typically:
    - 8 characters long
    - Uppercase alphanumeric (may contain numbers)
    - Examples: BQXYEY9E, VZ9JRQX6, EAZ6DMHC, 3VKIV5BL

    Citation keys are typically:
    - Longer (15-40 chars)
    - camelCase or lowercase
    - Examples: hijmansVeryHighResolution2005, smithAnalysis2020
    """
    # Item keys are short and contain uppercase letters
    if len(key_string) == 8 and key_string.upper() == key_string:
        return True

    # Citation keys are longer and usually have lowercase
    if len(key_string) > 10 or key_string.lower() == key_string:
        return False

    # Default to item key if short and mixed case
    return len(key_string) <= 10

def get_item_by_citekey(citekey):
    """Get item data by citation key OR item key (HYBRID APPROACH)

    Automatically detects whether the key is:
    - Citation key (from Better BibTeX) -> use BBT search
    - Item key (Zotero internal) -> use Zotero API

    Args:
        citekey: Either a citation key (e.g., 'hijmansVeryHighResolution2005')
                 or an item key (e.g., 'BQXYEY9E', 'VZ9JRQX6')

    Returns:
        Tuple of (item_data, error) where item_data format depends on source:
        - BBT: CSL-JSON format
        - Zotero API: Zotero format (needs conversion)
    """
    # Detect whether this is an item key or citation key
    if is_item_key(citekey):
        logger.info(f"Detected item key: {citekey} - using Zotero API")
        item, err = get_item_by_zotero_api(citekey)

        if err:
            return None, err

        # Mark as coming from Zotero API so caller knows to use different formatter
        item['_source'] = 'zotero_api'
        return item, None

    else:
        logger.info(f"Detected citation key: {citekey} - using BBT search")
        # Use BBT search for citation keys
        results, err = bbt_call("item.search", {"terms": citekey})
        if err:
            return None, err

        # Find matching citation key
        for item in (results or []):
            if item.get('citekey') == citekey or item.get('citation-key') == citekey:
                item['_source'] = 'bbt'
                return item, None

        return None, {"message": f"No item found with citation key: {citekey}"}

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
    """Get scannable cite for a specific citation key OR item key (HYBRID)"""
    logger.info(f"Getting scannable cite for: {citekey}")

    item, err = get_item_by_citekey(citekey)
    if err:
        return jsonify({"error": err}), 404 if "not found" in str(err).lower() else 500

    # Check source and use appropriate formatter
    if item.get('_source') == 'zotero_api':
        scannable = format_scannable_cite_from_zotero_api(item)
    else:
        scannable = format_scannable_cite(item, csl_format=True)

    return jsonify({"citekey": citekey, "scannable": scannable})

@app.route('/cite/batch', methods=['POST'])
def get_scannable_cites_batch():
    """Get scannable cites for multiple citation keys OR item keys (HYBRID)"""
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

        # Check source and use appropriate formatter
        if item.get('_source') == 'zotero_api':
            scannable = format_scannable_cite_from_zotero_api(item)
        else:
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
    """Get just the abstract for an item (HYBRID)"""
    logger.info(f"Getting abstract for: {citekey}")

    item, err = get_item_by_citekey(citekey)
    if err:
        return jsonify({"error": err}), 404 if "not found" in str(err).lower() else 500

    # Handle both BBT (CSL-JSON) and Zotero API formats
    if item.get('_source') == 'zotero_api':
        data = item.get('data', {})
        title = data.get('title', '')
        abstract = data.get('abstractNote', '')  # Zotero API uses 'abstractNote'
    else:
        title = item.get('title', '')
        abstract = item.get('abstract', '')

    return jsonify({
        "citekey": citekey,
        "title": title,
        "abstract": abstract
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
