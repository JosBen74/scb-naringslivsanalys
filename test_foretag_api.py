"""
Snabbtest av företags-API med omsättningsdata
"""

import os
import sys
from scb_private_api import SCBApiClient, SCBConfig, extract_certificate

def main():
    print("🔍 Testar företags-API med omsättningsdata...")

    # Extrahera certifikat
    cert_path, key_path = extract_certificate()

    # Skapa API-klient
    api = SCBApiClient(cert_path, key_path)

    # Test 1: Räkna företag i Västra Götaland
    print("\n📊 Test 1: Räkna industriföretag i Västra Götaland...")
    query = {
        "Foretagsstatus": "1",  # Verksamma
        "Kategorier": [
            {"Kategori": "SätesLän", "Kod": ["14"]},  # Västra Götaland (sätes-län för företag)
            {"Kategori": "2-siffrig bransch 1", "Kod": ["10", "11", "12"]}  # Några industrikoder
        ]
    }

    antal = api.count_foretag(query)
    print(f"✅ Antal företag: {antal}")

    # Test 2: Hämta några företag för att se strukturen
    print("\n📊 Test 2: Hämta företagsdata (max 10 st)...")
    foretag_data = api.get_foretag(query, max_rows=10)

    if foretag_data:
        print(f"✅ Hämtade {len(foretag_data)} företag")

        # Visa första företaget
        if len(foretag_data) > 0:
            print("\n📄 Exempel på företagsdata:")
            import json
            foretag = foretag_data[0]

            # Visa alla nycklar
            print(f"\nTillgängliga fält: {list(foretag.keys())}")

            # Kolla om omsättningsdata finns
            oms_fields = [k for k in foretag.keys() if 'oms' in k.lower() or 'Oms' in k]
            print(f"\nOmsättningsfält: {oms_fields}")

            # Visa ett företag helt
            print(f"\nFörsta företaget:")
            print(json.dumps(foretag, indent=2, ensure_ascii=False))
    else:
        print("❌ Kunde inte hämta företagsdata")

    print("\n✅ Test klart!")

if __name__ == "__main__":
    main()
