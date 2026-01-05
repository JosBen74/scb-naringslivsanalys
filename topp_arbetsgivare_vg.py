"""
Hitta de största privata arbetsgivarna i Västra Götaland
Sorterat efter antal anställda
"""

import os
import sys
from scb_private_api import SCBApiClient, SCBConfig, extract_certificate, print_separator
import pandas as pd

def main():
    print_separator("STÖRSTA PRIVATA ARBETSGIVARE I VÄSTRA GÖTALAND")

    # Extrahera certifikat
    cert_path, key_path = extract_certificate()

    # Skapa API-klient
    api = SCBApiClient(cert_path, key_path)

    print("\n🔍 Hämtar företagsdata för Västra Götaland...")

    # Query för privata företag i Västra Götaland
    query = {
        "Foretagsstatus": "1",  # Verksamma
        "Kategorier": [
            {"Kategori": "SätesLän", "Kod": ["14"]},  # Västra Götaland
            {"Kategori": "Privat/Publikt", "Kod": ["10"]},  # Privat
        ]
    }

    # Räkna först
    antal = api.count_foretag(query)
    print(f"   Totalt {antal:,} privata företag i Västra Götaland")

    # Hämta data (max 2000 st)
    print(f"\n📊 Hämtar företagsdata...")
    foretag_data = api.get_foretag(query, max_rows=2000)

    if not foretag_data:
        print("❌ Kunde inte hämta företagsdata")
        return 1

    print(f"   Hämtade {len(foretag_data):,} företag")

    # Skapa DataFrame
    df = pd.DataFrame(foretag_data)

    # Konvertera storleksklasser till numeriska värden för sortering
    # Storleksklass-koder enligt SCB:
    # 1 = 0 anställda, 2 = 1-4, 3 = 5-9, 4 = 10-19, 5 = 20-49,
    # 6 = 50-99, 7 = 100-199, 8 = 200-499, 9 = 500-999, 10 = 1000+

    storleksklass_varde = {
        '1': (0, 0),
        '2': (1, 4),
        '3': (5, 9),
        '4': (10, 19),
        '5': (20, 49),
        '6': (50, 99),
        '7': (100, 199),
        '8': (200, 499),
        '9': (500, 999),
        '10': (1000, 5000),  # Uppskattat max
    }

    # Beräkna mittpunkt för varje storleksklass
    def get_mittpunkt(stkl_kod):
        kod = str(stkl_kod).strip()
        if kod in storleksklass_varde:
            min_val, max_val = storleksklass_varde[kod]
            return (min_val + max_val) / 2
        return 0

    df['Stkl_numerisk'] = df['Stkl, kod'].apply(get_mittpunkt)

    # Sortera efter storleksklass (approximation av antal anställda)
    df_sorted = df.sort_values('Stkl_numerisk', ascending=False)

    # Ta topp 20 för att visa
    top20 = df_sorted.head(20)

    print_separator("TOPP 20 STÖRSTA PRIVATA ARBETSGIVARE")
    print(f"\n{'Nr':<4} {'Företagsnamn':<45} {'Storleksklass':<20} {'Kommun'}")
    print("-" * 100)

    for i, (idx, row) in enumerate(top20.iterrows(), 1):
        namn = row['Företagsnamn'][:43]
        stkl = row.get('Storleksklass', 'Okänd')
        kommun = row.get('Säteskommun', 'Okänd')

        print(f"{i:<4} {namn:<45} {stkl:<20} {kommun}")

    print_separator()
    print("\n🏆 DE 3 STÖRSTA PRIVATA ARBETSGIVARNA:")
    print()

    for i, (idx, row) in enumerate(top20.head(3).iterrows(), 1):
        namn = row['Företagsnamn']
        stkl = row.get('Storleksklass', 'Okänd')
        kommun = row.get('Säteskommun', 'Okänd')
        orgnr = row.get('OrgNr', '')
        bransch = row.get('Bransch_1', 'Okänd bransch')

        print(f"{i}. {namn}")
        print(f"   Antal anställda: {stkl}")
        print(f"   Kommun: {kommun}")
        print(f"   Org.nr: {orgnr}")
        print(f"   Bransch: {bransch}")
        print()

    print("⚠️  OBS: Antal anställda visas som storleksklasser (intervaller)")
    print("    Exakt antal anställda är inte tillgängligt via API:et")

    # Exportera
    output_file = SCBConfig.OUTPUT_DIR / "topp_arbetsgivare_vg.xlsx"
    top20[['Företagsnamn', 'OrgNr', 'Storleksklass', 'Säteskommun', 'Bransch_1']].to_excel(
        output_file, index=False, engine='openpyxl'
    )
    print(f"\n💾 Resultat exporterat till: {output_file}")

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
