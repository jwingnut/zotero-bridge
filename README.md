# Zotero Bridge Server

A Flask-based HTTP bridge server that exposes the Zotero Better BibTeX API to remote clients, enabling MCP-based citation workflows with LibreOffice.

## Overview

This bridge server allows applications running in virtual machines or remote environments to query Zotero for citations, metadata, and generate scannable cite markers compatible with the Zotero ODF Scan plugin.

## Features

- **Search Zotero Library** - Full-text search with citation key support
- **Scannable Cite Generation** - ODF Scan compatible format for LibreOffice
- **Item Metadata** - Retrieve full CSL-JSON metadata
- **Bibliography Generation** - Create formatted bibliographies in any CSL style
- **Collection Support** - List and query Zotero collections
- **Batch Operations** - Efficient multi-citation processing

## Requirements

- **Windows** with Zotero installed
- **Zotero Better BibTeX plugin** (provides JSON-RPC API)
- **Python 3.10+**
- **uv** (recommended) or pip for package management

## Installation

1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd zotero-bridge
   ```

2. Create virtual environment and install dependencies:
   ```bash
   uv venv
   uv pip install flask requests
   ```

3. Configure Windows Firewall (run as Administrator):
   ```powershell
   netsh advfirewall firewall add rule name="Zotero Bridge" dir=in action=allow protocol=tcp localport=5555 profile=any
   ```

## Usage

### Start the Server

**Option 1: Using the batch file**
```bash
start_bridge.bat
```

**Option 2: Manual start**
```bash
.venv\Scripts\activate
python zotero_bridge.py
```

The server will start on `http://0.0.0.0:5555`

### Access from VirtualBox VM

The server is accessible from VirtualBox VMs using:
- **NAT networking**: `http://10.0.2.2:5555`
- **Host-Only adapter**: `http://192.168.56.1:5555`
- **Bridged networking**: `http://<host-ip>:5555`

## API Endpoints

### Health Check
```bash
GET /health
```
Returns server and Zotero connection status.

### Search Items
```bash
GET /search?q=<query>
```
Search Zotero library. Returns items with full metadata and scannable cites.

### Get Scannable Cite (Single)
```bash
GET /cite/<citekey>
```
Get ODF scannable cite for a specific citation key.

**Response format:**
```
{  | (Author et al., Year) |  |  |zu:LIBID:ITEMKEY}
```

### Get Scannable Cites (Batch)
```bash
POST /cite/batch
Content-Type: application/json

{
  "citekeys": ["key1", "key2", "key3"]
}
```

### Get Item Metadata
```bash
GET /item/<citekey>
```
Returns full CSL-JSON metadata for an item.

### Get Abstract
```bash
GET /item/<citekey>/abstract
```
Returns just the title and abstract.

### Generate Bibliography
```bash
POST /bibliography
Content-Type: application/json

{
  "citekeys": ["key1", "key2"],
  "style": "apa"
}
```
Generates formatted bibliography in specified CSL style (apa, mla, chicago, etc.).

### List Collections
```bash
GET /collections
```

### Get Collection Items
```bash
GET /collection/<path>?limit=50
```

## Scannable Cite Format

The bridge generates scannable cites in the exact format required by Zotero's ODF Scan plugin:

```
{  | (Author et al., Year) |  |  |zu:LIBID:ITEMKEY}
```

**Format details:**
- Opening: `{  |` (two spaces after brace)
- Separators: ` |  |  |` (pipe + two spaces)
- Citation: `(Author, Year)` (wrapped in parentheses)
- Library prefix: `zu:` for user libraries, `zg:` for groups

**Author formatting:**
- 1 author: `(Smith, 2021)`
- 2 authors: `(Smith and Jones, 2019)`
- 3+ authors: `(Smith et al., 2020)`

## LibreOffice Workflow

1. Insert citations using the scannable cite format
2. Open document in LibreOffice Writer
3. Run Zotero → Set Document Preferences
4. Plugin scans markers and converts to live citations
5. Bibliography auto-generated

## Network Configuration

### Firewall Rules

The server requires an inbound firewall rule for port 5555. Use the provided PowerShell scripts for diagnostics:

- `diagnose_firewall.ps1` - Comprehensive firewall diagnostics
- `fix_firewall.ps1` - Quick firewall rule setup
- `test_connection.ps1` - Network connectivity tests

### VirtualBox Setup

For VirtualBox VMs using NAT networking, the Windows host is accessible at `10.0.2.2`. No additional port forwarding is needed.

## Architecture

```
┌─────────────────────────────────────┐
│  Ubuntu VM (Claude Code + MCP)     │
│                                     │
│  HTTP requests to 192.168.56.1:5555│
└────────────┬────────────────────────┘
             │
             ▼
┌─────────────────────────────────────┐
│  Windows Host                       │
│                                     │
│  ┌───────────────────────────────┐ │
│  │ Zotero Bridge Server (Flask)  │ │
│  │ Port: 5555                    │ │
│  └───────────┬───────────────────┘ │
│              │ JSON-RPC             │
│              ▼                      │
│  ┌───────────────────────────────┐ │
│  │ Zotero + Better BibTeX        │ │
│  │ Port: 23119                   │ │
│  └───────────────────────────────┘ │
└─────────────────────────────────────┘
```

## Better BibTeX Integration

The bridge communicates with Zotero through the Better BibTeX JSON-RPC API at `http://localhost:23119/better-bibtex/json-rpc`.

Key API methods used:
- `item.search` - Search for items
- `item.bibliography` - Generate bibliographies

## Troubleshooting

### Connection Issues

1. Verify Zotero is running
2. Check Better BibTeX plugin is installed and enabled
3. Test server locally: `curl http://localhost:5555/health`
4. Check firewall rules: Run `diagnose_firewall.ps1`
5. Verify VM network configuration

### Common Issues

| Issue | Solution |
|-------|----------|
| Connection refused | Check Windows Firewall rules |
| BBT not responding | Restart Zotero, verify BBT is enabled |
| Timeout errors | Check Zotero is not busy with sync |
| Format errors | Ensure using latest bridge version |

## Development

The server runs in debug mode by default, which enables:
- Auto-reload on code changes
- Detailed error messages
- Request logging

For production use, disable debug mode in `zotero_bridge.py`:
```python
app.run(host='0.0.0.0', port=5555, debug=False)
```

## License

MIT

## Credits

Developed for use with:
- [Zotero](https://www.zotero.org/)
- [Better BibTeX](https://retorque.re/zotero-better-bibtex/)
- [ODF Scan for Zotero](https://github.com/Juris-M/zotero-odf-scan-plugin)
- [Claude Code](https://claude.ai/claude-code)

## Version History

### v1.0.0 (2025-12-11)
- Initial release
- Full Better BibTeX integration
- Exact ODF Scan format compatibility
- All 9 MCP endpoints functional
- Comprehensive error handling
- Firewall diagnostic tools
