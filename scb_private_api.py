"""
SCB API-klient för Företagsregistret
Anpassad för API-ID: A00664

ANVÄNDNING:
1. Sätt miljövariabel: set SCB_CERT_PASSWORD=ditt_lösenord
2. Kör: python scb_private_api.py

KRÄVER:
pip install requests pyopenssl python-dotenv
"""

import os
import sys
import json
import time
import requests
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from datetime import datetime


# ============================================================================
# API-KONFIGURATION
# ============================================================================

class SCBConfig:
    """Centraliserad konfiguration för SCB API"""

    # API-uppgifter
    API_ID = "A00664"
    API_BASE_URL = "https://privateapi.scb.se/nv0101/v1/sokpavar"

    # SÄKERHET: Hämta lösenord från miljövariabel
    CERT_PASSWORD = os.getenv("SCB_CERT_PASSWORD")

    # Sökvägar
    PROJECT_ROOT = Path.cwd()
    CREDENTIALS_DIR = PROJECT_ROOT / "credentials"
    OUTPUT_DIR = PROJECT_ROOT / "output"
    DATA_DIR = PROJECT_ROOT / "data"

    # Certifikat
    CERT_PFX = CREDENTIALS_DIR / "Certifikat_SokPaVar_A00664_2025-11-14_13-29-40Z.pfx"
    CERT_PEM = CREDENTIALS_DIR / "scb_cert.pem"
    KEY_PEM = CREDENTIALS_DIR / "scb_key.pem"

    # Geografiska filter - Västra Götaland
    VG_LAN_KOD = "14"
    VG_KOMMUNER = [
        "1401", "1402", "1407", "1415", "1419", "1421", "1427", "1430",
        "1435", "1438", "1439", "1440", "1441", "1442", "1443", "1444",
        "1445", "1446", "1447", "1452", "1460", "1461", "1462", "1463",
        "1465", "1466", "1470", "1471", "1472", "1473", "1480", "1481",
        "1482", "1484", "1485", "1486", "1487", "1488", "1489", "1490",
        "1491", "1492", "1493", "1494", "1495", "1496", "1497", "1498",
        "1499"
    ]

    # API-begränsningar
    MAX_ROWS_PER_REQUEST = 2000
    REQUEST_DELAY_SECONDS = 0.2

    # Endpoints
    HELP_URL = f"{API_BASE_URL}/help"
    KATEGORIER_AE = f"{API_BASE_URL}/api/ae/kategoriermedkodtabeller"
    KATEGORIER_JE = f"{API_BASE_URL}/api/je/kategoriermedkodtabeller"

    @classmethod
    def ensure_directories(cls):
        """Skapa projektmappar om de inte finns"""
        for directory in [cls.CREDENTIALS_DIR, cls.OUTPUT_DIR, cls.DATA_DIR]:
            directory.mkdir(parents=True, exist_ok=True)
        return True

    @classmethod
    def validate(cls):
        """Validera konfiguration"""
        errors = []

        if not cls.CERT_PASSWORD:
            errors.append(
                "❌ CERT_PASSWORD saknas!\n"
                "   Windows: set SCB_CERT_PASSWORD=ditt_lösenord\n"
                "   Linux/Mac: export SCB_CERT_PASSWORD='ditt_lösenord'"
            )

        if not cls.CERT_PFX.exists():
            errors.append(
                f"❌ Certifikatfil saknas: {cls.CERT_PFX}\n"
                f"   Lägg .pfx-filen i {cls.CREDENTIALS_DIR}"
            )

        if errors:
            for error in errors:
                print(error)
            return False

        return True


# ============================================================================
# CERTIFIKATHANTERING
# ============================================================================

