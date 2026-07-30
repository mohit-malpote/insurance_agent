import os
import sys
import logging
from typing import List, Dict, Any

# Add project root to sys.path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, BASE_DIR)

from src.ingestion.document_loader import DocumentLoader
from src.ingestion.chunker import DocumentChunker
from src.db.neon_client import NeonClient
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

SAMPLE_POLICIES = [
    {
        "id": "star_health_comprehensive",
        "name": "Star Health Comprehensive Policy",
        "content": """
# STAR HEALTH COMPREHENSIVE INSURANCE POLICY

## Clause 1: Room Rent Capping
No capping on room rent. Single Private Air-Conditioned room is allowed for hospital stay. Deluxe and suite rooms are excluded unless upgraded via add-on rider.

## Clause 2: Pre and Post Hospitalization
Pre-hospitalization medical expenses are covered up to 60 days prior to admission.
Post-hospitalization medical expenses are covered up to 90 days after discharge.

## Clause 3: Pre-Existing Disease (PED) Waiting Period
Pre-existing diseases have a standard waiting period of 36 months (3 years) of continuous coverage.

## Clause 4: Co-Payment Clause
No co-payment for insured individuals below 61 years of age. A 20% co-payment applies if the entry age is 61 years or above.

## Clause 5: Special Features & Add-ons
- Air Ambulance cover up to INR 2,50,000 per policy year.
- Automatic Restoration of Sum Insured up to 100% once per year upon total exhaustion.
- Bariatric Surgery cover after 36 months waiting period up to INR 5,00,000.
        """
    },
    {
        "id": "hdfc_ergo_optima_secure",
        "name": "HDFC ERGO Optima Secure Policy",
        "content": """
# HDFC ERGO OPTIMA SECURE POLICY

## Clause 1: Room Rent & Boarding
No capping on room rent. Choice of any room type up to single private room.

## Clause 2: Pre and Post Hospitalization
Pre-hospitalization expenses covered for 60 days.
Post-hospitalization expenses covered for 180 days (6 months).

## Clause 3: Pre-Existing Disease (PED) Waiting Period
Pre-existing diseases (e.g., Diabetes, Hypertension) covered after 24 months (2 years) of continuous coverage.

## Clause 4: Co-Payment Clause
Zero co-payment across all age groups nationwide.

## Clause 5: Secure & Plus Benefits
- 2X Secure Benefit: Instant 100% extra coverage added on day 1 at no extra cost.
- Protect Benefit: Zero deduction on non-medical expense items (gloves, masks, PPE kits).
        """
    },
    {
        "id": "niva_bupa_reassure_2_0",
        "name": "Niva Bupa ReAssure 2.0 Policy",
        "content": """
# NIVA BUPA REASSURE 2.0 POLICY

## Clause 1: Room Rent Capping
No room rent limit. Covers up to single private room with AC.

## Clause 2: Pre and Post Hospitalization
Pre-hospitalization covered up to 60 days.
Post-hospitalization covered up to 180 days.

## Clause 3: Pre-Existing Disease (PED) Waiting Period
Default 36 months waiting period, reducible to 12 months with the "Smart Cut" rider.

## Clause 4: Co-Payment Clause
No co-payment mandatory. Optional 10% or 20% co-pay can be selected for premium discount.

## Clause 5: ReAssure Forever Benefit
Un-capped lock-in of age based premium until first claim is made. Unlimited reinstatements of sum insured for any illness.
        """
    },
    {
        "id": "care_health_supreme",
        "name": "Care Health Supreme Policy",
        "content": """
# CARE HEALTH SUPREME POLICY

## Clause 1: Room Rent Capping
Single private room cover up to 1% of Sum Insured per day for plans below 10 Lakhs. No capping for plans 10 Lakhs and above.

## Clause 2: Pre and Post Hospitalization
Pre-hospitalization covered for 60 days.
Post-hospitalization covered for 90 days.

## Clause 3: Pre-Existing Disease (PED) Waiting Period
30 months waiting period for pre-existing ailments.

## Clause 4: Co-Payment Clause
Co-pay of 20% applies if insured age is 65 years or above at entry.

## Clause 5: Wellness & Cumulative Bonus
Cumulative Bonus of 50% per claim-free year up to maximum 100% of Sum Insured.
        """
    },
    {
        "id": "aditya_birla_activ_health",
        "name": "Aditya Birla Activ Health Policy",
        "content": """
# ADITYA BIRLA ACTIV HEALTH POLICY

## Clause 1: Room Rent Capping
No room rent capping for Platinum plan. Single private room included.

## Clause 2: Pre and Post Hospitalization
Pre-hospitalization: 60 days.
Post-hospitalization: 180 days.

## Clause 3: Pre-Existing Disease (PED) Waiting Period
36 months (3 years) waiting period. Can be reduced to 24 months for chronic care management.

## Clause 4: Co-Payment Clause
0% co-pay for treatment in zone of enrollment. 20% co-pay applies if treated in higher category zone.

## Clause 5: Health Returns & Fitness Tracker
Earn up to 100% HealthReturns (premium cashback) by tracking active day steps via app.
        """
    },
    {
        "id": "icici_lombard_complete_health",
        "name": "ICICI Lombard Complete Health Policy",
        "content": """
# ICICI LOMBARD COMPLETE HEALTH POLICY

## Clause 1: Room Rent Capping
No room category capping. Actual room charges covered up to sum insured.

## Clause 2: Pre and Post Hospitalization
Pre-hospitalization: 60 days.
Post-hospitalization: 90 days.

## Clause 3: Pre-Existing Disease (PED) Waiting Period
24 months waiting period for pre-existing medical conditions.

## Clause 4: Co-Payment Clause
Zero co-payment.

## Clause 5: Reset Benefit & Donor Cover
Donor expenses covered up to Sum Insured. Reset benefit restores 100% sum insured upon partial or complete exhaustion.
        """
    },
    {
        "id": "bajaj_allianz_health_guard",
        "name": "Bajaj Allianz Health Guard Policy",
        "content": """
# BAJAJ ALLIANZ HEALTH GUARD POLICY

## Clause 1: Room Rent Capping
Single private room capping for Gold plan. Shared room for Silver plan.

## Clause 2: Pre and Post Hospitalization
Pre-hospitalization: 60 days.
Post-hospitalization: 90 days.

## Clause 3: Pre-Existing Disease (PED) Waiting Period
36 months waiting period.

## Clause 4: Co-Payment Clause
20% co-payment if treatment is taken in non-network hospital or entry age > 60 years.

## Clause 5: Preventive Health Checkup
Free annual health checkup for all insured members after each claim-free year.
        """
    },
    {
        "id": "manipalcigna_prohealth",
        "name": "ManipalCigna ProHealth Policy",
        "content": """
# MANIPALCIGNA PROHEALTH POLICY

## Clause 1: Room Rent Capping
No capping on room rent for single private room.

## Clause 2: Pre and Post Hospitalization
Pre-hospitalization: 60 days.
Post-hospitalization: 180 days.

## Clause 3: Pre-Existing Disease (PED) Waiting Period
24 months (2 years) waiting period for specified pre-existing diseases.

## Clause 4: Co-Payment Clause
Zero co-payment up to age 65. 10% co-payment for senior citizens entering above 65 years.

## Clause 5: Worldwide Emergency Cover
Emergency inpatient cover worldwide up to full sum insured.
        """
    },
    {
        "id": "tata_aig_medicare_premier",
        "name": "TATA AIG MediCare Premier Policy",
        "content": """
# TATA AIG MEDICARE PREMIER POLICY

## Clause 1: Room Rent Capping
No room rent limit. All room categories covered including suite rooms.

## Clause 2: Pre and Post Hospitalization
Pre-hospitalization: 90 days.
Post-hospitalization: 180 days.

## Clause 3: Pre-Existing Disease (PED) Waiting Period
24 months waiting period for pre-existing illnesses.

## Clause 4: Co-Payment Clause
Zero co-payment.

## Clause 5: High Value Maternity & Global Cover
Maternity expense covered up to INR 50,000 after 24 months waiting period. High-end OPD cover included.
        """
    },
    {
        "id": "sbi_general_health_edge",
        "name": "SBI General Health Edge Policy",
        "content": """
# SBI GENERAL HEALTH EDGE POLICY

## Clause 1: Room Rent Capping
Room rent capped at 1% of Sum Insured per day for normal rooms, 2% for ICU.

## Clause 2: Pre and Post Hospitalization
Pre-hospitalization: 30 days.
Post-hospitalization: 60 days.

## Clause 3: Pre-Existing Disease (PED) Waiting Period
48 months (4 years) waiting period for pre-existing illnesses.

## Clause 4: Co-Payment Clause
10% co-payment compulsory across all age tiers.

## Clause 5: Affordable Budget Plan
Affordable premium structure designed for tier-2 and tier-3 city coverage with wide network hospital coverage.
        """
    }
]

