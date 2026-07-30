# Policy metadata configurations & utility functions for premium calculation

POLICY_METRICS = {
    "star_health_comprehensive": {
        "brand": "Star Health",
        "base_rate": 280.0,
        "csr": 99.0,
        "emoji": "⭐",
        "highlights": ["Automatic restoration", "No room rent capping", "Deluxe rooms excluded"]
    },
    "hdfc_ergo_optima_secure": {
        "brand": "HDFC ERGO",
        "base_rate": 360.0,
        "csr": 99.2,
        "emoji": "🏦",
        "highlights": ["2X Secure Benefit", "Protect Benefit", "Zero co-pay"]
    },
    "niva_bupa_reassure_2_0": {
        "brand": "Niva Bupa",
        "base_rate": 310.0,
        "csr": 98.8,
        "emoji": "🟢",
        "highlights": ["ReAssure Forever Benefit", "Lock-in age premium", "Smart Cut rider"]
    },
    "care_health_supreme": {
        "brand": "Care Health",
        "base_rate": 260.0,
        "csr": 97.9,
        "emoji": "🩹",
        "highlights": ["Cumulative Bonus", "No room capping >= 10L", "Wellness discounts"]
    },
    "aditya_birla_activ_health": {
        "brand": "Aditya Birla",
        "base_rate": 330.0,
        "csr": 98.2,
        "emoji": "☀️",
        "highlights": ["Earn 100% HealthReturns", "Chronic care management", "No room rent capping"]
    },
    "icici_lombard_complete_health": {
        "brand": "ICICI Lombard",
        "base_rate": 350.0,
        "csr": 99.1,
        "emoji": "💠",
        "highlights": ["Reset Benefit 100%", "Donor cover included", "No room category capping"]
    },
    "bajaj_allianz_health_guard": {
        "brand": "Bajaj Allianz",
        "base_rate": 290.0,
        "csr": 98.5,
        "emoji": "🛡️",
        "highlights": ["Preventive health checkup", "Co-pay only > 60 Yrs", "Gold plan features"]
    },
    "manipalcigna_prohealth": {
        "brand": "ManipalCigna",
        "base_rate": 320.0,
        "csr": 97.5,
        "emoji": "🌿",
        "highlights": ["Worldwide emergency cover", "Zero co-pay up to 65", "No capping single room"]
    },
    "tata_aig_medicare_premier": {
        "brand": "Tata AIG",
        "base_rate": 370.0,
        "csr": 99.0,
        "emoji": "👔",
        "highlights": ["High-end OPD cover", "Maternity benefit included", "All room categories"]
    },
    "sbi_general_health_edge": {
        "brand": "SBI General",
        "base_rate": 240.0,
        "csr": 96.8,
        "emoji": "🦁",
        "highlights": ["Affordable budget plan", "Wide network hospital coverage", "10% co-payment"]
    }
}


def calculate_premium(age: int, cover_in_lakhs: float, cover_till: int, base_rate: float, yearly: bool) -> float:
    age_factor = (age / 30.0)
    cover_factor = (cover_in_lakhs / 10.0)
    till_factor = (cover_till / 65.0)
    
    monthly = base_rate * age_factor * cover_factor * till_factor
    monthly = max(monthly, 150.0)
    
    if yearly:
        return round(monthly * 12.0 * 0.95, 2)
    return round(monthly, 2)
