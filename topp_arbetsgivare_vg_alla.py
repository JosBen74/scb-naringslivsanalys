"""
Hitta de största arbetsgivarna i Västra Götaland (ALLA företag, inkl publika)
Sorterat efter antal anställda
"""

import os
import sys
from scb_private_api import SCBApiClient, SCBConfig, extract_certificate, print_separator
import pandas as pd

def main():
    print_separator("STÖRSTA ARBETSGIVARE I VÄSTRA GÖTALAND (ALLA)")

    # Extrahera certifikat
    cert_path, key_path = extract_certificate()

    # Skapa API-klient
    api = SCBApiClient(cert_path, key_path)

    print("\n🔍 Hämtar företagsdata för Västra Götaland...")

    # Query för ALLA företag i Västra Götaland (ingen filter på privat/publikt)
    query = {
        "Foretagsstatus": "1",  # Verksamma
        "Kategorier": [
            {"Kategori": "SätesLän", "Kod": ["14"]},  # Västra Götaland
        ]
    }

    # Räkna först
    antal = api.count_foretag(query)
    print(f"   Totalt {antal:,} företag i Västra Götaland")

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
        '10': (1000, 1499),
        '11': (1500, 1999),
        '12': (2000, 4999),
        '13': (5000, 10000),
    }

    # Beräkna mittpunkt för varje storleksklass
    def get_mittpunkt(stkl_kod):
        kod = str(stkl_kod).strip()
        if kod in storleksklass_varde:
            min_val, max_val = storleksklass_varde[kod]
            return (min_val + max_val) / 2
        return 0

    df['Stkl_numerisk'] = df['Stkl, kod'].apply(get_mittpunkt)

    # Sortera efter storleksklass
    df_sorted = df.sort_values('Stkl_numerisk', ascending=False)

    # Ta topp 30 för att visa
    top30 = df_sorted.head(30)

    print_separator("TOPP 30 STÖRSTA ARBETSGIVARE (ALLA FÖRETAG)")
    print(f"\n{'Nr':<4} {'Företagsnamn':<50} {'Storleksklass':<25} {'Typ':<10}")
    print("-" * 110)

    for i, (idx, row) in enumerate(top30.iterrows(), 1):
        namn = row['Företagsnamn'][:48]
        stkl = row.get('Storleksklass', 'Okänd')[:23]
        privpubl = row.get('Privat/Publikt', 'Okänd')[:8]

        print(f"{i:<4} {namn:<50} {stkl:<25} {privpubl:<10}")

    print_separator()
    print("\n🏆 DE 10 STÖRSTA ARBETSGIVARNA:")
    print()

    for i, (idx, row) in enumerate(top30.head(10).iterrows(), 1):
        namn = row['Företagsnamn']
        stkl = row.get('Storleksklass', 'Okänd')
        kommun = row.get('Säteskommun', 'Okänd')
        orgnr = row.get('OrgNr', '')
        bransch = row.get('Bransch_1', 'Okänd bransch')
        privpubl = row.get('Privat/Publikt', 'Okänd')

        print(f"{i}. {namn}")
        print(f"   Antal anställda: {stkl}")
        print(f"   Typ: {privpubl}")
        print(f"   Kommun: {kommun}")
        print(f"   Org.nr: {orgnr}")
        print(f"   Bransch: {bransch}")
        print()

    # Sök specifikt efter Volvo, SKF etc
    print_separator("SÖKNING EFTER SPECIFIKA FÖRETAG")

    sokning = ['VOLVO', 'SKF', 'ERICSSON', 'SAAB']

    for sokord in sokning:
        print(f"\n🔍 Söker efter '{sokord}':")
        matchande = df_sorted[df_sorted['Företagsnamn'].str.contains(sokord, case=False, na=False)].head(5)

        if len(matchande) > 0:
            for idx, row in matchande.iterrows():
                print(f"   • {row['Företagsnamn']}")
                print(f"     {row.get('Storleksklass', 'Okänd')} | {row.get('Privat/Publikt', 'Okänd')}")
        else:
            print(f"   Inga matchningar i de {len(df):,} hämtade företagen")

    print_separator()
    print("⚠️  OBS: API:et returnerar max 2000 företag åt gången")
    print(f"    Av totalt {antal:,} företag i Västra Götaland")
    print("    Vissa stora företag kan saknas i urvalet")

    # Exportera
    output_file = SCBConfig.OUTPUT_DIR / "topp_arbetsgivare_vg_alla.xlsx"
    top30[['Företagsnamn', 'OrgNr', 'Storleksklass', 'Privat/Publikt', 'Säteskommun', 'Bransch_1']].to_excel(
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