PDF_POLICIES = [
    {"id": "policy_1", "name": "Digit Glow Plus Term Life Insurance", "filename": "policy_1.pdf"},
    {"id": "policy_2", "name": "Bajaj Life Insurance Term Plan", "filename": "policy_2.pdf"},
    {"id": "policy_3", "name": "LIC New Jeevan Anand", "filename": "policy_3.pdf"},
    {"id": "policy_4", "name": "LIC Nav Jeevan Shree", "filename": "policy_4.pdf"},
    {"id": "policy_5", "name": "LIC New Pension Plus", "filename": "policy_5.pdf"},
    {"id": "policy_6", "name": "LIC New Jeevan Shanti", "filename": "policy_6.pdf"},
    {"id": "policy_7", "name": "LIC Jan Suraksha", "filename": "policy_7.pdf"},
    {"id": "policy_8", "name": "LIC Protection Plus", "filename": "policy_8.pdf"},
    {"id": "policy_9", "name": "LIC Nivesh Plus", "filename": "policy_9.pdf"},
    {"id": "policy_10", "name": "LIC New Jeevan Sathi", "filename": "policy_10.pdf"},
]

def create_sample_policy_files(target_dir: str):
    """Creates local text policy files in data/policies/ directory."""
    os.makedirs(target_dir, exist_ok=True)
    for policy in SAMPLE_POLICIES:
        filename = f"{policy['id']}.txt"
        filepath = os.path.join(target_dir, filename)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(policy["content"].strip())
        logger.info("Created policy file: %s", filepath)

