"""
Analys av Sveriges industri-län baserat på OMSÄTTNING
Jämför läns industriföretag baserat på uppskattad total omsättning

ANVÄNDNING:
1. Sätt miljövariabel: set SCB_CERT_PASSWORD=ditt_lösenord
2. Kör: python analys_industri_lan_omsattning.py

METODIK:
- Hämtar företag (juridiska enheter) istället för arbetsställen
- Använder omsättningsklasser från SCB (kategorisk data)
- Viktar varje företag med mittpunkten i dess omsättningsklass
- Summerar viktad omsättning per län
"""

import os
import sys
import json
from pathlib import Path
from collections import defaultdict
import matplotlib.pyplot as plt
import pandas as pd

# Importera vår API-klient
from scb_private_api import SCBApiClient, SCBConfig, extract_certificate, print_separator


# ============================================================================
# KONFIGURATION
# ============================================================================

# Sveriges län med koder
SVENSKA_LAN = {
    "01": "Stockholm",
    "03": "Uppsala",
    "04": "Södermanland",
    "05": "Östergötland",
    "06": "Jönköping",
    "07": "Kronoberg",
    "08": "Kalmar",
    "09": "Gotland",
    "10": "Blekinge",
    "12": "Skåne",
    "13": "Halland",
    "14": "Västra Götaland",
    "17": "Värmland",
    "18": "Örebro",
    "19": "Västmanland",
    "20": "Dalarna",
    "21": "Gävleborg",
    "22": "Västernorrland",
    "23": "Jämtland",
    "24": "Västerbotten",
    "25": "Norrbotten"
}

# Tillverkningsindustri SNI-koder (10-33)
INDUSTRI_KODER = [str(i).zfill(2) for i in range(10, 34)]

# Omsättningsklasser med viktning (mittpunkt i tkr)
# Baserat på "Omsättningsklass grov" från SCB
OMSATTNINGSKLASS_VIKT = {
    "0": 0.5,           # < 1 tkr
    "1": 250,           # 1 - 499 tkr (mittpunkt: 250)
    "2": 750,           # 500 - 999 tkr
    "3": 2500,          # 1 000 - 4 999 tkr
    "4": 7500,          # 5 000 - 9 999 tkr
    "5": 15000,         # 10 000 - 19 999 tkr
    "6": 35000,         # 20 000 - 49 999 tkr
    "7": 75000,         # 50 000 - 99 999 tkr
    "8": 300000,        # 100 000 - 499 999 tkr (mittpunkt: 300M kr)
    "9": 750000,        # 500 000 - 999 999 tkr (750M kr)
    "10": 3000000,      # 1 000 000 - 4 999 999 tkr (3Md kr)
    "11": 7500000,      # 5 000 000 - 9 999 999 tkr (7.5Md kr)
    "12": 12500000,     # > 9 999 999 tkr (konservativ uppskattning: 12.5Md kr)
}

OMSATTNINGSKLASS_NAMN = {
    "0": "< 1 tkr",
    "1": "1-499 tkr",
    "2": "500-999 tkr",
    "3": "1-5 Mkr",
    "4": "5-10 Mkr",
    "5": "10-20 Mkr",
    "6": "20-50 Mkr",
    "7": "50-100 Mkr",
    "8": "100-500 Mkr",
    "9": "500M-1Md kr",
    "10": "1-5 Md kr",
    "11": "5-10 Md kr",
    "12": "> 10 Md kr",
}


# ============================================================================
# DATAHÄMTNING
# ============================================================================

