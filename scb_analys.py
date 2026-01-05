"""
SCB Näringslivsanalys
Hämtar och analyserar företagsdata från SCB:s API
"""

import requests
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import json
import logging
from datetime import datetime

# Konfigurera logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# SCB API konfiguration
SCB_API_BASE = "https://api.scb.se/OV0104/v1/doris/sv/ssd"
TABLE_ID = "START/NV/NV0101/FDBR07N"


def fetch_scb_data(year="2024"):
    """
    Hämtar företagsdata från SCB:s API för ett specifikt år

    Args:
        year: Årtal att hämta data för (standard: 2024)

    Returns:
        pandas.DataFrame med företagsdata
    """
    url = f"{SCB_API_BASE}/{TABLE_ID}"

    # SCB API kräver en POST-förfrågan med JSON-query
    # Vi hämtar data för huvudbranscher (1-siffriga SNI-koder) och alla storleksklasser
    query = {
        "query": [
            {
                "code": "SNI2007",
                "selection": {
                    "filter": "vs:SNI2007",
                    "values": [
                        "A", "B", "C", "D", "E", "F", "G", "H", "I",
                        "J", "K", "L", "M", "N", "O", "P", "Q", "R", "S"
                    ]
                }
            },
            {
                "code": "Storleksklass",
                "selection": {
                    "filter": "item",
                    "values": ["SGR0", "SGR1", "SGR2", "SGR3", "SGR4",
                             "SGR5", "SGR6", "SGR7", "SGR8"]
                }
            },
            {
                "code": "Tid",
                "selection": {
                    "filter": "item",
                    "values": [year]
                }
            }
        ],
        "response": {
            "format": "json"
        }
    }

    try:
        logger.info(f"Hämtar data från SCB för år {year}...")
        response = requests.post(url, json=query, timeout=30)
        response.raise_for_status()

        data = response.json()
        logger.info(f"Data hämtad framgångsrikt")

        # Konvertera till DataFrame
        df = parse_scb_response(data)
        return df

    except requests.exceptions.RequestException as e:
        logger.error(f"Fel vid API-anrop: {e}")
        raise
    except json.JSONDecodeError as e:
        logger.error(f"Fel vid JSON-parsning: {e}")
        raise


def parse_scb_response(data):
    """
    Konverterar SCB:s JSON-response till en pandas DataFrame

    Args:
        data: JSON-data från SCB API

    Returns:
        pandas.DataFrame
    """
    # Extrahera kolumnnamn
    columns = [col['text'] for col in data['columns']]

    # Extrahera värden
    rows = []
    for item in data['data']:
        row = item['key'] + [item['values'][0]]
        rows.append(row)

    df = pd.DataFrame(rows, columns=columns + ['Antal företag'])

    # Konvertera antal till numeriskt värde
    df['Antal företag'] = pd.to_numeric(df['Antal företag'])

    logger.info(f"Skapade DataFrame med {len(df)} rader och {len(df.columns)} kolumner")

    return df


def analyze_by_industry(df):
    """
    Analyserar företag per bransch (näringsgren)

    Args:
        df: DataFrame med företagsdata

    Returns:
        DataFrame med summerad statistik per bransch
    """
    industry_stats = df.groupby('näringsgren SNI 2007').agg({
        'Antal företag': 'sum'
    }).sort_values('Antal företag', ascending=False)

    logger.info(f"Analyserade {len(industry_stats)} branscher")

    return industry_stats


def analyze_by_size(df):
    """
    Analyserar företag per storleksklass

    Args:
        df: DataFrame med företagsdata

    Returns:
        DataFrame med summerad statistik per storleksklass
    """
    size_stats = df.groupby('storleksklass. antal anställda').agg({
        'Antal företag': 'sum'
    }).sort_values('Antal företag', ascending=False)

    logger.info(f"Analyserade {len(size_stats)} storleksklasser")

    return size_stats


