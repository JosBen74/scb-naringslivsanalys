"""
Hitta stora arbetsgivare i Göteborg kommun
"""

import os
import sys
from scb_private_api import SCBApiClient, SCBConfig, extract_certificate, print_separator
import pandas as pd

def main():
    print_separator("STORA ARBETSGIVARE I GÖTEBORG KOMMUN")

    # Extrahera certifikat
    cert_path, key_path = extract_certificate()

    # Skapa API-klient
    api = SCBApiClient(cert_path, key_path)

    print("\n🔍 Hämtar stora arbetsgivare i Göteborg...")

    # Query för Göteborg kommun, stora företag
    # Kommunkod för Göteborg: 1480
    query = {
        "Foretagsstatus": "1",  # Verksamma
        "Kategorier": [
            {"Kategori": "SätesKommun", "Kod": ["1480"]},  # Göteborg
        ]
    }

    # Räkna totalt
    antal = api.count_foretag(query)
    print(f"   Totalt {antal:,} företag i Göteborg kommun")

    # Hämta data (max 2000)
    print(f"\n📊 Hämtar företagsdata...")
    foretag_data = api.get_foretag(query, max_rows=2000)

    if not foretag_data:
        print("❌ Kunde inte hämta företagsdata")
        return 1

    print(f"   Hämtade {len(foretag_data):,} företag")

    # Skapa DataFrame
    df = pd.DataFrame(foretag_data)

    # Konvertera storleksklasser till numeriska värden
    storleksklass_varde = {
        '1': 0, '2': 2.5, '3': 7, '4': 14.5, '5': 34.5,
        '6': 74.5, '7': 149.5, '8': 349.5, '9': 749.5,
        '10': 1249.5, '11': 1749.5, '12': 3499.5, '13': 7500,
    }

    def get_mittpunkt(stkl_kod):
        kod = str(stkl_kod).strip()
        return storleksklass_varde.get(kod, 0)

    df['Stkl_numerisk'] = df['Stkl, kod'].apply(get_mittpunkt)

    # Sortera efter storleksklass
    df_sorted = df.sort_values('Stkl_numerisk', ascending=False)

    # Ta topp 30
    top30 = df_sorted.head(30)

    print_separator("TOPP 30 ARBETSGIVARE I GÖTEBORG")
    print(f"\n{'Nr':<4} {'Företagsnamn':<50} {'Anställda':<25} {'Typ':<15}")
    print("-" * 110)

    for i, (idx, row) in enumerate(top30.iterrows(), 1):
        namn = row['Företagsnamn'][:48]
        stkl = row.get('Storleksklass', 'Okänd')[:23]
        privpubl = row.get('Privat/Publikt', 'Okänd')[:13]

        print(f"{i:<4} {namn:<50} {stkl:<25} {privpubl:<15}")

    print_separator()
    print("\n🏆 DE 5 STÖRSTA ARBETSGIVARNA I GÖTEBORG:")
    print()

    for i, (idx, row) in enumerate(top30.head(5).iterrows(), 1):
        namn = row['Företagsnamn']
        stkl = row.get('Storleksklass', 'Okänd')
        orgnr = row.get('OrgNr', '')
        bransch = row.get('Bransch_1', 'Okänd bransch')
        privpubl = row.get('Privat/Publikt', 'Okänd')

        print(f"{i}. {namn}")
        print(f"   Anställda: {stkl}")
        print(f"   Typ: {privpubl}")
        print(f"   Org.nr: {orgnr}")
        print(f"   Bransch: {bransch}")
        print()

    # Sök specifikt efter Göteborg stad/kommun
    print_separator("SÖKNING EFTER 'GÖTEBORG' I NAMN")

    goteborg_matchningar = df_sorted[
        df_sorted['Företagsnamn'].str.contains('GÖTEBORG', case=False, na=False) &
        df_sorted['Företagsnamn'].str.contains('STAD|KOMMUN', case=False, na=False)
    ].head(10)

    if len(goteborg_matchningar) > 0:
        print("\n📍 Hittade:")
        for idx, row in goteborg_matchningar.iterrows():
            print(f"\n• {row['Företagsnamn']}")
            print(f"  Anställda: {row.get('Storleksklass', 'Okänd')}")
            print(f"  Org.nr: {row.get('OrgNr', 'Okänd')}")
            print(f"  Typ: {row.get('Privat/Publikt', 'Okänd')}")
    else:
        print("\n⚠️  'Göteborg kommun' eller 'Göteborg stad' finns INTE i de 2000 hämtade företagen")
        print("   Detta bekräftar att API:ets urval är begränsat och inte komplett!")

    print_separator()

    # Exportera
    output_file = SCBConfig.OUTPUT_DIR / "goteborg_storarbetsgivare.xlsx"
    top30[['Företagsnamn', 'OrgNr', 'Storleksklass', 'Privat/Publikt', 'Bransch_1']].to_excel(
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