def hamta_foretag_per_lan(api: SCBApiClient, lan_kod: str, bransch_koder: list) -> dict:
    """
    Hämta företag för ett specifikt län och branschkoder med omsättningsdata

    Parameters:
    -----------
    api : SCBApiClient
        API-klient
    lan_kod : str
        Länkod (ex: "14" för Västra Götaland)
    bransch_koder : list
        Lista med SNI branschkoder

    Returns:
    --------
    dict
        Resultat med företagsfördelning per omsättningsklass
    """

    # Skapa query för API - hämta företag med omsättningsdata
    query = {
        "Foretagsstatus": "1",  # Verksamma företag
        "Kategorier": [
            {"Kategori": "SätesLän", "Kod": [lan_kod]},  # Sätes-län (företagets registrerade län)
            {"Kategori": "2-siffrig bransch 1", "Kod": bransch_koder}
        ]
    }

    try:
        # Räkna totalt antal företag
        antal_foretag = api.count_foretag(query)

        if antal_foretag is None or antal_foretag == 0:
            return {
                "antal_foretag": 0,
                "uppskattad_omsattning": 0,
                "fordelning": {},
                "namn": SVENSKA_LAN.get(lan_kod, "Okänd")
            }

        # Hämta faktisk företagsdata med omsättningsklasser
        # OBS: Detta kan ta tid för stora län!
        foretag_data = api.get_foretag(query, max_rows=min(antal_foretag, 2000))

        if foretag_data is None:
            print(f"⚠️ Kunde inte hämta företagsdata")
            return {
                "antal_foretag": antal_foretag,
                "uppskattad_omsattning": 0,
                "fordelning": {},
                "namn": SVENSKA_LAN.get(lan_kod, "Okänd")
            }

        # Räkna fördelning per omsättningsklass
        omsattning_fordelning = defaultdict(int)
        total_uppskattad_omsattning = 0

        # Hantera både lista och dict-format från API
        foretag_lista = foretag_data if isinstance(foretag_data, list) else foretag_data.get('Items', [])

        for foretag in foretag_lista:
            # Hämta omsättningsklass från API (fältnamn: "Stkl, oms, kod")
            omsattningsklass = foretag.get('Stkl, oms, kod', '0')

            # Ta bort whitespace och konvertera till string
            omsattningsklass = str(omsattningsklass).strip()

            # Räkna företag i denna klass
            omsattning_fordelning[omsattningsklass] += 1

            # Lägg till viktad omsättning
            vikt = OMSATTNINGSKLASS_VIKT.get(omsattningsklass, 0)
            total_uppskattad_omsattning += vikt

        return {
            "antal_foretag": antal_foretag,
            "uppskattad_omsattning": total_uppskattad_omsattning,
            "fordelning": dict(omsattning_fordelning),
            "namn": SVENSKA_LAN.get(lan_kod, "Okänd")
        }

    except Exception as e:
        print(f"❌ Fel: {e}")
        import traceback
        traceback.print_exc()
        return {
            "antal_foretag": 0,
            "uppskattad_omsattning": 0,
            "fordelning": {},
            "namn": SVENSKA_LAN.get(lan_kod, "Okänd")
        }


# ============================================================================
# ANALYS OCH VISUALISERING
# ============================================================================

def analysera_alla_lan(api: SCBApiClient) -> pd.DataFrame:
    """
    Hämta och analysera omsättningsdata för alla län

    Returns:
    --------
    pd.DataFrame
        DataFrame med resultat per län
    """
    print_separator("HÄMTAR OMSÄTTNINGSDATA FÖR ALLA LÄN")
    print("⚠️  OBS: Detta kan ta tid då vi hämtar företagsdata för varje län!")

    resultat = []

    for lan_kod, lan_namn in SVENSKA_LAN.items():
        print(f"\n📍 Hämtar data för {lan_namn} ({lan_kod})...", end=" ")

        try:
            data = hamta_foretag_per_lan(api, lan_kod, INDUSTRI_KODER)

            # Konvertera omsättning från tkr till Mkr för läsbarhet
            omsattning_mkr = data.get("uppskattad_omsattning", 0) / 1000

            resultat.append({
                "Län_Kod": lan_kod,
                "Län": lan_namn,
                "Antal_Företag": data.get("antal_foretag", 0),
                "Uppskattad_Omsättning_Mkr": omsattning_mkr,
                "Fördelning": data.get("fordelning", {})
            })

            print(f"✅ {data.get('antal_foretag', 0):,} företag, ~{omsattning_mkr:,.0f} Mkr")

        except Exception as e:
            print(f"❌ Fel: {e}")
            resultat.append({
                "Län_Kod": lan_kod,
                "Län": lan_namn,
                "Antal_Företag": 0,
                "Uppskattad_Omsättning_Mkr": 0,
                "Fördelning": {}
            })

    df = pd.DataFrame(resultat)
    df = df.sort_values("Uppskattad_Omsättning_Mkr", ascending=False)

    return df