def create_industry_chart(industry_stats, output_file='foretag_per_bransch.png'):
    """
    Skapar stapeldiagram för företag per bransch

    Args:
        industry_stats: DataFrame med branschstatistik
        output_file: Filnamn för output
    """
    plt.figure(figsize=(12, 8))

    # Använd seaborn för snyggare diagram
    sns.set_style("whitegrid")

    # Skapa stapeldiagram
    ax = industry_stats.plot(kind='barh', legend=False)

    plt.xlabel('Antal företag', fontsize=12)
    plt.ylabel('Näringsgren (SNI 2007)', fontsize=12)
    plt.title('Antal företag per näringsgren i Sverige', fontsize=14, fontweight='bold')

    # Lägg till värden på staplarna
    for i, v in enumerate(industry_stats['Antal företag']):
        ax.text(v, i, f' {v:,.0f}', va='center', fontsize=9)

    plt.tight_layout()
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    logger.info(f"Branschdiagram sparat som {output_file}")
    plt.close()


def create_size_chart(size_stats, output_file='foretag_per_storlek.png'):
    """
    Skapar cirkeldiagram för företag per storleksklass

    Args:
        size_stats: DataFrame med storleksstatistik
        output_file: Filnamn för output
    """
    plt.figure(figsize=(10, 8))

    # Definiera storleksordning
    size_order = ['0', '1-4', '5-9', '10-19', '20-49',
                  '50-99', '100-199', '200-499', '500-']

    # Sortera enligt ordning
    size_stats_sorted = size_stats.reindex(size_order, fill_value=0)

    # Skapa cirkeldiagram
    colors = sns.color_palette('Set3', len(size_stats_sorted))

    plt.pie(size_stats_sorted['Antal företag'],
            labels=size_stats_sorted.index,
            autopct='%1.1f%%',
            startangle=90,
            colors=colors)

    plt.title('Fördelning av företag per storleksklass (antal anställda)',
              fontsize=14, fontweight='bold')

    plt.tight_layout()
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    logger.info(f"Storleksdiagram sparat som {output_file}")
    plt.close()


def export_to_csv(df, industry_stats, size_stats):
    """
    Exporterar data och analys till CSV-filer

    Args:
        df: Rådata
        industry_stats: Branschstatistik
        size_stats: Storleksstatistik
    """
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

    # Exportera rådata
    raw_file = f'scb_radata_{timestamp}.csv'
    df.to_csv(raw_file, index=False, encoding='utf-8-sig')
    logger.info(f"Rådata exporterad till {raw_file}")

    # Exportera branschanalys
    industry_file = f'branschanalys_{timestamp}.csv'
    industry_stats.to_csv(industry_file, encoding='utf-8-sig')
    logger.info(f"Branschanalys exporterad till {industry_file}")

    # Exportera storleksanalys
    size_file = f'storleksanalys_{timestamp}.csv'
    size_stats.to_csv(size_file, encoding='utf-8-sig')
    logger.info(f"Storleksanalys exporterad till {size_file}")


def print_summary(df, industry_stats, size_stats):
    """
    Skriver ut sammanfattande statistik

    Args:
        df: Rådata
        industry_stats: Branschstatistik
        size_stats: Storleksstatistik
    """
    print("\n" + "="*60)
    print("SAMMANFATTNING - SVENSK NÄRINGSLIVSSTATISTIK")
    print("="*60)

    total_companies = df['Antal företag'].sum()
    print(f"\nTotalt antal företag: {total_companies:,}")

    print("\n--- Topp 5 branscher (antal företag) ---")
    for idx, (branch, count) in enumerate(industry_stats.head().iterrows(), 1):
        print(f"{idx}. {branch}: {count['Antal företag']:,} företag")

    print("\n--- Företag per storleksklass ---")
    for size, count in size_stats.iterrows():
        percentage = (count['Antal företag'] / total_companies) * 100
        print(f"{size} anställda: {count['Antal företag']:,} ({percentage:.1f}%)")

    print("\n" + "="*60 + "\n")


def main():
    """
    Huvudfunktion som kör hela analysen
    """
    try:
        # Hämta data
        df = fetch_scb_data(year="2024")

        # Analysera data
        industry_stats = analyze_by_industry(df)
        size_stats = analyze_by_size(df)

        # Skapa visualiseringar
        create_industry_chart(industry_stats)
        create_size_chart(size_stats)

        # Exportera till CSV
        export_to_csv(df, industry_stats, size_stats)

        # Skriv ut sammanfattning
        print_summary(df, industry_stats, size_stats)

        logger.info("Analys slutförd framgångsrikt!")

    except Exception as e:
        logger.error(f"Fel i huvudprogrammet: {e}")
        raise


if __name__ == "__main__":
    main()
