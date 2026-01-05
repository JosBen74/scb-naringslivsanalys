# SCB Näringslivsanalys

Python-projekt för analys av näringslivsstatistik från SCB:s API.

## 🎯 Två alternativ för datahämtning

Detta projekt stödjer **två olika metoder** för att hämta data från SCB:

### Alternativ 1: Öppet API (scb_analys.py) - GRATIS
- ✅ Ingen registrering krävs
- ✅ Öppet tillgängligt för alla
- ⚠️ **Begränsning:** Endast nationell data (inte per kommun/län)
- 📊 Bra för: Översiktsanalys av svenska företag

### Alternativ 2: Privat API (scb_private_api.py) - KRÄVER API-KONTO
- ✅ Regional data (per kommun och län)
- ✅ Mer detaljerad information
- ✅ Perfekt för Västra Götaland-analys
- ⚠️ **Kräver:** API-konto hos SCB och certifikat
- 📊 Bra för: Djupgående regional analys

**Rekommendation:** Börja med Alternativ 1 för att lära dig grunderna. Uppgradera till Alternativ 2 när du behöver regional data.

---

## Beskrivning

Detta projekt hämtar och analyserar företagsdata från Statistiska Centralbyrån (SCB). Projektet innehåller två olika implementations beroende på vilken typ av data du behöver

## Funktioner

- Hämtar företagsdata från SCB:s API
- Analyserar företag per bransch (SNI 2007-koder)
- Analyserar företag per storleksklass (antal anställda)
- Skapar visualiseringar:
  - Stapeldiagram: Företag per bransch
  - Cirkeldiagram: Fördelning per storleksklass
- Exporterar resultat till CSV-filer
- Omfattande logging och felhantering

## Installation

### Krav
- Python 3.8 eller senare
- pip (Python package manager)

### Steg 1: Klona eller ladda ner projektet

```bash
cd scb_naringslivsanalys
```

### Steg 2: Installera beroenden

```bash
pip install -r requirements.txt
```

## Användning

### 📌 Alternativ 1: Öppet API (Nationell data)

```bash
python scb_analys.py
```

**Output:**
- 2 PNG-bilder (bransch- och storleksdiagram)
- 3 CSV-filer (rådata och analyser)
- Sammanfattande statistik i terminalen

**Not:** Detta fungerar ännu inte helt pga API-kompatibilitetsproblem. Använd Alternativ 2 för faktisk datahämtning.

### 📌 Alternativ 2: Privat API (Regional data)

**Kräver setup först! Se:** [SETUP_PRIVAT_API.md](SETUP_PRIVAT_API.md)

```bash
# Sätt lösenord
export SCB_CERT_PASSWORD="ditt_lösenord"

# Kör
python scb_private_api.py
```

**Output:**
- `output/kategorier_arbetsstallen.json` - Tillgängliga fält och kodtabeller
- `output/kategorier_foretag.json` - Företagskategorier
- API-anslutning verifierad och redo för datahämtning

---

## Filstruktur

Scriptet skapar följande filer:

1. **Visualiseringar** (PNG):
   - `foretag_per_bransch.png` - Stapeldiagram över företag per bransch
   - `foretag_per_storlek.png` - Cirkeldiagram över företagsstorlekar

2. **Dataexport** (CSV):
   - `scb_radata_[timestamp].csv` - Rådata från SCB
   - `branschanalys_[timestamp].csv` - Aggregerad branschstatistik
   - `storleksanalys_[timestamp].csv` - Aggregerad storleksstatistik

3. **Konsolutskrift**:
   - Sammanfattande statistik visas i terminalen

## Datastruktur

### SCB API-tabell: FDBR07N

**Dimensioner**:
- **Näringsgren (SNI 2007)**: Standardiserad näringsgrensindelning
  - A = Jordbruk, skogsbruk och fiske
  - B = Utvinning av mineral
  - C = Tillverkning
  - D = Försörjning av el, gas, värme och kyla
  - E = Vattenförsörjning; avloppsrening, etc.
  - F = Byggverksamhet
  - G = Handel; reparation av motorfordon
  - H = Transport och magasinering
  - I = Hotell- och restaurangverksamhet
  - J = Informations- och kommunikationsverksamhet
  - K = Finans- och försäkringsverksamhet
  - L = Fastighetsverksamhet
  - M = Verksamhet inom juridik, ekonomi, vetenskap och teknik
  - N = Uthyrning, fastighetsservice, resetjänster
  - O = Offentlig förvaltning och försvar
  - P = Utbildning
  - Q = Vård och omsorg; sociala tjänster
  - R = Kultur, nöje och fritid
  - S = Annan serviceverksamhet

- **Storleksklass**: Antal anställda
  - 0, 1-4, 5-9, 10-19, 20-49, 50-99, 100-199, 200-499, 500-

- **År**: 2008-2024

## Exempel på output

```
============================================================
SAMMANFATTNING - SVENSK NÄRINGSLIVSSTATISTIK
============================================================

Totalt antal företag: 1,234,567

--- Topp 5 branscher (antal företag) ---
1. G Handel; reparation av motorfordon och motorcyklar: 180,000 företag
2. M Verksamhet inom juridik, ekonomi, vetenskap och teknik: 165,000 företag
3. F Byggverksamhet: 145,000 företag
4. I Hotell- och restaurangverksamhet: 95,000 företag
5. C Tillverkning: 85,000 företag

--- Företag per storleksklass ---
0 anställda: 620,000 (50.2%)
1-4 anställda: 410,000 (33.2%)
5-9 anställda: 120,000 (9.7%)
...
============================================================
```

## Teknisk information

### API-anrop

Projektet använder SCB:s JSON-API med POST-förfrågningar:

```
Endpoint: https://api.scb.se/OV0104/v1/doris/sv/ssd/START/NV/NV0101/FDBR07N
Metod: POST
Format: JSON
```

### Felhantering

- Timeout på API-anrop: 30 sekunder
- Comprehensive logging av alla operationer
- Exceptions för nätverks- och databearbetningsfel

## Begränsningar

- **Geografisk nivå**: Data är på nationell nivå, inte per kommun eller län
  - SCB:s företagsdatabas (FDB) i API:et innehåller tyvärr inte regional dimension
  - För regional företagsdata kan man behöva använda andra SCB-tabeller eller datakällor

## Framtida utökningar

- [ ] Hitta och integrera regional företagsdata (kommun/län) från SCB
- [ ] Lägga till tidsserieanalys (jämföra över år)
- [ ] Detaljerad SNI-kodanalys (2-4 siffriga koder)
- [ ] Excel-export med formatering
- [ ] Interaktiva visualiseringar (Plotly)
- [ ] Webb-dashboard

## Anpassning

### Ändra år

För att hämta data för ett annat år, ändra i `scb_analys.py`:

```python
df = fetch_scb_data(year="2023")  # Ändra till önskat år
```

### Detaljerade SNI-koder

För att hämta mer detaljerade branschkoder (t.ex. 2-siffriga), uppdatera query i `fetch_scb_data()`:

```python
"values": [
    "01", "02", "03", ...  # 2-siffriga SNI-koder
]
```

## Licens

Detta projekt använder öppna data från SCB. SCB:s data är fritt tillgänglig enligt CC0 1.0 Universal (Public Domain).

## Kontakt och support

För frågor om SCB:s API, se: https://www.scb.se/api

## Changelog

### v1.0 (2025-01-19)
- Initial version med nationell företagsstatistik
- Bransch- och storleksanalys
- CSV-export och visualiseringar
