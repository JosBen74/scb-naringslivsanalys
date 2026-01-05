"""
Analys av Sveriges industri-län
Jämför antal industri-arbetsställen per län

ANVÄNDNING:
1. Sätt miljövariabel: set SCB_CERT_PASSWORD=ditt_lösenord
2. Kör: python analys_industri_lan.py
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


# ============================================================================
# DATAHÄMTNING (PLACEHOLDER - MÅSTE IMPLEMENTERAS)
# ============================================================================

def hamta_arbetsstallen_per_lan(api: SCBApiClient, lan_kod: str, bransch_koder: list) -> dict:
    """
    Hämta arbetsställen för ett specifikt län och branschkoder

    VIKTIGT: Denna funktion behöver implementeras baserat på SCB:s API-dokumentation!
    Se: https://privateapi.scb.se/nv0101/v1/sokpavar/help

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
        Resultat med antal arbetsställen och eventuell omsättning
    """

    # Skapa query för API
    query = {
        "Arbetsställestatus": "1",  # Verksamma
        "Kategorier": [
            {"Kategori": "Län", "Kod": [lan_kod]},
            {"Kategori": "2-siffrig bransch 1", "Kod": bransch_koder}
        ]
    }

    try:
        # Räkna antal arbetsställen
        antal = api.count_arbetsstallen(query)

        if antal is not None:
            return {
                "antal": antal,
                "namn": SVENSKA_LAN.get(lan_kod, "Okänd")
            }
        else:
            print(f"⚠️ Kunde inte hämta data")
            return {"antal": 0, "namn": SVENSKA_LAN.get(lan_kod, "Okänd")}

    except Exception as e:
        print(f"❌ Fel: {e}")
        return {"antal": 0, "namn": SVENSKA_LAN.get(lan_kod, "Okänd")}


# ============================================================================
# ANALYS OCH VISUALISERING
# ============================================================================

def analysera_alla_lan(api: SCBApiClient) -> pd.DataFrame:
    """
    Hämta och analysera industridata för alla län

    Returns:
    --------
    pd.DataFrame
        DataFrame med resultat per län
    """
    print_separator("HÄMTAR DATA FÖR ALLA LÄN")

    resultat = []

    for lan_kod, lan_namn in SVENSKA_LAN.items():
        print(f"\n📍 Hämtar data för {lan_namn} ({lan_kod})...", end=" ")

        try:
            data = hamta_arbetsstallen_per_lan(api, lan_kod, INDUSTRI_KODER)

            resultat.append({
                "Län_Kod": lan_kod,
                "Län": lan_namn,
                "Antal_Arbetsstallen": data.get("antal", 0)
            })

            print(f"✅ {data.get('antal', 0):,} arbetsställen")

        except Exception as e:
            print(f"❌ Fel: {e}")
            resultat.append({
                "Län_Kod": lan_kod,
                "Län": lan_namn,
                "Antal_Arbetsstallen": 0
            })

    df = pd.DataFrame(resultat)
    df = df.sort_values("Antal_Arbetsstallen", ascending=False)

    return df


def skapa_visualiseringar(df: pd.DataFrame):
    """
    Skapa diagram över industri-län

    Parameters:
    -----------
    df : pd.DataFrame
        Data att visualisera
    """
    print_separator("SKAPAR VISUALISERINGAR")

    # Topp 10 län
    top10 = df.head(10)

    # Stapeldiagram
    plt.figure(figsize=(14, 8))
    colors = ['#d62728' if lan == 'Västra Götaland' else '#1f77b4' for lan in top10['Län']]

    plt.barh(top10['Län'], top10['Antal_Arbetsstallen'], color=colors)
    plt.xlabel('Antal industri-arbetsställen (SNI 10-33)', fontsize=12)
    plt.ylabel('Län', fontsize=12)
    plt.title('Sveriges 10 största industri-län\n(Antal arbetsställen inom tillverkningsindustri)',
              fontsize=14, fontweight='bold')

    # Lägg till värden på staplarna
    for i, (idx, row) in enumerate(top10.iterrows()):
        plt.text(row['Antal_Arbetsstallen'], i, f"  {row['Antal_Arbetsstallen']:,}",
                va='center', fontsize=10)

    plt.tight_layout()
    output_file = SCBConfig.OUTPUT_DIR / "industri_lan_ranking.png"
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"💾 Diagram sparat: {output_file}")
    plt.close()

    # Cirkeldiagram - Topp 5 + Övriga
    plt.figure(figsize=(10, 10))

    top5 = df.head(5)
    ovriga_summa = df.iloc[5:]['Antal_Arbetsstallen'].sum()

    sizes = list(top5['Antal_Arbetsstallen']) + [ovriga_summa]
    labels = list(top5['Län']) + ['Övriga län']
    colors_pie = ['#d62728', '#ff7f0e', '#2ca02c', '#1f77b4', '#9467bd', '#8c564b']

    def autopct_format(pct):
        return f'{pct:.1f}%'

    plt.pie(sizes, labels=labels, autopct=autopct_format, startangle=90, colors=colors_pie)
    plt.title('Fördelning av industri-arbetsställen\n(Topp 5 län + övriga)',
              fontsize=14, fontweight='bold')

    plt.tight_layout()
    output_file2 = SCBConfig.OUTPUT_DIR / "industri_lan_fordelning.png"
    plt.savefig(output_file2, dpi=300, bbox_inches='tight')
    print(f"💾 Diagram sparat: {output_file2}")
    plt.close()


def skriv_rapport(df: pd.DataFrame):
    """
    Skriv ut textrapport

    Parameters:
    -----------
    df : pd.DataFrame
        Data att rapportera
    """
    print_separator("RAPPORT: SVERIGES INDUSTRI-LÄN")

    total = df['Antal_Arbetsstallen'].sum()

    print(f"\n📊 Totalt antal industri-arbetsställen i Sverige: {total:,}")
    print(f"📌 Antal län analyserade: {len(df)}")

    print("\n🏆 TOPP 5 STÖRSTA INDUSTRI-LÄN:")
    print("-" * 60)

    for i, (idx, row) in enumerate(df.head(5).iterrows(), 1):
        andel = (row['Antal_Arbetsstallen'] / total) * 100
        print(f"{i}. {row['Län']:.<25} {row['Antal_Arbetsstallen']:>7,} ({andel:>5.1f}%)")

    print("\n📈 ANALYS:")
    storsta_lan = df.iloc[0]
    print(f"• Sveriges största industri-län är {storsta_lan['Län']}")
    print(f"  med {storsta_lan['Antal_Arbetsstallen']:,} industri-arbetsställen")

    top3_summa = df.head(3)['Antal_Arbetsstallen'].sum()
    top3_andel = (top3_summa / total) * 100
    print(f"\n• De 3 största länen står för {top3_andel:.1f}% av alla industri-arbetsställen")

    # Exportera till CSV och Excel
    csv_file = SCBConfig.OUTPUT_DIR / "industri_lan_data.csv"
    df.to_csv(csv_file, index=False, encoding='utf-8-sig')
    print(f"\n💾 Data exporterad till: {csv_file}")

    try:
        excel_file = SCBConfig.OUTPUT_DIR / "industri_lan_data.xlsx"
        df.to_excel(excel_file, index=False, engine='openpyxl')
        print(f"💾 Data exporterad till: {excel_file}")
    except Exception as e:
        print(f"⚠️  Kunde inte skapa Excel-fil: {e}")


# ============================================================================
# HUVUDPROGRAM
# ============================================================================

def main():
    """Huvudfunktion"""

    print_separator("ANALYS AV SVERIGES INDUSTRI-LÄN")
    print("Tillverkningsindustri (SNI-koder 10-33)")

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
    print("   Baserat på verksamma arbetsställen inom tillverkningsindustri (SNI 10-33)")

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
