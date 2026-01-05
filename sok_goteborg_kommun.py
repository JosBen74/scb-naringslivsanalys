"""
Sök specifikt efter Göteborg och andra stora kommuner
"""

import os
import sys
from scb_private_api import SCBApiClient, SCBConfig, extract_certificate, print_separator

def main():
    print_separator("SÖK EFTER STORA KOMMUNER I VÄSTRA GÖTALAND")

    # Extrahera certifikat
    cert_path, key_path = extract_certificate()

    # Skapa API-klient
    api = SCBApiClient(cert_path, key_path)

    # Sök efter specifika kommuner
    stora_kommuner = [
        ("1480", "Göteborg"),
        ("1481", "Mölndal"),
        ("1482", "Kungälv"),
        ("1484", "Lysekil"),
        ("1485", "Uddevalla"),
        ("1462", "Vara"),
        ("1463", "Götene"),
        ("1465", "Falköping"),
        ("1466", "Herrljunga"),
        ("1470", "Härryda"),
    ]

    print("\n🔍 Söker efter stora kommuner i Västra Götaland...\n")

    for kommunkod, kommunnamn in stora_kommuner:
        # Sök efter kommunen som företag
        query = {
            "Foretagsstatus": "Samtliga",
            "variabler": [
                {
                    "Varde1": f"{kommunnamn.upper()} KOMMUN",
                    "Varde2": "",
                    "Operator": "Innehaller",
                    "Variabel": "Företagsnamn"
                }
            ]
        }

        try:
            antal = api.count_foretag(query)

            if antal and antal > 0:
                print(f"📍 {kommunnamn} kommun:")
                print(f"   Antal matchningar: {antal}")

                # Hämta företagsinformation
                data = api.get_foretag(query, max_rows=5)

                if data:
                    for foretag in data:
                        if kommunnamn.upper() in foretag.get('Företagsnamn', '').upper():
                            print(f"   • {foretag.get('Företagsnamn', 'N/A')}")
                            print(f"     Anställda: {foretag.get('Storleksklass', 'N/A')}")
                            print(f"     Org.nr: {foretag.get('OrgNr', 'N/A')}")
                            print(f"     Kommun: {foretag.get('Säteskommun', 'N/A')}")
                            break
                print()
            else:
                print(f"❌ {kommunnamn} kommun: Ingen matchning")

        except Exception as e:
            print(f"❌ Fel vid sökning efter {kommunnamn}: {e}")

    # Sök även efter Region Västra Götaland (stor arbetsgivare)
    print_separator("REGION VÄSTRA GÖTALAND")

    query_region = {
        "Foretagsstatus": "Samtliga",
        "variabler": [
            {
                "Varde1": "REGION VÄSTRA GÖTALAND",
                "Varde2": "",
                "Operator": "Innehaller",
                "Variabel": "Företagsnamn"
            }
        ]
    }

    try:
        antal_region = api.count_foretag(query_region)
        print(f"\n📍 Antal matchningar för 'Region Västra Götaland': {antal_region}")

        if antal_region and antal_region > 0:
            data_region = api.get_foretag(query_region, max_rows=10)

            if data_region:
                print("\nHittade:")
                for foretag in data_region:
                    print(f"\n• {foretag.get('Företagsnamn', 'N/A')}")
                    print(f"  Anställda: {foretag.get('Storleksklass', 'N/A')}")
                    print(f"  Org.nr: {foretag.get('OrgNr', 'N/A')}")
                    print(f"  Typ: {foretag.get('Privat/Publikt', 'N/A')}")
    except Exception as e:
        print(f"❌ Fel vid sökning: {e}")

    print_separator()
    print("\n💡 SLUTSATS:")
    print("   API:ets begränsning till 2000 slumpmässiga företag innebär att")
    print("   stora arbetsgivare som Göteborg kommun kan saknas i resultatet.")
    print("   För komplett analys krävs riktad sökning eller större urval.")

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
