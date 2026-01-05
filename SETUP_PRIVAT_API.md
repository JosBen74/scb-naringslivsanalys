# Setup-guide: SCB Privat API

Detta är en guide för att komma igång med SCB:s privata Företagsregister-API med certifikatautentisering.

## Förutsättningar

Du behöver ha:
- ✅ Ett API-konto hos SCB (API-ID: A00664)
- ✅ Ett PFX-certifikat från SCB
- ✅ Lösenord till certifikatet
- ✅ Python 3.8 eller senare

## Steg 1: Installera beroenden

```bash
pip install -r requirements.txt
```

Detta installerar:
- `requests` - HTTP-klient
- `pandas` - Dataanalys
- `matplotlib` & `seaborn` - Visualiseringar
- `pyOpenSSL` - Certifikathantering
- `python-dotenv` - Miljövariabler

## Steg 2: Lägg certifikatet i rätt mapp

1. Ladda ner ditt PFX-certifikat från SCB
2. Flytta det till `credentials/`-mappen:

```bash
# Exempel: Om certifikatet heter "Certifikat_SokPaVar_A00664_2025-11-14_13-29-40Z.pfx"
cp /path/to/ditt_certifikat.pfx credentials/
```

**VIKTIGT:** Uppdatera filnamnet i `scb_private_api.py` om ditt certifikat har ett annat namn:

```python
# Rad ~32 i scb_private_api.py
CERT_PFX_PATH = CREDENTIALS_DIR / "DittCertifikatNamn.pfx"
```

## Steg 3: Sätt lösenord som miljövariabel

### Windows (PowerShell):
```powershell
$env:SCB_CERT_PASSWORD = "ditt_lösenord_här"
```

### Windows (CMD):
```cmd
set SCB_CERT_PASSWORD=ditt_lösenord_här
```

### Linux/Mac:
```bash
export SCB_CERT_PASSWORD="ditt_lösenord_här"
```

**OBS:** För permanent lagring, lägg till i:
- Windows: Systeminställningar → Avancerat → Miljövariabler
- Linux/Mac: `~/.bashrc` eller `~/.zshrc`

## Steg 4: Testa anslutningen

```bash
python scb_private_api.py
```

Detta kommer att:
1. ✅ Validera konfigurationen
2. ✅ Extrahera certifikat och nyckel från PFX-filen
3. ✅ Testa API-anslutningen
4. ✅ Hämta tillgängliga kategorier och kodtabeller
5. ✅ Spara resultat i `output/`-mappen

### Förväntad output:

```
============================================================
SCB FÖRETAGSREGISTER API-KLIENT
API-ID: A00664
============================================================

1. Validerar konfiguration...
✅ Skapade mapp: C:\...\credentials
✅ Skapade mapp: C:\...\output
✅ Skapade mapp: C:\...\data

2. Extraherar certifikat...
✅ Certifikat extraherat till: credentials/scb_cert.pem
✅ Nyckel extraherad till: credentials/scb_key.pem

3. Skapar API-klient...
✅ API-klient initierad
   Base URL: https://privateapi.scb.se/nv0101/v1/sokpavar

4. Testar API-anslutning...
🔍 Hämtar kategorier för arbetsställen...
   ✅ XX kategorier hämtade
💾 Sparad: output/kategorier_arbetsstallen.json
   ✅ Test 1 GODKÄND

🎉 SETUP KLART!
```

## Steg 5: Utforska API:et

### 5.1 Studera tillgängliga fält

```bash
# Öppna de sparade filerna:
cat output/kategorier_arbetsstallen.json
cat output/kategorier_foretag.json
```

Detta visar vilka fält och filter som finns tillgängliga.

### 5.2 Besök API-dokumentationen

Öppna i webbläsare:
```
https://privateapi.scb.se/nv0101/v1/sokpavar/help
```

Här finns:
- Fullständig API-dokumentation
- Exempel på queries
- Beskrivning av endpoints
- Filtreringsmöjligheter

## Nästa steg: Implementera datahämtning

De följande metoderna i `scb_private_api.py` behöver implementeras baserat på API-dokumentationen:

### TODO 1: `count_arbetsstallen()`
Räkna antal arbetsställen som matchar filter.

**Viktigt:** Använd alltid denna först för att kontrollera datamängd innan du hämtar!

```python
def count_arbetsstallen(self, filters: Dict) -> Optional[int]:
    # Implementera enligt API-spec
    pass
```

### TODO 2: `get_arbetsstallen()`
Hämta arbetsställen för Västra Götaland.

```python
def get_arbetsstallen(self, filters: Dict, max_rows: int = 2000):
    # Exempel filter för VG län:
    # filters = {
    #     "lan": "14",  # Västra Götaland
    #     "sni": "...", # Branschkod
    #     # etc...
    # }
    pass
```

### TODO 3: `get_foretag()`
Hämta företagsdata.

```python
def get_foretag(self, filters: Dict, max_rows: int = 2000):
    # Implementera enligt API-spec
    pass
```

## Exempel: Hämta data för Göteborg

När metoderna är implementerade, kan du köra något liknande:

```python
from scb_private_api import SCBApiClient, Config, extract_certificate_from_pfx

# Setup
cert_path, key_path = extract_certificate_from_pfx()
api = SCBApiClient(cert_path, key_path)

# Räkna först
count = api.count_arbetsstallen({
    "kommun": "1480"  # Göteborg
})
print(f"Antal arbetsställen i Göteborg: {count}")

# Hämta data om rimligt antal
if count < 10000:
    data = api.get_arbetsstallen({
        "kommun": "1480"
    })
    # Analysera data...
```

## Felsökning

### Fel: "CERT_PASSWORD saknas"
- Kontrollera att miljövariabeln är satt: `echo $SCB_CERT_PASSWORD`
- Starta om terminalen efter att ha satt variabeln

### Fel: "Certifikatfil saknas"
- Kontrollera att PFX-filen ligger i `credentials/`-mappen
- Uppdatera filnamnet i `Config.CERT_PFX_PATH` om nödvändigt

### Fel: "Kunde inte extrahera certifikat"
Alternativ metod med OpenSSL från kommandoraden:

```bash
# Extrahera certifikat
openssl pkcs12 -in credentials/ditt_certifikat.pfx \
    -out credentials/scb_cert.pem -clcerts -nokeys

# Extrahera nyckel
openssl pkcs12 -in credentials/ditt_certifikat.pfx \
    -out credentials/scb_key.pem -nocerts -nodes
```

### HTTP 503 - API nere för underhåll
SCB:s API kan vara nere för planerat underhåll. Försök igen om 30-60 minuter.

### HTTP 400 - Bad Request
- Kontrollera att filtren i din query är korrekta
- Se API-dokumentationen för rätt format

## Säkerhet

⚠️ **VIKTIGT:**

- Lägg **ALDRIG** till `credentials/`-mappen i Git
- Dela **ALDRIG** ditt certifikat eller lösenord
- `.gitignore` är redan konfigurerad för att exkludera:
  - `credentials/`
  - `*.pfx`
  - `*.pem`
  - `*.key`

## Support

- **API-dokumentation:** https://privateapi.scb.se/nv0101/v1/sokpavar/help
- **SCB Support:** Kontakta din API-kontakt på SCB
- **Tekniska problem:** Öppna ett issue i projektet

## API-begränsningar

- **Max rader per request:** 2000
- **Rate limiting:** Scriptet väntar 0.1 sekunder mellan anrop
- **Timeout:** 30 sekunder per request

Vid större datamängder, använd pagination eller dela upp queries.
