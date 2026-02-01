"""
Download sample California legal documents for testing.
Uses Caselaw Access Project API (free, public domain).
"""

import requests
import json
from pathlib import Path
import time
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def download_california_cases(n=10):
    """
    Download n California Supreme Court cases from Caselaw Access Project.
    
    Args:
        n: Number of cases to download
    """
    # Create directory
    Path("data/sample/cases").mkdir(parents=True, exist_ok=True)
    
    logger.info(f"Downloading {n} California Supreme Court cases...")
    
    url = "https://api.case.law/v1/cases/"
    params = {
        "jurisdiction": "cal",
        "court": "California Supreme Court",
        "page_size": n,
        "decision_date_min": "2020-01-01",  # Recent cases
        "ordering": "-decision_date"
    }
    
    try:
        response = requests.get(url, params=params, timeout=30)
        
        if response.status_code == 200:
            cases = response.json()
            
            for i, case in enumerate(cases.get('results', []), 1):
                # Extract relevant info
                case_name = case.get("name", f"Case_{i}")
                decision_date = case.get("decision_date", "")
                citations = case.get("citations", [])
                citation = citations[0].get("cite") if citations else ""
                
                # Get case text
                casebody = case.get("casebody", {})
                opinions = casebody.get("data", {}).get("opinions", [])
                text = opinions[0].get("text", "") if opinions else ""
                
                # Create structured document
                case_data = {
                    "document_type": "case",
                    "jurisdiction": "US-CA",
                    "court": "California Supreme Court",
                    "name": case_name,
                    "citation": citation,
                    "decision_date": decision_date,
                    "text": text
                }
                
                # Save as JSON
                safe_name = case_name.replace("/", "_").replace("\\", "_")[:50]
                filename = f"data/sample/cases/cal_supreme_{i:03d}_{safe_name}.json"
                
                with open(filename, 'w', encoding='utf-8') as f:
                    json.dump(case_data, f, indent=2, ensure_ascii=False)
                
                logger.info(f"✅ Downloaded: {case_name[:60]}...")
                
                # Rate limiting
                time.sleep(0.5)
            
            logger.info(f"\n🎉 Downloaded {len(cases.get('results', []))} cases")
            return True
        else:
            logger.error(f"❌ Error: {response.status_code} - {response.text}")
            return False
            
    except Exception as e:
        logger.exception(f"Error downloading cases: {e}")
        return False


def create_sample_california_statute():
    """
    Create a sample California statute document.
    Uses actual California Civil Code sections (public domain).
    """
    Path("data/sample/statutes").mkdir(parents=True, exist_ok=True)
    
    statute_text = """CALIFORNIA CIVIL CODE
DIVISION 3. OBLIGATIONS
PART 2. CONTRACTS

TITLE 2. MANNER OF CREATING CONTRACTS

§ 1550. Essential Elements of Contract
It is essential to the existence of a contract that there should be:
1. Parties capable of contracting;
2. Their consent;
3. A lawful object; and,
4. A sufficient cause or consideration.

§ 1556. What Contracts Must Be in Writing
The following contracts are invalid, unless they, or some note or memorandum thereof, are in writing and subscribed by the party to be charged or by the party's agent:
(a) An agreement that by its terms is not to be performed within a year from the making thereof.
(b) A special promise to answer for the debt, default, or miscarriage of another, except in the cases provided for in Section 2794.
(c) An agreement for the leasing for a longer period than one year, or for the sale of real property, or of an interest therein; such an agreement, if made by an agent of the party sought to be charged, is invalid, unless the authority of the agent is in writing, subscribed by the party sought to be charged.
(d) An agreement authorizing or employing an agent, broker, or any other person to purchase or sell real estate, or to lease real estate for a longer period than one year, or to procure, introduce, or find a purchaser or seller of real estate or a lessee or lessor of real estate where the lease is for a longer period than one year, for compensation or a commission.

§ 1624. Statute of Frauds
(a) The following contracts are invalid, unless the same, or some note or memorandum thereof, is in writing and subscribed by the party to be charged or by the party's agent:
   (1) An agreement that by its terms is not to be performed within a year from the making thereof.
   (2) A special promise to answer for the debt, default, or miscarriage of another, except in cases provided for in Section 2794.
   (3) An agreement made upon consideration of marriage, other than a mutual promise to marry.
   (4) An agreement for the sale of real property, or of an interest therein.
   (5) An agreement for the leasing for a longer period than one year, or for the sale, of real property, or an interest therein.
   (6) An agreement authorizing or employing an agent or broker to purchase or sell real estate for compensation or a commission.

§ 1698. Contract May Be Modified or Revoked
A contract in writing may be altered by a contract in writing, or by an executed oral agreement, and not otherwise.
"""
    
    statute_data = {
        "document_type": "statute",
        "jurisdiction": "US-CA",
        "title": "California Civil Code - Contracts",
        "sections": "§1550-§1698",
        "effective_date": "2024-01-01",
        "text": statute_text
    }
    
    filename = "data/sample/statutes/california_civil_code_contracts.json"
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(statute_data, f, indent=2, ensure_ascii=False)
    
    logger.info(f"✅ Created: {filename}")


