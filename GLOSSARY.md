# Abbreviations

Every short form used in this portfolio. Generated from `tools/glossary.py`.

## PUNB organisation

| Abbreviation | Full form | Meaning in this portfolio |
|---|---|---|
| **PUNB** | Perbadanan Usahawan Nasional Berhad | My current employer: a national entrepreneur-financing agency |
| **OD** | Operations Division | The division whose Dept/Units are used as the reporting dimension |
| **GM-OD** | General Manager, Operations Division | Office of the OD General Manager. OD Dept/Unit code |
| **OPERA** | Operations Management Office | OD Dept/Unit that runs ISMS, BCM and data-management work. Owns most ISMS metrics here |
| **OSH** | Occupational Safety & Health | OD Dept/Unit (safety and health) |
| **ICTD** | Information & Communication Technology Department | OD Dept/Unit. Owns technical security metrics and change requests |
| **AppServe** | Application Development & Continuity Unit (ICTD) | ICTD sub-unit |
| **CyberServe** | Cybersecurity & Infrastructure Service Unit (ICTD) | ICTD sub-unit |
| **CCU** | Corporate Communications Unit | OD Dept/Unit |
| **EMDU** | Entrepreneur Marketing & Development Unit | OD Dept/Unit |
| **AMU** | Asset Maintenance Unit | OD Dept/Unit |
| **PMU** | Property Maintenance Unit | OD Dept/Unit |
| **OMQI** | Operations Division Dept/Unit | OD Dept/Unit code. Owns CAPA follow-up in this portfolio |
| **STU** | Sustainability Unit | OD Dept/Unit |
| **ADAM** | PUNB procurement system | Source of PO, goods-received and payment data for the OD Budget tab |
| **e-ORI** | e-Origination system | Financing application system. Appears as an application in the IAM tab |
| **R30** | PUNB R30 Strategic Framework | Strategy that OD initiatives are aligned to |
| **ISMS_Reporting** | ISMS single-source reporting workbook | One workbook holding all routine ISMS records, updated by the 15th of each month |
| **InfoSecure Bulletin** | Information-security awareness bulletin | Monthly awareness bulletin. Acknowledgement rate shown in the ISMS tab |
| **SIRIM** | SIRIM QAS International | Certification body that audits the ISO/IEC 27001 ISMS |

## ISMS & ISO 27001

| Abbreviation | Full form | Meaning in this portfolio |
|---|---|---|
| **ISMS** | Information Security Management System | The management system certified to ISO/IEC 27001 |
| **ISO/IEC 27001:2022** | International standard for information security management systems | Clauses 4–10 plus 93 Annex A controls |
| **Annex A** | Annex A of ISO/IEC 27001:2022 | Reference control set, e.g. A.5.18 Access rights, A.8.8 Technical vulnerabilities |
| **SoA** | Statement of Applicability | Lists which Annex A controls apply and why |
| **NC** | Nonconformity | A requirement not met. Major NC = systemic, Minor NC = isolated |
| **OFI** | Opportunity for Improvement | Auditor suggestion, not a nonconformity |
| **CAPA** | Corrective and Preventive Action | Action raised to fix a finding (clause 10.2) |
| **MR** | Management Review | Top-management review of the ISMS (clause 9.3) |
| **BCM** | Business Continuity Management | Keeping critical services running during disruption |
| **BIA** | Business Impact Analysis | Assesses the impact of disruption per Dept/Unit |
| **DR** | Disaster Recovery | Restoring ICT services after an outage |
| **DAMA** | Data Management Association (DAMA-DMBOK) | Data-management body of knowledge |
| **CR** | Change Request | Request to change an ICT system (A.8.32 Change management) |
| **CAB** | Change Advisory Board | Approves normal and emergency changes before implementation |
| **PIR** | Post-Implementation Review | Review after an emergency or failed change |
| **EDR** | Endpoint Detection and Response | Endpoint protection (metric SM-02) |
| **SIEM** | Security Information and Event Management | Log monitoring platform |
| **SOC** | Security Operations Centre | Team that monitors security events |
| **HIRARC** | Hazard Identification, Risk Assessment and Risk Control | OSH risk assessment method |
| **IS** | Information Security |  |
| **PII** | Personally Identifiable Information | Why exception lists show IDs, not names (A.5.34) |
| **SM** | Security Metric | Prefix of the governed metric IDs (SM-01 to SM-08) |

## IAM

| Abbreviation | Full form | Meaning in this portfolio |
|---|---|---|
| **IAM** | Identity and Access Management | Who has access to what, and is it still right? |
| **JML** | Joiner, Mover, Leaver | Access lifecycle process. Leaver revocation is KPI-01 |
| **SoD** | Segregation of Duties | No one person holds two conflicting roles, e.g. Requisitioner + PO Approver |
| **PAM** | Privileged Access Management | Control of admin-level access (A.8.2) |
| **UAR** | User Access Review | Periodic recertification of access by managers |
| **RBAC** | Role-Based Access Control | Access granted through roles |
| **OneCert** | Access recertification platform (named in the target role) | Simulated here. Source of review-campaign data |
| **CMDB** | Configuration Management Database | Register of applications and assets |
| **ITSM** | IT Service Management | Ticketing platform, e.g. ServiceNow |
| **RITM** | Requested Item (ServiceNow) | Access request record |
| **CHG** | Change record (ServiceNow) | Change request record |

## BI & MicroStrategy

| Abbreviation | Full form | Meaning in this portfolio |
|---|---|---|
| **BI** | Business Intelligence |  |
| **MI** | Management Information | Reports and packs for management |
| **MSTR** | MicroStrategy (Strategy) | Enterprise BI platform named in the target role |
| **IC** | Intelligent Cube | In-memory MSTR dataset that is refreshed and published |
| **Dossier** | MicroStrategy interactive dashboard | MSTR's dashboard object |
| **mstrio-py** | MicroStrategy Python library (REST API) | Used to script cube re-publishing |
| **API** | Application Programming Interface |  |
| **ETL** | Extract, Transform, Load | Data pipeline into the warehouse |
| **DQ** | Data Quality | Checks that run before every publish |
| **SQL** | Structured Query Language |  |
| **CI** | Continuous Integration | GitHub Actions rebuilds and tests everything on each push |

## Metrics & reporting

| Abbreviation | Full form | Meaning in this portfolio |
|---|---|---|
| **KPI** | Key Performance Indicator |  |
| **RAG** | Red, Amber, Green | Status against agreed thresholds |
| **SLA** | Service Level Agreement | e.g. cubes published by 07:30, access requests within 48/72h |
| **FTSR** | First-Time Success Rate | Refreshes that succeeded without a re-run |
| **MTTR** | Mean Time To Recover | Average minutes from failure to successful re-run |
| **P1 / P2 / P3** | Priority 1, 2, 3 | Alert severity in the refresh monitor |
| **YTD** | Year to Date |  |
| **MoM** | Month on Month |  |
| **pp** | Percentage points | Difference between two percentages |
| **OPEX** | Operating Expenditure |  |
| **CAPEX** | Capital Expenditure |  |
| **PO** | Purchase Order |  |
| **GR** | Goods Received | Used as a progress proxy for multi-line POs |
| **GL** | General Ledger |  |
| **RM** | Ringgit Malaysia |  |
| **MYT** | Malaysia Time (UTC+8) |  |
