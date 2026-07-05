from dataclasses import dataclass


@dataclass(frozen=True)
class AirportDef:
    code: str
    name: str
    city: str
    country: str
    region: str
    latitude: float
    longitude: float


@dataclass(frozen=True)
class DestinationDef:
    airport_code: str
    name: str
    region: str
    tropical_score: int
    active: bool = True


@dataclass(frozen=True)
class HubDef:
    code: str
    airline: str
    priority: int


SCANDINAVIAN_ORIGINS = ["CPH", "ARN", "OSL"]

HUBS = {
    "AMS": HubDef("AMS", "KLM", 1),
    "CDG": HubDef("CDG", "Air France", 2),
    "CPH": HubDef("CPH", "SAS", 1),
    "ARN": HubDef("ARN", "SAS", 1),
    "OSL": HubDef("OSL", "SAS", 1),
    "NBO": HubDef("NBO", "Kenya Airways", 3),
    "ICN": HubDef("ICN", "Korean Air", 4),
    "ATL": HubDef("ATL", "Delta", 5),
    "JFK": HubDef("JFK", "Delta", 5),
}

AIRPORTS = [
    AirportDef("CPH", "Copenhagen Airport", "Copenhagen", "Denmark", "Scandinavia", 55.618, 12.656),
    AirportDef("ARN", "Stockholm Arlanda Airport", "Stockholm", "Sweden", "Scandinavia", 59.651, 17.919),
    AirportDef("OSL", "Oslo Airport", "Oslo", "Norway", "Scandinavia", 60.193, 11.100),
    AirportDef("AMS", "Amsterdam Schiphol Airport", "Amsterdam", "Netherlands", "Europe hub", 52.310, 4.768),
    AirportDef("CDG", "Paris Charles de Gaulle Airport", "Paris", "France", "Europe hub", 49.009, 2.548),
    AirportDef("NBO", "Jomo Kenyatta International Airport", "Nairobi", "Kenya", "Africa / Indian Ocean", -1.319, 36.928),
    AirportDef("ICN", "Incheon International Airport", "Seoul", "South Korea", "Asia hub", 37.460, 126.440),
    AirportDef("ATL", "Hartsfield-Jackson Atlanta International Airport", "Atlanta", "United States", "North America hub", 33.640, -84.427),
    AirportDef("JFK", "John F. Kennedy International Airport", "New York", "United States", "North America hub", 40.641, -73.778),
    AirportDef("CUR", "Curacao International Airport", "Curacao", "Curacao", "Caribbean", 12.188, -68.959),
    AirportDef("AUA", "Queen Beatrix International Airport", "Oranjestad", "Aruba", "Caribbean", 12.501, -70.015),
    AirportDef("BON", "Flamingo International Airport", "Kralendijk", "Bonaire", "Caribbean", 12.131, -68.268),
    AirportDef("SXM", "Princess Juliana International Airport", "Sint Maarten", "Sint Maarten", "Caribbean", 18.041, -63.109),
    AirportDef("PUJ", "Punta Cana International Airport", "Punta Cana", "Dominican Republic", "Caribbean", 18.567, -68.363),
    AirportDef("CUN", "Cancun International Airport", "Cancun", "Mexico", "Caribbean", 21.036, -86.877),
    AirportDef("SJO", "Juan Santamaria International Airport", "San Jose", "Costa Rica", "Caribbean", 9.998, -84.204),
    AirportDef("ZNZ", "Abeid Amani Karume International Airport", "Zanzibar", "Tanzania", "Africa / Indian Ocean", -6.222, 39.225),
    AirportDef("SEZ", "Seychelles International Airport", "Mahe", "Seychelles", "Africa / Indian Ocean", -4.674, 55.522),
    AirportDef("MRU", "Sir Seewoosagur Ramgoolam International Airport", "Mauritius", "Mauritius", "Africa / Indian Ocean", -20.430, 57.683),
    AirportDef("CPT", "Cape Town International Airport", "Cape Town", "South Africa", "Africa / Indian Ocean", -33.971, 18.602),
    AirportDef("SID", "Amilcar Cabral International Airport", "Sal", "Cape Verde", "Africa / Indian Ocean", 16.741, -22.949),
    AirportDef("RAI", "Nelson Mandela International Airport", "Praia", "Cape Verde", "Africa / Indian Ocean", 14.924, -23.493),
    AirportDef("BKK", "Suvarnabhumi Airport", "Bangkok", "Thailand", "Asia", 13.690, 100.750),
    AirportDef("HKT", "Phuket International Airport", "Phuket", "Thailand", "Asia", 8.113, 98.317),
    AirportDef("KBV", "Krabi International Airport", "Krabi", "Thailand", "Asia", 8.099, 98.986),
    AirportDef("DPS", "Ngurah Rai International Airport", "Bali", "Indonesia", "Asia", -8.748, 115.167),
    AirportDef("SIN", "Singapore Changi Airport", "Singapore", "Singapore", "Asia", 1.364, 103.991),
    AirportDef("KUL", "Kuala Lumpur International Airport", "Kuala Lumpur", "Malaysia", "Asia", 2.745, 101.710),
    AirportDef("MLE", "Velana International Airport", "Male", "Maldives", "Asia", 4.192, 73.529),
]

DESTINATIONS = [
    DestinationDef("CUR", "Curacao", "Caribbean", 96),
    DestinationDef("AUA", "Aruba", "Caribbean", 96),
    DestinationDef("BON", "Bonaire", "Caribbean", 94),
    DestinationDef("SXM", "Sint Maarten", "Caribbean", 94),
    DestinationDef("PUJ", "Punta Cana", "Caribbean", 92),
    DestinationDef("CUN", "Cancun", "Caribbean", 90),
    DestinationDef("SJO", "San Jose, Costa Rica", "Caribbean", 88),
    DestinationDef("ZNZ", "Zanzibar", "Africa / Indian Ocean", 95),
    DestinationDef("SEZ", "Seychelles", "Africa / Indian Ocean", 97),
    DestinationDef("MRU", "Mauritius", "Africa / Indian Ocean", 96),
    DestinationDef("NBO", "Nairobi", "Africa / Indian Ocean", 72),
    DestinationDef("CPT", "Cape Town", "Africa / Indian Ocean", 82),
    DestinationDef("SID", "Cape Verde", "Africa / Indian Ocean", 86),
    DestinationDef("RAI", "Cape Verde / Praia", "Africa / Indian Ocean", 84),
    DestinationDef("BKK", "Bangkok", "Asia", 88),
    DestinationDef("HKT", "Phuket", "Asia", 96),
    DestinationDef("KBV", "Krabi", "Asia", 95),
    DestinationDef("DPS", "Bali", "Asia", 98),
    DestinationDef("SIN", "Singapore", "Asia", 76),
    DestinationDef("KUL", "Kuala Lumpur", "Asia", 82),
    DestinationDef("MLE", "Maldives", "Asia", 99),
]

DESTINATION_BY_CODE = {destination.airport_code: destination for destination in DESTINATIONS}
AIRPORT_BY_CODE = {airport.code: airport for airport in AIRPORTS}
