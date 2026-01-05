# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a Python project for analyzing Swedish business statistics from Statistics Sweden (SCB - Statistiska Centralbyrån). The project supports two data retrieval methods:

1. **Public API** (`scb_analys.py`) - Free, national-level data
2. **Private API** (`scb_private_api.py`) - Requires API account, provides regional data (municipality/county level)

The project focuses on analyzing companies in Västra Götaland (Western Sweden) with various analysis scripts for industries, turnover, and top employers.

## Essential Commands

### Setup and Installation
```bash
# Install dependencies
pip install -r requirements.txt

# Set certificate password (required for private API)
export SCB_CERT_PASSWORD="your_password"  # Linux/Mac
set SCB_CERT_PASSWORD=your_password       # Windows CMD
$env:SCB_CERT_PASSWORD = "your_password"  # Windows PowerShell
```

### Running the Scripts

```bash
# Public API - National data (currently has compatibility issues)
python scb_analys.py

# Private API - Test connection and setup
python scb_private_api.py

# Analysis scripts (require private API setup)
python topp_arbetsgivare_vg.py              # Top private employers in VG
python topp_arbetsgivare_vg_alla.py         # All top employers in VG
python goteborg_storarbetsgivare.py         # Large employers in Gothenburg
python sok_goteborg_kommun.py               # Search Gothenburg municipality
python analys_industri_lan.py               # Industry analysis by county
python analys_industri_lan_omsattning.py    # Industry turnover analysis

# Test the API
python test_foretag_api.py
```

## Architecture

### Core API Client (`scb_private_api.py`)

The main API client class is `SCBApiClient` which handles all communication with SCB's private business register API. It uses certificate-based authentication (mTLS).

**Configuration**: The `SCBConfig` class centralizes all API settings:
- API credentials and endpoints
- Certificate paths and password handling
- Geographic filters (Västra Götaland county code: "14", municipality codes)
- API rate limiting (0.2 seconds between requests, max 2000 rows per request)

**Certificate Management**:
- Certificates are stored in `credentials/` directory (gitignored)
- `extract_certificate()` function extracts PEM cert/key from PFX file using cryptography library
- Falls back to OpenSSL command-line instructions if extraction fails

**API Methods**:
- `get_kategorier_arbetsstallen()` - Fetch available categories/code tables for workplaces
- `get_kategorier_foretag()` - Fetch available categories/code tables for companies
- `count_arbetsstallen(filters)` - Count workplaces matching filters (always use before fetching)
- `get_arbetsstallen(filters, max_rows)` - Fetch workplace data
- `count_foretag(filters)` - Count companies matching filters
- `get_foretag(filters, max_rows)` - Fetch company data

**Filter Structure**: API filters use this format:
```python
{
    "Foretagsstatus": "1",  # Active companies (1)
    "Kategorier": [
        {"Kategori": "SätesLän", "Kod": ["14"]},  # County code
        {"Kategori": "2-siffrig bransch 1", "Kod": ["10", "11"]}  # Industry codes
    ]
}
```

### Analysis Scripts Pattern

All analysis scripts follow a similar pattern:
1. Import `SCBApiClient`, `SCBConfig`, and `extract_certificate` from `scb_private_api`
2. Extract certificate using `extract_certificate()`
3. Create API client: `api = SCBApiClient(cert_path, key_path)`
4. Define query filters with proper category and status codes
5. Count results first: `count = api.count_foretag(query)` or `count = api.count_arbetsstallen(query)`
6. Fetch data if count is reasonable: `data = api.get_foretag(query, max_rows=2000)`
7. Convert to pandas DataFrame for analysis
8. Generate visualizations and export results

### Data Processing

**Size Class Codes** (Storleksklass/Stkl):
- 1 = 0 employees
- 2 = 1-4 employees
- 3 = 5-9 employees
- 4 = 10-19 employees
- 5 = 20-49 employees
- 6 = 50-99 employees
- 7 = 100-199 employees
- 8 = 200-499 employees
- 9 = 500-999 employees
- 10 = 1000+ employees