def skapa_visualiseringar(df: pd.DataFrame):
    """
    Skapa diagram över industri-län baserat på omsättning

    Parameters:
    -----------
    df : pd.DataFrame
        Data att visualisera
    """
    print_separator("SKAPAR VISUALISERINGAR")

    # Topp 10 län
    top10 = df.head(10)

    # Stapeldiagram - Omsättning
    plt.figure(figsize=(14, 8))
    colors = ['#d62728' if lan == 'Västra Götaland' else '#1f77b4' for lan in top10['Län']]

    plt.barh(top10['Län'], top10['Uppskattad_Omsättning_Mkr'], color=colors)
    plt.xlabel('Uppskattad omsättning (Mkr)', fontsize=12)
    plt.ylabel('Län', fontsize=12)
    plt.title('Sveriges 10 största industri-län (baserat på omsättning)\\n(Uppskattad total omsättning inom tillverkningsindustri)',
              fontsize=14, fontweight='bold')

    # Lägg till värden på staplarna
    for i, (idx, row) in enumerate(top10.iterrows()):
        omsattning = row['Uppskattad_Omsättning_Mkr']
        plt.text(omsattning, i, f"  {omsattning:,.0f} Mkr",
                va='center', fontsize=10)

    plt.tight_layout()
    output_file = SCBConfig.OUTPUT_DIR / "industri_lan_omsattning_ranking.png"
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"💾 Diagram sparat: {output_file}")
    plt.close()

    # Stapeldiagram - Antal företag
    plt.figure(figsize=(14, 8))

    plt.barh(top10['Län'], top10['Antal_Företag'], color=colors)
    plt.xlabel('Antal industriföretag', fontsize=12)
    plt.ylabel('Län', fontsize=12)
    plt.title('Sveriges 10 största industri-län (antal företag)\\n(Antal juridiska enheter inom tillverkningsindustri)',
              fontsize=14, fontweight='bold')

    for i, (idx, row) in enumerate(top10.iterrows()):
        plt.text(row['Antal_Företag'], i, f"  {row['Antal_Företag']:,}",
                va='center', fontsize=10)

    plt.tight_layout()
    output_file2 = SCBConfig.OUTPUT_DIR / "industri_lan_foretag_ranking.png"
    plt.savefig(output_file2, dpi=300, bbox_inches='tight')
    print(f"💾 Diagram sparat: {output_file2}")
    plt.close()

    # Cirkeldiagram - Omsättningsfördelning
    plt.figure(figsize=(10, 10))

    top5 = df.head(5)
    ovriga_summa = df.iloc[5:]['Uppskattad_Omsättning_Mkr'].sum()

    sizes = list(top5['Uppskattad_Omsättning_Mkr']) + [ovriga_summa]
    labels = list(top5['Län']) + ['Övriga län']
    colors_pie = ['#d62728', '#ff7f0e', '#2ca02c', '#1f77b4', '#9467bd', '#8c564b']

    def autopct_format(pct):
        return f'{pct:.1f}%'

    plt.pie(sizes, labels=labels, autopct=autopct_format, startangle=90, colors=colors_pie)
    plt.title('Fördelning av industriomsättning\\n(Topp 5 län + övriga)',
              fontsize=14, fontweight='bold')

    plt.tight_layout()
    output_file3 = SCBConfig.OUTPUT_DIR / "industri_lan_omsattning_fordelning.png"
    plt.savefig(output_file3, dpi=300, bbox_inches='tight')
    print(f"💾 Diagram sparat: {output_file3}")
    plt.close()