def ingest_all_policies():
    """Ingests all sample policies (both text summaries and PDFs) into active database."""
    policies_dir = os.path.join(BASE_DIR, "data", "policies")
    create_sample_policy_files(policies_dir)

    neon = NeonClient()
    chunker = DocumentChunker(chunk_size=600, chunk_overlap=100)

    # Initialize Schema
    try:
        neon.init_schema()
    except Exception as e:
        logger.warning("DB schema initialization warning: %s", e)

    total_chunks = 0
    
    # 1. Ingest Text Policies
    for policy in SAMPLE_POLICIES:
        filepath = os.path.join(policies_dir, f"{policy['id']}.txt")
        loader = DocumentLoader(file_path=filepath, policy_id=policy["id"], policy_name=policy["name"])
        docs = loader.load()
        chunks = chunker.split_documents(docs)
        
        # Insert into active database
        count = neon.insert_documents(
            docs=chunks,
            policy_id=policy["id"],
            policy_name=policy["name"],
            is_preloaded=True,
            user_session_id="global"
        )
        total_chunks += count
        logger.info("Ingested text policy %s: %d chunks", policy["name"], count)

    # 2. Ingest PDF Policies
    for pdf_policy in PDF_POLICIES:
        filepath = os.path.join(policies_dir, pdf_policy["filename"])
        if os.path.exists(filepath):
            logger.info("Ingesting PDF policy: %s...", pdf_policy["name"])
            loader = DocumentLoader(file_path=filepath, policy_id=pdf_policy["id"], policy_name=pdf_policy["name"])
            try:
                docs = loader.load()
                chunks = chunker.split_documents(docs)
                count = neon.insert_documents(
                    docs=chunks,
                    policy_id=pdf_policy["id"],
                    policy_name=pdf_policy["name"],
                    is_preloaded=True,
                    user_session_id="global"
                )
                total_chunks += count
                logger.info("Ingested PDF policy %s: %d chunks", pdf_policy["name"], count)
            except Exception as pe:
                logger.error("Failed to ingest PDF policy %s: %s", pdf_policy["name"], pe)
        else:
            logger.warning("PDF file not found: %s", filepath)

    logger.info("Ingestion completed! Total %d chunks ingested into database.", total_chunks)

if __name__ == "__main__":
    ingest_all_policies()