**Industry Codes** (SNI 2007): Swedish Standard Industrial Classification
- 1-digit codes: A-S (main sectors like A=Agriculture, C=Manufacturing, etc.)
- 2-digit codes: More detailed breakdown (e.g., "10"=Food products, "11"=Beverages)
- Category name in API: "2-siffrig bransch 1" for 2-digit codes

**Geographic Codes**:
- County (Län): "14" = Västra Götaland
- Municipality (Kommun): e.g., "1480" = Göteborg/Gothenburg
- Full list of VG municipalities in `SCBConfig.VG_KOMMUNER`

## Important Development Notes

### Certificate Security
- **Never** commit certificates, keys, or passwords
- All sensitive files are in `credentials/` (gitignored)
- Certificate password must be set as environment variable `SCB_CERT_PASSWORD`
- The certificate file format is PFX (.pfx) which gets converted to PEM (.pem) files

### API Constraints
- Maximum 2000 rows per request - always count first to avoid exceeding limits
- Rate limiting: 0.2 second delay between requests (enforced in `_make_request()`)
- HTTP 503 errors indicate API maintenance - retry in 30-60 minutes
- API may return empty results if filters don't match any data

### Common Filter Categories
To discover available categories, run `python scb_private_api.py` which saves:
- `output/kategorier_arbetsstallen.json` - Workplace categories
- `output/kategorier_foretag.json` - Company categories

Frequently used categories:
- "SätesLän" - Company headquarters county
- "Kommun" - Municipality
- "2-siffrig bransch 1" - 2-digit industry code
- "Privat/Publikt" - Private (10) vs Public (20) sector
- "Foretagsstatus" - Company status (1=active)
- "Arbetsställestatus" - Workplace status (1=active)

### Testing New Queries
1. Start with `count_*()` methods to check result size
2. Use small `max_rows` values initially for testing
3. Check API documentation: https://privateapi.scb.se/nv0101/v1/sokpavar/help
4. Examine saved category JSON files for valid codes and category names

### Dependencies
Core libraries:
- `requests` - HTTP client for API calls
- `pandas` - Data manipulation and analysis
- `matplotlib` + `seaborn` - Data visualization
- `cryptography` (via `pyOpenSSL`) - Certificate extraction from PFX
- `python-dotenv` - Environment variable management (optional)

## Directory Structure

```
scb_naringslivsanalys/
├── credentials/          # Certificates and keys (gitignored)
├── output/              # API response JSON files (gitignored)
├── data/                # Processed data and logs (gitignored)
├── docs/                # Additional documentation
├── scb_private_api.py   # Core API client
├── scb_analys.py        # Public API client (national data)
├── test_foretag_api.py  # API testing script
├── topp_arbetsgivare_vg*.py      # Top employer analysis
├── analys_industri_lan*.py       # Industry analysis
├── goteborg_storarbetsgivare.py  # Gothenburg employers
├── sok_goteborg_kommun.py        # Gothenburg search
├── requirements.txt     # Python dependencies
├── README.md           # User documentation
└── SETUP_PRIVAT_API.md # Private API setup guide
```

## Working with This Codebase

### Adding New Analysis Scripts
1. Import from `scb_private_api`: `SCBApiClient`, `SCBConfig`, `extract_certificate`
2. Follow the standard pattern (see "Analysis Scripts Pattern" above)
3. Always count before fetching to avoid exceeding API limits
4. Use descriptive variable names for queries and filters
5. Add proper error handling for API failures
6. Save results to `output/` directory with descriptive filenames

### Modifying API Client
- All API-related constants are in `SCBConfig` class
- HTTP requests go through `_make_request()` method which includes rate limiting and error handling
- New endpoints should be added as methods to `SCBApiClient` class
- Update `test_api_connection()` function when adding critical new methods

### Troubleshooting
- **Certificate errors**: Check that PFX file exists in `credentials/` and password is set
- **API returns None**: Check status code in error message (503=maintenance, 400=bad request)
- **Empty results**: Verify filter category names and codes match API expectations
- **Import errors**: Ensure `cryptography` is installed (not just `pyOpenSSL`)