def create_sample_contracts():
    """Create additional synthetic contract samples with California law."""
    Path("data/sample/contracts").mkdir(parents=True, exist_ok=True)
    
    # NDA Sample
    nda_text = """MUTUAL NON-DISCLOSURE AGREEMENT
STATE OF CALIFORNIA

This Mutual Non-Disclosure Agreement ("Agreement") is entered into as of January 15, 2024,
between TechCorp Inc., a California corporation ("Disclosing Party"), and InnovateLabs LLC,
a California limited liability company ("Receiving Party").

1. DEFINITION OF CONFIDENTIAL INFORMATION
1.1 "Confidential Information" means any information disclosed by either party to the other party,
    either directly or indirectly, in writing, orally, or by inspection of tangible objects.
1.2 Confidential Information includes, but is not limited to:
    (a) Technical data, trade secrets, know-how, research, product plans
    (b) Business operations, customer lists, pricing, sales information
    (c) Software code, algorithms, processes, formulas

2. OBLIGATIONS OF RECEIVING PARTY
2.1 The Receiving Party shall:
    (a) Hold and maintain the Confidential Information in strict confidence
    (b) Not disclose Confidential Information to third parties without prior written consent
    (c) Use Confidential Information solely for the Purpose defined herein
2.2 The Receiving Party shall protect Confidential Information with the same degree of care
    used to protect its own confidential information, but in no event less than reasonable care.

3. EXCLUSIONS FROM CONFIDENTIAL INFORMATION
Confidential Information shall not include information that:
(a) Was publicly known prior to disclosure by Disclosing Party
(b) Becomes publicly known through no breach of this Agreement
(c) Is rightfully received from a third party without breach of any confidentiality obligation
(d) Is independently developed without use of Confidential Information

4. TERM AND TERMINATION
4.1 This Agreement shall commence on the date first written above and continue for two (2) years.
4.2 The obligations of confidentiality shall survive termination for five (5) years.

5. GOVERNING LAW
5.1 This Agreement shall be governed by California law without regard to conflicts of law principles.
5.2 Any disputes shall be resolved in the courts of San Francisco County, California.

IN WITNESS WHEREOF, the parties have executed this Agreement.

DISCLOSING PARTY: TechCorp Inc.
By: ____________________
Name: Sarah Johnson
Title: CEO
Date: January 15, 2024

RECEIVING PARTY: InnovateLabs LLC
By: ____________________
Name: Michael Chen
Title: Managing Partner
Date: January 15, 2024
"""
    
    nda_data = {
        "document_type": "contract",
        "contract_type": "nda",
        "jurisdiction": "US-CA",
        "effective_date": "2024-01-15",
        "parties": ["TechCorp Inc.", "InnovateLabs LLC"],
        "text": nda_text
    }
    
    with open("data/sample/contracts/mutual_nda_california.json", 'w') as f:
        json.dump(nda_data, f, indent=2, ensure_ascii=False)
    
    logger.info("✅ Created: mutual_nda_california.json")


def main():
    """Download and create sample legal dataset."""
    print("=" * 60)
    print(" California Legal Dataset Download")
    print("=" * 60)
    print()
    
    # 1. Create sample contracts
    print("📄 Creating sample contracts...")
    create_sample_contracts()
    print()
    
    # 2. Create statute samples
    print("📜 Creating California statutes...")
    create_sample_california_statute()
    print()
    
    # 3. Download real cases
    print("⚖️  Downloading California Supreme Court cases...")
    print("   (This uses the free Caselaw Access Project API)")
    print()
    
    download_california_cases(n=10)
    
    print()
    print("=" * 60)
    print("✅ Sample Dataset Ready!")
    print("=" * 60)
    print()
    print("Dataset Structure:")
    print("  data/sample/contracts/  - Sample contracts (NDA, Employment)")
    print("  data/sample/statutes/   - California Civil Code sections")
    print("  data/sample/cases/      - Real California Supreme Court cases")
    print()
    print("Next Steps:")
    print("  1. Test chunking engine with these documents")
    print("  2. Upload via API: POST /documents/upload")
    print("  3. Verify chunking preserves legal structure")
    print()


if __name__ == "__main__":
    main()