def extract_certificate() -> Tuple[Path, Path]:
    """
    Extrahera certifikat och nyckel från .pfx-fil

    Returns:
        Tuple med sökvägar till (cert.pem, key.pem)
    """
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.serialization import pkcs12

    cert_pem = SCBConfig.CERT_PEM
    key_pem = SCBConfig.KEY_PEM

    # Om redan extraherat
    if cert_pem.exists() and key_pem.exists():
        print(f"✅ Certifikat redan extraherat")
        return cert_pem, key_pem

    # Kontrollera att .pfx finns
    if not SCBConfig.CERT_PFX.exists():
        raise FileNotFoundError(
            f"❌ Certifikatfil saknas: {SCBConfig.CERT_PFX}\n"
            f"Lägg .pfx-filen i {SCBConfig.CREDENTIALS_DIR}"
        )

    print(f"📄 Extraherar certifikat från {SCBConfig.CERT_PFX.name}...")

    try:
        # Läs .pfx
        with open(SCBConfig.CERT_PFX, 'rb') as f:
            pfx_data = f.read()

        # Ladda PKCS12 med nya cryptography API
        private_key, certificate, additional_certs = pkcs12.load_key_and_certificates(
            pfx_data,
            SCBConfig.CERT_PASSWORD.encode() if SCBConfig.CERT_PASSWORD else None
        )

        # Extrahera certifikat till PEM
        cert_bytes = certificate.public_bytes(serialization.Encoding.PEM)

        # Extrahera privat nyckel till PEM
        key_bytes = private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.TraditionalOpenSSL,
            encryption_algorithm=serialization.NoEncryption()
        )

        # Spara
        with open(cert_pem, 'wb') as f:
            f.write(cert_bytes)

        with open(key_pem, 'wb') as f:
            f.write(key_bytes)

        print(f"✅ Certifikat: {cert_pem}")
        print(f"✅ Nyckel: {key_pem}")

        return cert_pem, key_pem

    except Exception as e:
        print(f"❌ Kunde inte extrahera certifikat: {e}")
        print("\n💡 Alternativ med OpenSSL:")
        print(f"   openssl pkcs12 -in {SCBConfig.CERT_PFX} -out {cert_pem} -clcerts -nokeys")
        print(f"   openssl pkcs12 -in {SCBConfig.CERT_PFX} -out {key_pem} -nocerts -nodes")
        raise


# ============================================================================
# API-KLIENT
# ============================================================================

