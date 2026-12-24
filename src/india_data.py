"""Reference market data for Indian states, cities, and residential property factors.

Rates represent approximate 2024-2026 blended average residential apartment prices
(in INR per sq ft) across established neighborhoods in each city.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CityInfo:
    """Metadata and benchmark market rate for an Indian city."""

    name: str
    state: str
    base_rate_sqft: int
    tier: str
    latitude: float
    longitude: float
    has_metro: bool = False


PROPERTY_TYPE_MULTIPLIERS: dict[str, float] = {
    "Apartment": 1.00,
    "Builder Floor": 1.08,
    "Independent House": 1.16,
    "Villa": 1.34,
}

LOCALITY_ZONE_MULTIPLIERS: dict[str, float] = {
    "Prime / Central": 1.35,
    "Mid-Range Residential": 1.00,
    "Suburban / Developing": 0.76,
}

FURNISHING_ADJUSTMENTS: dict[str, float] = {
    "Unfurnished": -0.03,
    "Semi-Furnished": 0.00,
    "Fully Furnished": 0.05,
}

TIER_PARKING_VALUE_LAKHS: dict[str, float] = {
    "Tier 1": 4.5,
    "Tier 2": 2.5,
    "Tier 3": 1.5,
}

TIER_GATED_PREMIUM: dict[str, float] = {
    "Tier 1": 0.08,
    "Tier 2": 0.06,
    "Tier 3": 0.04,
}

TIER_METRO_PREMIUM: dict[str, float] = {
    "Tier 1": 0.08,
    "Tier 2": 0.05,
    "Tier 3": 0.03,
}

PROPERTY_TYPES: tuple[str, ...] = tuple(PROPERTY_TYPE_MULTIPLIERS.keys())
LOCALITY_ZONES: tuple[str, ...] = tuple(LOCALITY_ZONE_MULTIPLIERS.keys())
FURNISHING_OPTIONS: tuple[str, ...] = tuple(FURNISHING_ADJUSTMENTS.keys())

CITIES: tuple[CityInfo, ...] = (
    # Andhra Pradesh
    CityInfo("Visakhapatnam", "Andhra Pradesh", 5400, "Tier 2", 17.69, 83.22, False),
    CityInfo("Vijayawada", "Andhra Pradesh", 4900, "Tier 2", 16.51, 80.65, False),
    CityInfo("Tirupati", "Andhra Pradesh", 4400, "Tier 3", 13.63, 79.42, False),
    CityInfo("Guntur", "Andhra Pradesh", 3900, "Tier 3", 16.31, 80.44, False),
    CityInfo("Nellore", "Andhra Pradesh", 3500, "Tier 3", 14.44, 79.99, False),
    # Arunachal Pradesh
    CityInfo("Itanagar", "Arunachal Pradesh", 3600, "Tier 3", 27.08, 93.61, False),
    CityInfo("Naharlagun", "Arunachal Pradesh", 3300, "Tier 3", 27.10, 93.69, False),
    CityInfo("Pasighat", "Arunachal Pradesh", 2900, "Tier 3", 28.07, 95.33, False),
    # Assam
    CityInfo("Guwahati", "Assam", 4900, "Tier 2", 26.14, 91.74, False),
    CityInfo("Silchar", "Assam", 3400, "Tier 3", 24.83, 92.78, False),
    CityInfo("Dibrugarh", "Assam", 3300, "Tier 3", 27.47, 94.91, False),
    CityInfo("Jorhat", "Assam", 3100, "Tier 3", 26.76, 94.22, False),
    # Bihar
    CityInfo("Patna", "Bihar", 5200, "Tier 2", 25.59, 85.14, False),
    CityInfo("Muzaffarpur", "Bihar", 3400, "Tier 3", 26.12, 85.39, False),
    CityInfo("Gaya", "Bihar", 3200, "Tier 3", 24.80, 85.00, False),
    CityInfo("Bhagalpur", "Bihar", 3100, "Tier 3", 25.24, 86.98, False),
    # Chandigarh (UT)
    CityInfo("Chandigarh", "Chandigarh", 8200, "Tier 2", 30.73, 76.78, False),
    # Chhattisgarh
    CityInfo("Raipur", "Chhattisgarh", 4100, "Tier 2", 21.25, 81.63, False),
    CityInfo("Bilaspur", "Chhattisgarh", 3300, "Tier 3", 22.08, 82.14, False),
    CityInfo("Bhilai", "Chhattisgarh", 3200, "Tier 3", 21.19, 81.35, False),
    CityInfo("Korba", "Chhattisgarh", 2900, "Tier 3", 22.36, 82.75, False),
    # Delhi (NCT)
    CityInfo("South Delhi", "Delhi", 24000, "Tier 1", 28.53, 77.21, True),
    CityInfo("New Delhi", "Delhi", 17500, "Tier 1", 28.61, 77.21, True),
    CityInfo("Dwarka", "Delhi", 12500, "Tier 1", 28.59, 77.04, True),
    CityInfo("Rohini", "Delhi", 11500, "Tier 1", 28.74, 77.07, True),
    CityInfo("East Delhi", "Delhi", 10200, "Tier 1", 28.65, 77.29, True),
    # Goa
    CityInfo("Panaji", "Goa", 11500, "Tier 2", 15.50, 73.83, False),
    CityInfo("Mapusa", "Goa", 9000, "Tier 2", 15.59, 73.81, False),
    CityInfo("Margao", "Goa", 8200, "Tier 2", 15.27, 73.96, False),
    CityInfo("Vasco da Gama", "Goa", 7400, "Tier 3", 15.40, 73.81, False),
    # Gujarat
    CityInfo("Ahmedabad", "Gujarat", 5800, "Tier 1", 23.02, 72.57, True),
    CityInfo("Gandhinagar", "Gujarat", 5600, "Tier 2", 23.22, 72.64, True),
    CityInfo("Surat", "Gujarat", 5100, "Tier 2", 21.17, 72.83, False),
    CityInfo("Vadodara", "Gujarat", 4600, "Tier 2", 22.31, 73.18, False),
    CityInfo("Rajkot", "Gujarat", 4200, "Tier 2", 22.30, 70.80, False),
    # Haryana
    CityInfo("Gurugram", "Haryana", 14200, "Tier 1", 28.46, 77.03, True),
    CityInfo("Panchkula", "Haryana", 7800, "Tier 2", 30.69, 76.86, False),
    CityInfo("Faridabad", "Haryana", 7200, "Tier 2", 28.41, 77.32, True),
    CityInfo("Sonipat", "Haryana", 5400, "Tier 3", 28.99, 77.02, False),
    CityInfo("Karnal", "Haryana", 4300, "Tier 3", 29.69, 76.99, False),
    # Himachal Pradesh
    CityInfo("Shimla", "Himachal Pradesh", 7200, "Tier 2", 31.10, 77.17, False),
    CityInfo("Dharamshala", "Himachal Pradesh", 5400, "Tier 3", 32.22, 76.32, False),
    CityInfo("Solan", "Himachal Pradesh", 4800, "Tier 3", 30.90, 77.10, False),
    CityInfo("Mandi", "Himachal Pradesh", 4100, "Tier 3", 31.71, 76.93, False),
    # Jammu & Kashmir (UT)
    CityInfo("Srinagar", "Jammu & Kashmir", 5200, "Tier 2", 34.08, 74.80, False),
    CityInfo("Jammu", "Jammu & Kashmir", 4400, "Tier 2", 32.73, 74.86, False),
    CityInfo("Anantnag", "Jammu & Kashmir", 3500, "Tier 3", 33.73, 75.15, False),
    # Jharkhand
    CityInfo("Ranchi", "Jharkhand", 4600, "Tier 2", 23.34, 85.31, False),
    CityInfo("Jamshedpur", "Jharkhand", 4500, "Tier 2", 22.80, 86.20, False),
    CityInfo("Dhanbad", "Jharkhand", 3600, "Tier 3", 23.80, 86.43, False),
    CityInfo("Bokaro", "Jharkhand", 3400, "Tier 3", 23.67, 86.15, False),
    # Karnataka
    CityInfo("Bengaluru", "Karnataka", 10800, "Tier 1", 12.97, 77.59, True),
    CityInfo("Mangaluru", "Karnataka", 5800, "Tier 2", 12.91, 74.86, False),
    CityInfo("Mysuru", "Karnataka", 5600, "Tier 2", 12.30, 76.64, False),
    CityInfo("Hubballi-Dharwad", "Karnataka", 4300, "Tier 2", 15.36, 75.12, False),
    CityInfo("Belagavi", "Karnataka", 4100, "Tier 3", 15.85, 74.50, False),
    # Kerala
    CityInfo("Kochi", "Kerala", 6100, "Tier 2", 9.93, 76.27, True),
    CityInfo("Thiruvananthapuram", "Kerala", 5600, "Tier 2", 8.52, 76.94, False),
    CityInfo("Kozhikode", "Kerala", 5200, "Tier 2", 11.26, 75.78, False),
    CityInfo("Thrissur", "Kerala", 4600, "Tier 3", 10.53, 76.21, False),
    CityInfo("Kottayam", "Kerala", 4300, "Tier 3", 9.59, 76.52, False),
    # Madhya Pradesh
    CityInfo("Indore", "Madhya Pradesh", 5200, "Tier 2", 22.72, 75.86, False),
    CityInfo("Bhopal", "Madhya Pradesh", 4400, "Tier 2", 23.26, 77.41, False),
    CityInfo("Gwalior", "Madhya Pradesh", 3700, "Tier 3", 26.22, 78.18, False),
    CityInfo("Jabalpur", "Madhya Pradesh", 3500, "Tier 3", 23.18, 79.99, False),
    CityInfo("Ujjain", "Madhya Pradesh", 3400, "Tier 3", 23.18, 75.78, False),
    # Maharashtra
    CityInfo("Mumbai", "Maharashtra", 26500, "Tier 1", 19.08, 72.88, True),
    CityInfo("Thane", "Maharashtra", 13500, "Tier 1", 19.22, 72.98, True),
    CityInfo("Navi Mumbai", "Maharashtra", 12800, "Tier 1", 19.03, 73.03, True),
    CityInfo("Pune", "Maharashtra", 9100, "Tier 1", 18.52, 73.86, True),
    CityInfo("Nagpur", "Maharashtra", 5400, "Tier 2", 21.15, 79.09, True),
    CityInfo("Nashik", "Maharashtra", 4800, "Tier 2", 20.00, 73.79, False),
    # Manipur
    CityInfo("Imphal", "Manipur", 3800, "Tier 3", 24.82, 93.94, False),
    CityInfo("Thoubal", "Manipur", 2900, "Tier 3", 24.64, 94.00, False),
    # Meghalaya
    CityInfo("Shillong", "Meghalaya", 5400, "Tier 3", 25.58, 91.89, False),
    CityInfo("Tura", "Meghalaya", 3300, "Tier 3", 25.51, 90.22, False),
    # Mizoram
    CityInfo("Aizawl", "Mizoram", 4500, "Tier 3", 23.73, 92.72, False),
    CityInfo("Lunglei", "Mizoram", 3100, "Tier 3", 22.89, 92.73, False),
    # Nagaland
    CityInfo("Kohima", "Nagaland", 4300, "Tier 3", 25.67, 94.11, False),
    CityInfo("Dimapur", "Nagaland", 3900, "Tier 3", 25.91, 93.73, False),
    # Odisha
    CityInfo("Bhubaneswar", "Odisha", 5800, "Tier 2", 20.30, 85.82, False),
    CityInfo("Puri", "Odisha", 5100, "Tier 3", 19.81, 85.83, False),
    CityInfo("Cuttack", "Odisha", 4400, "Tier 2", 20.46, 85.88, False),
    CityInfo("Rourkela", "Odisha", 3600, "Tier 3", 22.26, 84.85, False),
    # Puducherry (UT)
    CityInfo("Puducherry", "Puducherry", 6200, "Tier 2", 11.94, 79.81, False),
    CityInfo("Karaikal", "Puducherry", 3600, "Tier 3", 10.93, 79.84, False),
    # Punjab
    CityInfo("Mohali", "Punjab", 7200, "Tier 2", 30.70, 76.72, False),
    CityInfo("Ludhiana", "Punjab", 4900, "Tier 2", 30.90, 75.86, False),
    CityInfo("Amritsar", "Punjab", 4500, "Tier 2", 31.63, 74.87, False),
    CityInfo("Jalandhar", "Punjab", 4200, "Tier 2", 31.33, 75.58, False),
    CityInfo("Patiala", "Punjab", 3900, "Tier 3", 30.34, 76.39, False),
    # Rajasthan
    CityInfo("Jaipur", "Rajasthan", 5300, "Tier 2", 26.91, 75.79, True),
    CityInfo("Udaipur", "Rajasthan", 5100, "Tier 2", 24.59, 73.71, False),
    CityInfo("Jodhpur", "Rajasthan", 4300, "Tier 2", 26.24, 73.02, False),
    CityInfo("Kota", "Rajasthan", 3900, "Tier 2", 25.21, 75.86, False),
    CityInfo("Ajmer", "Rajasthan", 3700, "Tier 3", 26.45, 74.64, False),
    # Sikkim
    CityInfo("Gangtok", "Sikkim", 5800, "Tier 3", 27.33, 88.61, False),
    CityInfo("Namchi", "Sikkim", 3900, "Tier 3", 27.17, 88.36, False),
    # Tamil Nadu
    CityInfo("Chennai", "Tamil Nadu", 8800, "Tier 1", 13.08, 80.27, True),
    CityInfo("Coimbatore", "Tamil Nadu", 5900, "Tier 2", 11.02, 76.96, False),
    CityInfo("Madurai", "Tamil Nadu", 4600, "Tier 2", 9.93, 78.12, False),
    CityInfo("Tiruchirappalli", "Tamil Nadu", 4400, "Tier 2", 10.79, 78.70, False),
    CityInfo("Salem", "Tamil Nadu", 4100, "Tier 3", 11.66, 78.15, False),
    # Telangana
    CityInfo("Hyderabad", "Telangana", 8400, "Tier 1", 17.39, 78.49, True),
    CityInfo("Warangal", "Telangana", 4200, "Tier 2", 17.97, 79.59, False),
    CityInfo("Nizamabad", "Telangana", 3500, "Tier 3", 18.67, 78.09, False),
    CityInfo("Khammam", "Telangana", 3400, "Tier 3", 17.25, 80.15, False),
    # Tripura
    CityInfo("Agartala", "Tripura", 4100, "Tier 3", 23.83, 91.29, False),
    CityInfo("Udaipur (Tripura)", "Tripura", 2900, "Tier 3", 23.53, 91.49, False),
    # Uttar Pradesh
    CityInfo("Noida", "Uttar Pradesh", 8900, "Tier 1", 28.54, 77.39, True),
    CityInfo("Greater Noida", "Uttar Pradesh", 6400, "Tier 2", 28.47, 77.50, True),
    CityInfo("Ghaziabad", "Uttar Pradesh", 6200, "Tier 2", 28.67, 77.45, True),
    CityInfo("Lucknow", "Uttar Pradesh", 5600, "Tier 2", 26.85, 80.95, True),
    CityInfo("Varanasi", "Uttar Pradesh", 5100, "Tier 2", 25.32, 82.97, False),
    CityInfo("Kanpur", "Uttar Pradesh", 4400, "Tier 2", 26.45, 80.33, True),
    CityInfo("Agra", "Uttar Pradesh", 4300, "Tier 2", 27.18, 78.01, True),
    # Uttarakhand
    CityInfo("Dehradun", "Uttarakhand", 6400, "Tier 2", 30.32, 78.03, False),
    CityInfo("Rishikesh", "Uttarakhand", 5800, "Tier 3", 30.09, 78.27, False),
    CityInfo("Haridwar", "Uttarakhand", 4600, "Tier 3", 29.95, 78.16, False),
    CityInfo("Haldwani", "Uttarakhand", 4400, "Tier 3", 29.22, 79.51, False),
    # West Bengal
    CityInfo("Kolkata", "West Bengal", 6900, "Tier 1", 22.57, 88.36, True),
    CityInfo("Howrah", "West Bengal", 5100, "Tier 2", 22.59, 88.26, False),
    CityInfo("Siliguri", "West Bengal", 4400, "Tier 2", 26.73, 88.40, False),
    CityInfo("Durgapur", "West Bengal", 3600, "Tier 3", 23.52, 87.31, False),
    CityInfo("Asansol", "West Bengal", 3500, "Tier 3", 23.67, 86.95, False),
)

CITY_LOOKUP: dict[tuple[str, str], CityInfo] = {
    (city.state, city.name): city for city in CITIES
}

STATES_AND_CITIES: dict[str, list[CityInfo]] = {}
for _city in CITIES:
    STATES_AND_CITIES.setdefault(_city.state, []).append(_city)

STATES_AND_CITIES = {
    state: sorted(city_list, key=lambda item: item.name)
    for state, city_list in sorted(STATES_AND_CITIES.items())
}

STATES: tuple[str, ...] = tuple(STATES_AND_CITIES.keys())


def get_city_info(state: str, city: str) -> CityInfo | None:
    """Look up city metadata for a given Indian state and city pair."""
    return CITY_LOOKUP.get((state, city))


def estimate_base_price_lakhs(
    city_info: CityInfo,
    property_type: str,
    locality_zone: str,
    area_sqft: float,
    bhk: int,
    bathrooms: int,
    property_age: int,
    furnishing: str,
    floor_number: int,
    parking_spaces: int,
    gated_community: bool,
    near_metro: bool,
) -> float:
    """Compute realistic baseline Indian house price in INR Lakhs from market factors.

    Primary location and structure multipliers scale the city's benchmark ₹/sq ft rate,
    while secondary amenities combine additively (centered around a typical modern
    semi-furnished home) to avoid unrealistic exponential compounding.
    """
    type_mult = PROPERTY_TYPE_MULTIPLIERS[property_type]
    zone_mult = LOCALITY_ZONE_MULTIPLIERS[locality_zone]

    # Additive adjustment centered on a typical 4-5 yr old semi-furnished 2-bath home
    adj = 0.0

    # Furnishing (centered near Semi-Furnished = 0%)
    adj += FURNISHING_ADJUSTMENTS[furnishing]

    # Age depreciation curve relative to a 5-year-old resale home
    if property_age <= 5:
        adj += (5 - property_age) * 0.008  # up to +4% for brand-new
    else:
        adj -= min(0.26, (property_age - 5) * 0.009)

    # Floor preference applies primarily to multi-storey apartments
    if property_type == "Apartment":
        if floor_number == 0:
            adj -= 0.03
        elif floor_number > 4:
            adj += min(0.05, (floor_number - 4) * 0.003)

    # Extra bathrooms relative to typical 2-bath home
    adj += max(-0.02, min(0.05, (bathrooms - 2) * 0.012))

    # Layout spaciousness adjustment
    sqft_per_bhk = area_sqft / max(bhk, 1)
    if sqft_per_bhk < 380:
        adj -= 0.04
    elif sqft_per_bhk > 750:
        adj += 0.03

    # Amenities (gated society & metro connectivity)
    if gated_community:
        adj += TIER_GATED_PREMIUM[city_info.tier] * 0.65
    if near_metro:
        adj += TIER_METRO_PREMIUM[city_info.tier] * 0.65

    feature_factor = max(0.68, min(1.32, 1.0 + adj))
    effective_rate = city_info.base_rate_sqft * type_mult * zone_mult * feature_factor

    parking_lakhs = parking_spaces * TIER_PARKING_VALUE_LAKHS[city_info.tier]
    total_lakhs = (effective_rate * area_sqft) / 100_000.0 + parking_lakhs
    return max(8.0, total_lakhs)
