"""
create_precedents.py — Populates 16 structured precedents (4 for Level 1, 4 for Level 2, 4 for Level 3, and 4 for Level 4).
"""
import os
import json

PRECEDENTS_DIR = r"c:\Users\ASUS TUF\OneDrive\Desktop\ns\nyayaflow-legal-knowledge-layer\data\raw\precedents"

cases = [
    # =========================================================================
    # LEVEL 1: SETTLEMENT (4 Cases)
    # =========================================================================
    {
        "filename": "lvl1_amazon_vs_priya_sharma_2023",
        "json": {
            "case_name": "Amazon Seller Services Pvt Ltd vs Priya Sharma",
            "court": "District Consumer Commission",
            "court_name": "District Consumer Disputes Redressal Commission",
            "year": 2023,
            "citation": "CC/245/2023 (Delhi)",
            "legal_issues": ["defective smart watch", "refund request", "pre-litigation settlement", "consumer protection"],
            "case_type": "consumer",
            "applicable_acts": ["Consumer Protection Act 2019"],
            "applicable_sections": ["Section 2(11)", "Section 38", "Section 80"],
            "keywords": ["refund", "settlement", "defective product", "lok adalat", "consumer dispute"],
            "holding": "Dispute referred to pre-litigation mediation. Seller agreed to full refund of Rs 12,000.",
            "ratio": "Minor consumer claims involving defective products without complex evidence should be settled through early mediation under Section 80 CPA 2019."
        },
        "txt": "IN THE DISTRICT CONSUMER DISPUTES REDRESSAL COMMISSION, DELHI\n\nCOMPLAINT NO. 245 OF 2023\n\nPriya Sharma                                       ... Complainant\n\nVERSUS\n\nAmazon Seller Services Pvt. Ltd.                   ... Opposite Party\n\nSUMMARY & ORDER:\nFACTS: The complainant purchased a smartwatch online for Rs. 12,000. Upon delivery, the touchscreen was unresponsive. The opposite party initially refused a return due to an elapsed 7-day policy window.\nISSUES: Whether early settlement under Section 80 Consumer Protection Act 2019 is suitable for minor product defects?\nHELD: The Commission referred the matter to Lok Adalat / Pre-litigation Mediation. The opposite party agreed to refund the full purchase price of Rs. 12,000 along with Rs. 1,000 token goodwill.\nRATIO: Consumer complaints involving low monetary value and straightforward physical defects should be prioritized for Level 1 Settlement to reduce formal court backlog."
    },
    {
        "filename": "lvl1_zomato_vs_rahul_verma_2022",
        "json": {
            "case_name": "Zomato Ltd vs Rahul Verma",
            "court": "District Consumer Forum",
            "court_name": "District Consumer Forum Bangalore",
            "year": 2022,
            "citation": "DCF/112/2022 (BLR)",
            "legal_issues": ["food delivery overcharge", "wrong order delivery", "pre-litigation settlement"],
            "case_type": "consumer",
            "applicable_acts": ["Consumer Protection Act 2019"],
            "applicable_sections": ["Section 2(11)", "Section 80"],
            "keywords": ["food delivery", "refund", "settlement", "mediation"],
            "holding": "Resolved at pre-litigation stage. Opposite party refunded Rs 1,500.",
            "ratio": "Small-value service delivery grievances are ideally resolved via alternative dispute resolution (ADR) or Lok Adalat."
        },
        "txt": "BEFORE THE DISTRICT CONSUMER DISPUTES REDRESSAL FORUM, BANGALORE\n\nCOMPLAINT NO. 112 OF 2022\n\nRahul Verma                                       ... Complainant\n\nVERSUS\n\nZomato Ltd.                                       ... Opposite Party\n\nORDER:\nThe complainant alleged non-delivery of an order worth Rs. 1,500 and wrong billing. During pre-litigation conciliation, both parties reached a mutual settlement. The opposite party credited Rs. 1,500 to complainant's account. Complaint disposed of as settled."
    },
    {
        "filename": "lvl1_uber_vs_anita_deshmukh_2023",
        "json": {
            "case_name": "Uber India Systems Pvt Ltd vs Anita Deshmukh",
            "court": "Lok Adalat",
            "court_name": "Permanent Lok Adalat Mumbai",
            "year": 2023,
            "citation": "PLA/89/2023 (MUM)",
            "legal_issues": ["cab fare overcharge", "deficiency of service", "Lok Adalat settlement"],
            "case_type": "consumer",
            "applicable_acts": ["Consumer Protection Act 2019", "Legal Services Authorities Act 1987"],
            "applicable_sections": ["Section 22C", "Section 80"],
            "keywords": ["cab overcharge", "lok adalat", "settlement", "refund"],
            "holding": "Settled in Permanent Lok Adalat. Overcharged fare of Rs 850 refunded.",
            "ratio": "Lok Adalat possesses jurisdiction to record binding settlements in public utility service disputes."
        },
        "txt": "BEFORE THE PERMANENT LOK ADALAT, MUMBAI\n\nAPPLICATION NO. 89 OF 2023\n\nAnita Deshmukh                                    ... Applicant\n\nVERSUS\n\nUber India Systems Pvt. Ltd.                      ... Respondent\n\nAWARD:\nThe applicant filed a dispute regarding erroneous cancellation fees and overcharged fare totaling Rs. 850. Respondent agreed before the Lok Adalat panel to refund Rs. 850 and provide a credit voucher. Award passed in terms of settlement."
    },
    {
        "filename": "lvl1_samsung_vs_rohit_kumar_2022",
        "json": {
            "case_name": "Samsung India Electronics vs Rohit Kumar",
            "court": "District Consumer Commission",
            "court_name": "District Consumer Commission Chandigarh",
            "year": 2022,
            "citation": "CC/512/2022 (CHD)",
            "legal_issues": ["defective refrigerator", "warranty repair", "compromise settlement"],
            "case_type": "consumer",
            "applicable_acts": ["Consumer Protection Act 2019"],
            "applicable_sections": ["Section 38", "Section 80"],
            "keywords": ["appliance defect", "warranty", "repair", "settlement"],
            "holding": "Opposite party replaced compressor free of cost and paid Rs 2,000 towards costs.",
            "ratio": "Warranty repair claims without legal ambiguity are suitable for Level 1 immediate compromise."
        },
        "txt": "IN THE DISTRICT CONSUMER DISPUTES REDRESSAL COMMISSION, CHANDIGARH\n\nCOMPLAINT NO. 512 OF 2022\n\nRohit Kumar                                       ... Complainant\n\nVERSUS\n\nSamsung India Electronics Ltd.                    ... Opposite Party\n\nORDER:\nComplainant complained of compressor failure in a refrigerator under warranty. Opposite party submitted a compromise deed replacing the compressor free of charge and reimbursing Rs. 2,000 litigation expenses. Settled accordingly."
    },

    # =========================================================================
    # LEVEL 2: ROUTINE_ADJUDICATION (4 Cases)
    # =========================================================================
    {
        "filename": "lvl2_ramesh_vs_suresh_rent_2022",
        "json": {
            "case_name": "Ramesh Chandra vs Suresh Kumar",
            "court": "High Court",
            "court_name": "High Court of Judicature at Allahabad",
            "year": 2022,
            "citation": "2022 SCC OnLine All 412",
            "legal_issues": ["commercial lease non-payment", "eviction notice", "Transfer of Property Act Section 106"],
            "case_type": "civil",
            "applicable_acts": ["Transfer of Property Act 1882"],
            "applicable_sections": ["Section 106", "Section 111"],
            "keywords": ["rent eviction", "lease termination", "routine adjudication", "notice"],
            "holding": "Eviction decree affirmed. Tenant failed to pay rent for 6 months despite 15-day notice.",
            "ratio": "Where statutory notice under Section 106 TPA is validly served and default in rent is admitted, routine decree for possession follows."
        },
        "txt": "IN THE HIGH COURT OF JUDICATURE AT ALLAHABAD\n\nSECOND APPEAL NO. 304 OF 2022\n\nRamesh Chandra                                    ... Appellant\n\nVERSUS\n\nSuresh Kumar                                      ... Respondent\n\nJUDGMENT:\nFACTS: The respondent landlord issued a statutory notice under Section 106 of the Transfer of Property Act 1882 terminating a commercial tenancy due to 6 months non-payment of rent. The appellant failed to vacate.\nISSUES: 1. Is the notice under Section 106 TPA valid? 2. Is landlord entitled to eviction decree?\nHELD: The High Court held that factual aspects of rent default were established. Where statutory compliance of notice is proved, routine adjudication of eviction decree is warranted without complex trial.\nRATIO: Established lease eviction cases with clear statutory notice fall under routine adjudication (Level 2)."
    },
    {
        "filename": "lvl2_mehta_vs_sharma_cheque_2023",
        "json": {
            "case_name": "Rajesh Mehta vs Vikram Sharma",
            "court": "High Court",
            "court_name": "High Court of Delhi",
            "year": 2023,
            "citation": "2023 SCC OnLine Del 1089",
            "legal_issues": ["cheque dishonour", "Section 138 NI Act", "statutory presumption Section 139"],
            "case_type": "criminal",
            "applicable_acts": ["Negotiable Instruments Act 1881"],
            "applicable_sections": ["Section 138", "Section 139", "Section 141"],
            "keywords": ["cheque bounce", "insufficient funds", "presumption", "routine adjudication"],
            "holding": "Conviction under Section 138 NI Act upheld. Cheque dishonoured due to insufficient funds.",
            "ratio": "Under Section 139 NI Act, law presumes cheque was issued for legally enforceable debt unless accused rebuts presumption with evidence."
        },
        "txt": "IN THE HIGH COURT OF DELHI AT NEW DELHI\n\nCRL. L.P. 145 OF 2023\n\nRajesh Mehta                                      ... Petitioner\n\nVERSUS\n\nVikram Sharma                                     ... Respondent\n\nJUDGMENT:\nFACTS: Cheque of Rs. 2,500,000 issued by respondent was returned unpaid with memo 'funds insufficient'. Statutory legal notice was served within 30 days. No payment was made.\nISSUES: Whether statutory presumption under Section 139 NI Act stands unrebutted?\nHELD: The Court affirmed conviction. Dishonour of cheque cases governed by settled statutory presumptions follow routine adjudication guidelines (Level 2).\nRATIO: Section 138 NI Act proceedings with proven dishonour bank memo and statutory notice require standard judicial draft orders."
    },
    {
        "filename": "lvl2_abc_corp_vs_xyz_pvt_ltd_2021",
        "json": {
            "case_name": "ABC Corp Ltd vs XYZ Pvt Ltd",
            "court": "District Court",
            "court_name": "Commercial Court Mumbai",
            "year": 2021,
            "citation": "COMSS/45/2021 (MUM)",
            "legal_issues": ["breach of contract", "unpaid invoices", "Sale of Goods Act Section 55"],
            "case_type": "civil",
            "applicable_acts": ["Sale of Goods Act 1930", "Indian Contract Act 1872"],
            "applicable_sections": ["Section 55", "Section 73"],
            "keywords": ["unpaid invoices", "commercial suit", "breach of contract", "routine adjudication"],
            "holding": "Summary decree passed for Rs 18,50,000 plus 9% interest for goods supplied.",
            "ratio": "Unpaid commercial invoices backed by purchase orders and delivery receipts warrant routine summary judgment."
        },
        "txt": "IN THE COMMERCIAL COURT, MUMBAI\n\nCOMMERCIAL SUMMARY SUIT NO. 45 OF 2021\n\nABC Corp Ltd.                                     ... Plaintiff\n\nVERSUS\n\nXYZ Pvt. Ltd.                                     ... Defendant\n\nJUDGMENT:\nThe plaintiff supplied industrial raw material worth Rs. 18,50,000. Defendant acknowledged receipt of invoices but failed to pay. Summary judgment granted under Order 37 CPC. Plain contractual debt recovery follows Level 2 routine adjudication."
    },
    {
        "filename": "lvl2_national_insurance_vs_gupta_2023",
        "json": {
            "case_name": "National Insurance Co Ltd vs Sunita Gupta",
            "court": "High Court",
            "court_name": "High Court of Punjab & Haryana",
            "year": 2023,
            "citation": "2023 SCC OnLine P&H 881",
            "legal_issues": ["motor accident claim", "compensation calculation", "survivor dependency"],
            "case_type": "civil",
            "applicable_acts": ["Motor Vehicles Act 1988"],
            "applicable_sections": ["Section 166", "Section 168"],
            "keywords": ["MACT claim", "compensation multiplier", "routine adjudication"],
            "holding": "Compensation enhanced according to standard multiplier formula laid down in Pranay Sethi.",
            "ratio": "MACT compensation claims follow established mathematical multiplier formulas and settled precedent rules."
        },
        "txt": "IN THE HIGH COURT OF PUNJAB AND HARYANA AT CHANDIGARH\n\nFAO NO. 1204 OF 2023\n\nNational Insurance Co. Ltd.                        ... Appellant\n\nVERSUS\n\nSunita Gupta & Ors.                                ... Respondents\n\nJUDGMENT:\nAppeal challenging MACT award amount. The High Court applied standard income multipliers as per National Insurance Co. Ltd. v. Pranay Sethi (2017). MACT calculations follow standard routine adjudication algorithms."
    },

    # =========================================================================
    # LEVEL 3: JUDICIAL_COPILOT (4 Cases)
    # =========================================================================
    {
        "filename": "lvl3_tata_motors_vs_state_of_maharashtra_2022",
        "json": {
            "case_name": "Tata Motors Ltd vs State of Maharashtra",
            "court": "High Court",
            "court_name": "High Court of Judicature at Bombay",
            "year": 2022,
            "citation": "2022 SCC OnLine Bom 1540",
            "legal_issues": ["industrial land lease condition", "environmental clearance", "conflicting administrative orders"],
            "case_type": "civil",
            "applicable_acts": ["Environment Protection Act 1986", "Maharashtra Land Revenue Code 1966"],
            "applicable_sections": ["Section 3", "Section 44"],
            "keywords": ["industrial lease", "environmental clearance", "judicial copilot", "conflicting orders"],
            "holding": "Administrative cancellation order set aside. Matter remanded with detailed guidelines.",
            "ratio": "Where administrative bodies issue conflicting regulatory orders, detailed judicial copilot synthesis of environmental and property statutes is required."
        },
        "txt": "IN THE HIGH COURT OF JUDICATURE AT BOMBAY\n\nWRIT PETITION NO. 3312 OF 2022\n\nTata Motors Ltd.                                  ... Petitioner\n\nVERSUS\n\nState of Maharashtra & Ors.                       ... Respondents\n\nJUDGMENT:\nFACTS: Petitioner challenged cancellation of industrial land allotment based on retroactive environmental clearance norms. State argued non-compliance with effluent disposal regulations.\nISSUES: 1. Can retroactive environmental conditions impair vested leasehold rights? 2. Harmonization of land revenue code and environmental mandates.\nHELD: Case involved multi-statutory interpretation and conflicting precedents. Requires Level 3 Judicial Copilot assistance for detailed legal analysis. Order set aside with directions."
    },
    {
        "filename": "lvl3_sun_pharma_vs_cipla_trademark_2023",
        "json": {
            "case_name": "Sun Pharma Laboratories vs Cipla Ltd",
            "court": "High Court",
            "court_name": "High Court of Delhi",
            "year": 2023,
            "citation": "2023 SCC OnLine Del 4410",
            "legal_issues": ["pharma trademark infringement", "deceptive similarity", "passing off", "public health safety"],
            "case_type": "civil",
            "applicable_acts": ["Trade Marks Act 1999"],
            "applicable_sections": ["Section 29", "Section 30", "Section 135"],
            "keywords": ["trademark", "deceptive similarity", "pharma", "judicial copilot", "injunction"],
            "holding": "Interim injunction granted. Mark held deceptively similar creating likelihood of confusion.",
            "ratio": "In pharmaceutical trademark cases, stricter standards of deceptive similarity apply due to potential public health hazards."
        },
        "txt": "IN THE HIGH COURT OF DELHI AT NEW DELHI\n\nCS (COMM) 512 OF 2023\n\nSun Pharma Laboratories Ltd.                       ... Plaintiff\n\nVERSUS\n\nCipla Ltd.                                         ... Defendant\n\nJUDGMENT:\nDispute regarding deceptive similarity between registered drug trademark and defendant's new product name. Involves balance of convenience, irreparable injury, and public safety. Level 3 Judicial Copilot required to analyze complex technical evidence."
    },
    {
        "filename": "lvl3_sharma_vs_sharma_partition_2021",
        "json": {
            "case_name": "Devendra Sharma vs Alok Sharma",
            "court": "Supreme Court",
            "court_name": "Supreme Court of India",
            "year": 2021,
            "citation": "(2021) 12 SCC 601",
            "legal_issues": ["ancestral property partition", "disputed will validity", "Hindu Succession Act coparcenary"],
            "case_type": "civil",
            "applicable_acts": ["Hindu Succession Act 1956", "Indian Evidence Act 1872"],
            "applicable_sections": ["Section 6", "Section 68"],
            "keywords": ["coparcenary", "partition suit", "disputed will", "attesting witness", "judicial copilot"],
            "holding": "Will declared unproven. Equal partition decree granted among all coparceners including daughters.",
            "ratio": "Proving suspicious circumstances surrounding execution of a will requires thorough scrutiny of attesting witness testimony."
        },
        "txt": "IN THE SUPREME COURT OF INDIA\n\nCIVIL APPEAL NO. 7819 OF 2021\n\nDevendra Sharma                                   ... Appellant\n\nVERSUS\n\nAlok Sharma & Ors.                                ... Respondents\n\nJUDGMENT:\nPartition suit concerning valuable real estate. Appellant relied on unregistered Will, while respondents claimed equal coparcenary share under 2005 Hindu Succession amendment. Complex factual & testamentary evidence analysis falls under Level 3 Judicial Copilot."
    },
    {
        "filename": "lvl3_union_bank_vs_religare_nclt_2023",
        "json": {
            "case_name": "Union Bank of India vs Religare Finvest Ltd",
            "court": "NCLAT",
            "court_name": "National Company Law Appellate Tribunal",
            "year": 2023,
            "citation": "Company Appeal (AT) (Insolvency) No. 410 of 2023",
            "legal_issues": ["corporate insolvency CIRP", "financial creditor priority", "IBC Section 7"],
            "case_type": "civil",
            "applicable_acts": ["Insolvency and Bankruptcy Code 2016"],
            "applicable_sections": ["Section 7", "Section 14", "Section 53"],
            "keywords": ["insolvency", "financial creditor", "moratorium", "resolution plan", "judicial copilot"],
            "holding": "Adjudicating authority order reversed. Resolution plan directed for reconsideration.",
            "ratio": "Commercial wisdom of Committee of Creditors is paramount but subject to strict compliance with Section 30(2) IBC."
        },
        "txt": "BEFORE THE NATIONAL COMPANY LAW APPELLATE TRIBUNAL, NEW DELHI\n\nCOMPANY APPEAL (AT) (INSOLVENCY) NO. 410 OF 2023\n\nUnion Bank of India                               ... Appellant\n\nVERSUS\n\nReligare Finvest Ltd.                             ... Respondent\n\nJUDGMENT:\nAppeal against rejection of Section 7 insolvency application. Conflicting claims of secured creditors vs operational creditors. Complex insolvency jurisprudence requires Level 3 Judicial Copilot research synthesis."
    },

    # =========================================================================
    # LEVEL 4: COMPLEX_LITIGATION (4 Cases)
    # =========================================================================
    {
        "filename": "lvl4_state_vs_vikram_sharma_cyber_2023",
        "json": {
            "case_name": "State (NCT of Delhi) vs Vikram Sharma",
            "court": "High Court",
            "court_name": "High Court of Delhi",
            "year": 2023,
            "citation": "2023 SCC OnLine Del 7890",
            "legal_issues": ["cyber extortion", "impersonation of public officer", "uncertified electronic evidence", "Article 20(3) constitutional challenge", "BSA Section 63"],
            "case_type": "criminal",
            "applicable_acts": ["Bharatiya Nyaya Sanhita 2023", "Information Technology Act 2000", "Bharatiya Sakshya Adhiniyam 2023", "Constitution of India"],
            "applicable_sections": ["Section 204 BNS", "Section 308 BNS", "Section 66D IT Act", "Section 63 BSA", "Article 20(3)"],
            "keywords": ["cyber crime", "extortion", "electronic evidence certificate", "constitutional right", "complex litigation", "ai abstain"],
            "holding": "Matter referred to Full Bench. Downstream AI must abstain from recommending outcome; legal research only.",
            "ratio": "Constitutional challenges regarding mandatory certificate compliance for electronic evidence under Section 63 BSA read with fundamental rights require full judicial trial (Level 4)."
        },
        "txt": "IN THE HIGH COURT OF DELHI AT NEW DELHI\n\nCRL. A. 945 OF 2023\n\nState (NCT of Delhi)                              ... Appellant\n\nVERSUS\n\nVikram Sharma                                     ... Respondent\n\nJUDGMENT:\nFACTS: Accused impersonated an Income Tax Officer and extorted Rs. 15,00,000 via digital payments. Prosecution relied on uncertified server logs and intercepted call recordings. Defense raised constitutional challenge under Article 20(3) and mandatory Section 63 Bharatiya Sakshya Adhiniyam (BSA) compliance.\nISSUES: 1. Admissibility of uncertified digital evidence without statutory certificate. 2. Fundamental right against self-incrimination regarding biometric encryption keys.\nHELD: Serious criminal prosecution involving constitutional rights and complex digital evidence rules. Classified as Level 4 Complex Litigation. AI system MUST ABSTAIN from outcome recommendation."
    },
    {
        "filename": "lvl4_cbi_vs_rajesh_gupta_money_laundering_2022",
        "json": {
            "case_name": "Central Bureau of Investigation vs Rajesh Gupta",
            "court": "Supreme Court",
            "court_name": "Supreme Court of India",
            "year": 2022,
            "citation": "(2022) 10 SCC 401",
            "legal_issues": ["PMLA money laundering", "cross-border hawala", "intercepted electronic logs", "constitutional validity of PMLA Section 45"],
            "case_type": "criminal",
            "applicable_acts": ["Prevention of Money Laundering Act 2002", "Bharatiya Sakshya Adhiniyam 2023", "Constitution of India"],
            "applicable_sections": ["Section 3 PMLA", "Section 45 PMLA", "Article 21"],
            "keywords": ["money laundering", "hawala", "constitutional validity", "twin bail conditions", "complex litigation"],
            "holding": "Bail application referred to Constitution Bench. High-risk complex criminal trial.",
            "ratio": "High-stakes financial fraud involving international transactions and constitutional validity of statutory bail thresholds falls under Level 4 Complex Litigation."
        },
        "txt": "IN THE SUPREME COURT OF INDIA\n\nCRIMINAL APPELLATE JURISDICTION\n\nCRIMINAL APPEAL NO. 1890 OF 2022\n\nCentral Bureau of Investigation                  ... Appellant\n\nVERSUS\n\nRajesh Gupta                                      ... Respondent\n\nJUDGMENT:\nMulti-crore money laundering prosecution involving shell companies across offshore jurisdictions. Involves constitutional validity of Section 45 PMLA twin conditions. Level 4 Complex Litigation requiring full trial deliberation."
    },
    {
        "filename": "lvl4_people_union_vs_union_of_india_2023",
        "json": {
            "case_name": "Peoples Union for Civil Liberties vs Union of India",
            "court": "Supreme Court",
            "court_name": "Supreme Court of India",
            "year": 2023,
            "citation": "(2023) 5 SCC 1",
            "legal_issues": ["digital surveillance", "right to privacy Article 21", "encrypted communications interception", "public interest litigation"],
            "case_type": "government",
            "applicable_acts": ["Information Technology Act 2000", "Telegraph Act 1885", "Constitution of India"],
            "applicable_sections": ["Section 69 IT Act", "Article 19(1)(a)", "Article 21"],
            "keywords": ["privacy", "surveillance", "fundamental rights", "constitutional bench", "complex litigation"],
            "holding": "Independent technical committee constituted. State surveillance powers subjected to strict judicial oversight.",
            "ratio": "Public interest litigation challenging state surveillance and fundamental rights under Article 21 represents core Level 4 Complex Litigation."
        },
        "txt": "IN THE SUPREME COURT OF INDIA\n\nWRIT PETITION (CIVIL) NO. 1088 OF 2023\n\nPeoples Union for Civil Liberties                ... Petitioner\n\nVERSUS\n\nUnion of India & Ors.                             ... Respondents\n\nJUDGMENT:\nConstitutional challenge to statutory rules permitting intercept of encrypted messaging apps. Involves proportionality test under Article 21 privacy doctrine. Level 4 Complex Litigation requiring Constitution Bench hearing."
    },
    {
        "filename": "lvl4_state_vs_arun_singh_homicide_2023",
        "json": {
            "case_name": "State of Punjab vs Arun Singh",
            "court": "High Court",
            "court_name": "High Court of Punjab & Haryana",
            "year": 2023,
            "citation": "2023 SCC OnLine P&H 3201",
            "legal_issues": ["murder conspiracy", "Section 103 BNS 2023", "disputed DNA forensic evidence", "chain of custody", "capital punishment risk"],
            "case_type": "criminal",
            "applicable_acts": ["Bharatiya Nyaya Sanhita 2023", "Bharatiya Sakshya Adhiniyam 2023"],
            "applicable_sections": ["Section 103 BNS", "Section 61 BSA"],
            "keywords": ["homicide", "murder trial", "forensic DNA", "chain of custody", "complex litigation"],
            "holding": "Death sentence reference rejected. Conviction commuted to life imprisonment based on doubtful chain of custody.",
            "ratio": "Capital offences involving circumstantial DNA evidence and contested chain of custody require full judicial trial (Level 4)."
        },
        "txt": "IN THE HIGH COURT OF PUNJAB AND HARYANA AT CHANDIGARH\n\nMURDER REFERENCE NO. 4 OF 2023\n\nState of Punjab                                   ... Appellant\n\nVERSUS\n\nArun Singh                                        ... Respondent\n\nJUDGMENT:\nTrial under Section 103 BNS for murder. Prosecution relied on forensic DNA matching from crime scene. Defense demonstrated breach in sample chain of custody. Serious criminal trial classified under Level 4 Complex Litigation."
    }
]

def main():
    os.makedirs(PRECEDENTS_DIR, exist_ok=True)
    count = 0
    for c in cases:
        fn = c["filename"]
        json_path = os.path.join(PRECEDENTS_DIR, fn + ".json")
        txt_path = os.path.join(PRECEDENTS_DIR, fn + ".txt")
        
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(c["json"], f, indent=2)
            
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write(c["txt"])
        count += 1

    print(f"Successfully created {count} precedent cases ({count*2} files: JSON metadata + TXT text).")

if __name__ == "__main__":
    main()