class SCBApiClient:
    """API-klient för SCB:s Företagsregister"""

    def __init__(self, cert_path: Path, key_path: Path):
        """
        Initiera API-klient

        Parameters:
        -----------
        cert_path : Path
            Sökväg till certifikat (.pem)
        key_path : Path
            Sökväg till privat nyckel (.pem)
        """
        self.base_url = SCBConfig.API_BASE_URL
        self.cert = (str(cert_path), str(key_path))
        self.session = requests.Session()
        self.session.cert = self.cert
        self.session.headers.update({"Accept": "application/json"})

        print(f"\n✅ API-klient initierad")
        print(f"   Base URL: {self.base_url}")
        print(f"   Certifikat: {cert_path.name}")

    def _make_request(
        self,
        endpoint: str,
        params: Optional[Dict] = None,
        method: str = "GET",
        json_data: Optional[Dict] = None
    ) -> Optional[Dict]:
        """
        Gör API-anrop med felhantering

        Parameters:
        -----------
        endpoint : str
            API-endpoint (relativ URL)
        params : dict, optional
            Query-parametrar
        method : str
            HTTP-metod (GET, POST)
        json_data : dict, optional
            JSON-data för POST

        Returns:
        --------
        dict or None
            JSON-svar från API, eller None vid fel
        """
        url = f"{self.base_url}/{endpoint}" if not endpoint.startswith("http") else endpoint

        try:
            response = self.session.request(
                method=method,
                url=url,
                params=params,
                json=json_data,
                timeout=30
            )

            # Hantera HTTP 503 (underhåll)
            if response.status_code == 503:
                print("⚠️  API:et är nere för underhåll (HTTP 503)")
                print("   Försök igen om 30-60 minuter")
                return None

            # Kontrollera statuskod
            response.raise_for_status()

            # Vänta innan nästa anrop (rate limiting)
            time.sleep(SCBConfig.REQUEST_DELAY_SECONDS)

            return response.json()

        except requests.exceptions.HTTPError as e:
            print(f"❌ HTTP-fel: {e}")
            if hasattr(e, 'response') and e.response is not None:
                print(f"   Status: {e.response.status_code}")
                print(f"   Svar: {e.response.text[:500]}")
            return None

        except requests.exceptions.RequestException as e:
            print(f"❌ Nätverksfel: {e}")
            return None

        except json.JSONDecodeError as e:
            print(f"❌ Kunde inte tolka JSON: {e}")
            return None

    # ------------------------------------------------------------------------
    # KATEGORIER OCH KODTABELLER
    # ------------------------------------------------------------------------

    def get_kategorier_arbetsstallen(self) -> Optional[Dict]:
        """
        Hämta kategorier och kodtabeller för arbetsställen

        Returns:
        --------
        dict
            Kategorier med kodtabeller
        """
        print("\n🔍 Hämtar kategorier för arbetsställen...")
        result = self._make_request("api/ae/kategoriermedkodtabeller")

        if result:
            print(f"   ✅ {len(result)} kategorier hämtade")

        return result

    def get_kategorier_foretag(self) -> Optional[Dict]:
        """
        Hämta kategorier och kodtabeller för företag

        Returns:
        --------
        dict
            Kategorier med kodtabeller
        """
        print("\n🔍 Hämtar kategorier för företag...")
        result = self._make_request("api/je/kategoriermedkodtabeller")

        if result:
            print(f"   ✅ {len(result)} kategorier hämtade")

        return result

    # ------------------------------------------------------------------------
    # DATAHÄMTNING
    # ------------------------------------------------------------------------

    def count_arbetsstallen(self, filters: Dict) -> Optional[int]:
        """
        Räkna antal arbetsställen som matchar filter

        Parameters:
        -----------
        filters : dict
            Query-dict med Arbetsställestatus, Kategorier och/eller variabler
            Exempel: {
                "Arbetsställestatus": "1",
                "Kategorier": [
                    {"Kategori": "Län", "Kod": ["14"]},
                    {"Kategori": "2-siffrig bransch 1", "Kod": ["10", "11"]}
                ]
            }

        Returns:
        --------
        int or None
            Antal matchande rader
        """
        result = self._make_request("api/Ae/RaknaArbetsstallen", method="POST", json_data=filters)

        if result is not None:
            return int(result)
        return None

    def get_arbetsstallen(
        self,
        filters: Dict,
        max_rows: int = SCBConfig.MAX_ROWS_PER_REQUEST
    ) -> Optional[List[Dict]]:
        """
        Hämta arbetsställen baserat på filter

        Parameters:
        -----------
        filters : dict
            Query-dict med Arbetsställestatus, Kategorier och/eller variabler
        max_rows : int
            Max antal rader att hämta (max 2000 enligt API)

        Returns:
        --------
        list or None
            Lista med arbetsställen
        """
        # Lägg till MaxAntalRader i query
        query = filters.copy()
        query["MaxAntalRader"] = min(max_rows, SCBConfig.MAX_ROWS_PER_REQUEST)

        result = self._make_request("api/Ae/HamtaArbetsstallen", method="POST", json_data=query)

        return result

    def count_foretag(self, filters: Dict) -> Optional[int]:
        """
        Räkna antal företag som matchar filter

        Parameters:
        -----------
        filters : dict
            Query-dict med Företagsstatus, Kategorier och/eller variabler
            Exempel: {
                "Företagsstatus": "1",
                "Kategorier": [
                    {"Kategori": "Län", "Kod": ["14"]},
                    {"Kategori": "2-siffrig bransch 1", "Kod": ["10", "11"]}
                ]
            }

        Returns:
        --------
        int or None
            Antal matchande företag
        """
        result = self._make_request("api/Je/RaknaForetag", method="POST", json_data=filters)

        if result is not None:
            return int(result)
        return None

    def get_foretag(
        self,
        filters: Dict,
        max_rows: int = SCBConfig.MAX_ROWS_PER_REQUEST
    ) -> Optional[List[Dict]]:
        """
        Hämta företag baserat på filter

        Parameters:
        -----------
        filters : dict
            Query-dict med Företagsstatus, Kategorier och/eller variabler
        max_rows : int
            Max antal rader (max 2000 enligt API)

        Returns:
        --------
        list or None
            Lista med företag
        """
        # Lägg till MaxAntalRader i query
        query = filters.copy()
        query["MaxAntalRader"] = min(max_rows, SCBConfig.MAX_ROWS_PER_REQUEST)

        result = self._make_request("api/Je/HamtaForetag", method="POST", json_data=query)

        return result


# ============================================================================
# HJÄLPFUNKTIONER
# ============================================================================

def save_json(data: Dict, filename: str, directory: Path = SCBConfig.OUTPUT_DIR) -> Path:
    """Spara data som JSON-fil"""
    filepath = directory / filename

    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"💾 Sparad: {filepath}")
    return filepath