def skriv_rapport(df: pd.DataFrame):
    """
    Skriv ut textrapport

    Parameters:
    -----------
    df : pd.DataFrame
        Data att rapportera
    """
    print_separator("RAPPORT: SVERIGES INDUSTRI-LÄN (OMSÄTTNING)")

    total_omsattning = df['Uppskattad_Omsättning_Mkr'].sum()
    total_foretag = df['Antal_Företag'].sum()

    print(f"\n📊 Total uppskattad omsättning i svensk industri: {total_omsattning:,.0f} Mkr")
    print(f"📊 Totalt antal industriföretag i Sverige: {total_foretag:,}")
    print(f"📌 Antal län analyserade: {len(df)}")

    print("\n🏆 TOPP 5 STÖRSTA INDUSTRI-LÄN (BASERAT PÅ OMSÄTTNING):")
    print("-" * 80)

    for i, (idx, row) in enumerate(df.head(5).iterrows(), 1):
        andel = (row['Uppskattad_Omsättning_Mkr'] / total_omsattning) * 100
        print(f"{i}. {row['Län']:.<25} {row['Uppskattad_Omsättning_Mkr']:>12,.0f} Mkr ({andel:>5.1f}%)")
        print(f"   {'':.<25} {row['Antal_Företag']:>12,} företag")

    print("\n📈 ANALYS:")
    storsta_lan = df.iloc[0]
    print(f"• Sveriges största industri-län (omsättning) är {storsta_lan['Län']}")
    print(f"  med uppskattad omsättning på {storsta_lan['Uppskattad_Omsättning_Mkr']:,.0f} Mkr")
    print(f"  baserat på {storsta_lan['Antal_Företag']:,} industriföretag")

    top3_summa = df.head(3)['Uppskattad_Omsättning_Mkr'].sum()
    top3_andel = (top3_summa / total_omsattning) * 100
    print(f"\n• De 3 största länen står för {top3_andel:.1f}% av total industriomsättning")

    print("\n⚠️  METODIK:")
    print("• Data baseras på FÖRETAG (juridiska enheter), inte arbetsställen")
    print("• Omsättning är UPPSKATTAD baserat på omsättningsklasser från SCB")
    print("• Varje företag viktats med mittpunkten i sin omsättningsklass")
    print("• För högsta klassen (>10 Md kr) används konservativ uppskattning (12.5 Md kr)")

    # Exportera till CSV och Excel
    export_df = df[['Län_Kod', 'Län', 'Antal_Företag', 'Uppskattad_Omsättning_Mkr']].copy()

    csv_file = SCBConfig.OUTPUT_DIR / "industri_lan_omsattning_data.csv"
    export_df.to_csv(csv_file, index=False, encoding='utf-8-sig')
    print(f"\n💾 Data exporterad till: {csv_file}")

    try:
        excel_file = SCBConfig.OUTPUT_DIR / "industri_lan_omsattning_data.xlsx"
        export_df.to_excel(excel_file, index=False, engine='openpyxl')
        print(f"💾 Data exporterad till: {excel_file}")
    except Exception as e:
        print(f"⚠️  Kunde inte skapa Excel-fil: {e}")


# ============================================================================
# HUVUDPROGRAM
# ============================================================================

def main():
    """Huvudfunktion"""

    print_separator("ANALYS AV SVERIGES INDUSTRI-LÄN (OMSÄTTNING)")
    print("Tillverkningsindustri (SNI-koder 10-33)")
    print("Baserat på uppskattad omsättning från omsättningsklasser")

    # Validera konfiguration
    print("\n🔍 Validerar konfiguration...")
    SCBConfig.ensure_directories()
    if not SCBConfig.validate():
        print("\n❌ Konfigurationsfel")
        return 1

    # Extrahera certifikat
    print("\n🔐 Förbereder certifikat...")
    try:
        cert_path, key_path = extract_certificate()
    except Exception as e:
        print(f"\n❌ Certifikatfel: {e}")
        return 1

    # Skapa API-klient
    print("\n🌐 Skapar API-klient...")
    api = SCBApiClient(cert_path, key_path)

    # Hämta och analysera data
    df = analysera_alla_lan(api)

    # Skapa visualiseringar
    skapa_visualiseringar(df)

    # Skriv rapport
    skriv_rapport(df)

    print_separator()
    print("✅ ANALYS KLAR!")
    print(f"\n📂 Resultat sparade i: {SCBConfig.OUTPUT_DIR}")
    print("\n🎉 Data hämtad från SCB:s Företagsregister API")
    print("   Baserat på verksamma företag inom tillverkningsindustri (SNI 10-33)")
    print("   Omsättning uppskattad från omsättningsklasser")

    return 0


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