def log_message(message: str, logfile: Path = SCBConfig.DATA_DIR / "api_log.txt"):
    """Logga meddelande till fil"""
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"[{timestamp}] {message}\n"

    with open(logfile, 'a', encoding='utf-8') as f:
        f.write(log_entry)


def print_separator(title: str = "", char: str = "=", width: int = 60):
    """Skriv ut separator med valfri titel"""
    if title:
        padding = (width - len(title) - 2) // 2
        print(f"\n{char * padding} {title} {char * padding}")
    else:
        print(f"\n{char * width}")


# ============================================================================
# TESTFUNKTIONER
# ============================================================================

def test_api_connection(api: SCBApiClient) -> bool:
    """
    Testa API-anslutning och grundläggande funktionalitet

    Returns:
        bool: True om alla tester lyckades
    """
    print_separator("TEST AV API-ANSLUTNING")

    all_tests_passed = True

    # Test 1: Hämta kategorier för arbetsställen
    print("\n📋 Test 1: Kategorier för arbetsställen")
    kategorier_ae = api.get_kategorier_arbetsstallen()
    if kategorier_ae:
        save_json(kategorier_ae, "kategorier_arbetsstallen.json")
        print("   ✅ Test 1 GODKÄND")
    else:
        print("   ❌ Test 1 MISSLYCKADES")
        all_tests_passed = False

    # Test 2: Hämta kategorier för företag
    print("\n📋 Test 2: Kategorier för företag")
    kategorier_je = api.get_kategorier_foretag()
    if kategorier_je:
        save_json(kategorier_je, "kategorier_foretag.json")
        print("   ✅ Test 2 GODKÄND")
    else:
        print("   ❌ Test 2 MISSLYCKADES")
        all_tests_passed = False

    print_separator()

    if all_tests_passed:
        print("✅ ALLA TESTER GODKÄNDA!")
        print("\n📖 Nästa steg:")
        print("1. Öppna output/kategorier_arbetsstallen.json")
        print("2. Studera strukturen och tillgängliga fält")
        print("3. Besök: https://privateapi.scb.se/nv0101/v1/sokpavar/help")
        print("4. Implementera datahämtning i metoderna:")
        print("   - count_arbetsstallen()")
        print("   - get_arbetsstallen()")
        print("   - get_foretag()")
    else:
        print("⚠️  VISSA TESTER MISSLYCKADES")
        print("Kontrollera felmeddelanden ovan")

    return all_tests_passed


# ============================================================================
# HUVUDPROGRAM
# ============================================================================

def main():
    """Huvudfunktion för att köra testerna"""

    print_separator("SCB FÖRETAGSREGISTER API-KLIENT")
    print(f"API-ID: {SCBConfig.API_ID}")
    print(f"Datum: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    # Steg 1: Skapa mappar
    print("\n📁 Steg 1: Skapar projektmappar...")
    SCBConfig.ensure_directories()
    print("   ✅ Mappar skapade")

    # Steg 2: Validera konfiguration
    print("\n🔍 Steg 2: Validerar konfiguration...")
    if not SCBConfig.validate():
        print("\n❌ Konfigurationsfel - åtgärda ovanstående problem först")
        return 1
    print("   ✅ Konfiguration OK")

    # Steg 3: Extrahera certifikat
    print("\n🔐 Steg 3: Extraherar certifikat...")
    try:
        cert_path, key_path = extract_certificate()
    except Exception as e:
        print(f"\n❌ Kunde inte extrahera certifikat: {e}")
        return 1

    # Steg 4: Skapa API-klient
    print("\n🌐 Steg 4: Skapar API-klient...")
    api = SCBApiClient(cert_path, key_path)

    # Steg 5: Testa anslutning
    print("\n🧪 Steg 5: Testar API-anslutning...")
    success = test_api_connection(api)

    print_separator()

    if success:
        print("🎉 SETUP KLART!")
        print("\nDu är nu redo att arbeta med SCB:s privata API.")
        print("Se SETUP_PRIVAT_API.md för mer information.")
        return 0
    else:
        print("⚠️  Setup delvis lyckad, men vissa tester misslyckades")
        return 1


# ============================================================================
# KÖRNING
# ============================================================================

if __name__ == "__main__":
    try:
        exit_code = main()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n\n⚠️  Avbrutet av användare")
        sys.exit(130)
    except Exception as e:
        print(f"\n❌ Oväntat fel: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
