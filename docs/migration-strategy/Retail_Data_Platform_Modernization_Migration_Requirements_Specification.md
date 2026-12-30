
# Retail Data Platform Modernization
## Migration Requirements Specification

**Document ID:** RDP-MIG-REQ-001  
**Version:** 1.0  
**Status:** Approved requirements baseline – architecture/design validation pending  
**Date:** December 2026  
**Source System:** `retail_legacy` – PostgreSQL 19.0  
**Operational Target:** Azure SQL Database  
**Analytical Platform:** Azure Data Lake Storage Gen2, Azure Databricks and Delta Lake  
**Proposed Orchestration:** Azure Data Factory  
**Companion Reference:** Retail Data Platform Modernization – Source System Assessment

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Project Context and Objectives](#2-project-context-and-objectives)
3. [Scope and Boundaries](#3-scope-and-boundaries)
4. [Application and Consumer Impact](#4-application-and-consumer-impact)
5. [Functional Requirements](#5-functional-requirements)
6. [Non-Functional Requirements](#6-non-functional-requirements)
7. [Acceptance, Governance and Sign-Off](#7-acceptance-governance-and-sign-off)
8. [Assumptions, Dependencies and Open Decisions](#8-assumptions-dependencies-and-open-decisions)
9. [Next Lifecycle Activities](#9-next-lifecycle-activities)

---

## 1. Executive Summary

This specification records the approved requirements for the **Retail Data Platform Modernization** initiative.

The program combines two connected workstreams:

1. **Operational database modernization:** Migration from the existing PostgreSQL database to Azure SQL Database.
2. **Analytical platform modernization:** Establishment of an analytical platform using ADLS Gen2, Azure Databricks and Delta Lake.

The requirements are based on the project scenario and decisions approved during initiation and migration planning. They establish strict data reconciliation, frequent incremental synchronization, zero tolerance for loss of committed business transactions, confidential data handling, future-source readiness and operational supportability.

The current source is a local proof-of-concept database populated with TPC-H benchmark data. It is not a production retail system and contains no implemented application.

Requirements describe the intended enterprise scenario. They do not assert that production controls, application integrations, SLAs or target capabilities have already been implemented or proven.

### 1.1 Requirements Overview

| Requirement Area | Approved Position |
|---|---|
| Migration scope | Eight approved `tpch` business tables; supporting source objects excluded. |
| Operational modernization | PostgreSQL to Azure SQL Database. |
| Analytics modernization | ADLS Gen2, Databricks and Delta Lake; reporting logic recreated in Gold. |
| Synchronization | Frequent incremental synchronization; preliminary planning interval 5–15 minutes. |
| Data integrity | Strict reconciliation; no unexplained discrepancies at cutover. |
| Business continuity | Zero committed-transaction data-loss requirement; RTO planning target 60 minutes. |
| Security | Operational business data classified Confidential; credentials/secrets Restricted. |
| Future growth | Architecture ready for additional sources; current implementation remains PostgreSQL-only. |

---

## 2. Project Context and Objectives

### 2.1 Business Context

The fictional organization intends to modernize its operational data platform and establish a scalable analytical foundation.

The operational workstream replaces the existing PostgreSQL database with managed Azure SQL Database.

The analytical workstream separates reporting and historical analytics from operational workloads by using:

- Azure Data Lake Storage Gen2 for data storage.
- Azure Databricks for data processing and transformation.
- Delta Lake for reliable analytical data storage.
- Curated analytical datasets for reporting and business consumption.

These workstreams form part of one enterprise modernization program rather than two unrelated initiatives.

### 2.2 Project Objectives

The project aims to:

1. Modernize the operational database platform while preserving approved business records and transaction integrity.
2. Minimize business disruption during migration and cutover.
3. Establish a governed analytical platform that supports historical analysis and scalable transformations.
4. Separate analytical workloads from operational transaction processing.
5. Recreate existing reporting logic in the Databricks Gold layer rather than carrying PostgreSQL-specific views forward unchanged.
6. Establish reusable ingestion patterns that can accommodate future data sources.
7. Deliver a solution that can be monitored, maintained, recovered and supported after go-live.

### 2.3 Target-State Workstreams

| Workstream | Target / Role |
|---|---|
| Operational database migration | Azure SQL Database becomes the operational relational target. Azure Data Factory is the proposed primary orchestration and data-movement service. Change-capture feasibility must be proven. |
| Analytical platform modernization | ADLS Gen2 provides lake storage; Databricks and Delta Lake support ingestion, transformation and curated analytical data. Gold outputs implement approved reporting and business logic. |
| Operational-to-analytical feed | The final authoritative feed path and timing of any transition from PostgreSQL to Azure SQL Database will be decided during architecture design. |

---

## 3. Scope and Boundaries

### 3.1 In Scope

The following activities and components are included:

- Migration of all eight approved core business tables in the source `tpch` schema:
  - `region`
  - `nation`
  - `supplier`
  - `part`
  - `partsupp`
  - `customer`
  - `orders`
  - `lineitem`
- Assessment, mapping, extraction and loading of approved business data.
- Initial full load and subsequent incremental synchronization.
- Data reconciliation and validation.
- Migration cutover and operational handover.
- Design of a target-side `migration_ops` schema in Azure SQL Database for migration control, audit and reconciliation metadata.
- Analytical ingestion and transformation for the approved business data.
- Recreation of dashboard reporting logic in Databricks Gold.
- Security, monitoring, recovery, documentation and deployment practices required to support the target solution.

### 3.2 Out of Scope

The following are explicitly excluded:

- Migration of source `retail_ops` helper, staging and migration-support tables.
- Direct migration of the four PostgreSQL `dashboard` views as-is. Their business logic will be assessed and recreated in the analytical platform.
- Objects in `public` where no in-scope business objects were identified in the source inventory.
- Building or migrating a business application.
- Integration of future sources such as POS, e-commerce, inventory or CRM systems in the current implementation.
- Implementation of a full enterprise IT service-management platform or unrelated operational tooling.

Application connectivity and SQL compatibility remain dependencies to validate, even though application implementation is out of scope.

### 3.3 Scope Principles

Future-source extensibility is an architectural requirement only.

The current implementation remains limited to the assessed PostgreSQL source and the eight approved business tables.

The TPC-H data is benchmark data representing retail-style entities. It is not production customer or transaction data.

---

## 4. Application and Consumer Impact

The project scenario assumes operational application users and reporting consumers, but no application is currently implemented in the POC.

The following considerations apply:

- Application migration is excluded from the current implementation scope.
- Existing application connection strings, drivers, authentication, SQL dialect dependencies and transaction behaviour must be identified and validated before production cutover.
- Reporting consumers currently represented by dashboard views will transition to equivalent approved Databricks Gold datasets or reports.
- Reporting equivalence must be tested against the approved business logic.
- Operational and analytical workloads must be separated so analytical processing does not create unacceptable load on the operational database.
- Consumer ownership, access needs, refresh expectations and cutover communications must be confirmed during detailed planning.

---

## 5. Functional Requirements

### 5.1 Data Migration and Synchronization

| ID | Requirement |
|---|---|
| FR-01 | Extract and migrate all approved records from the eight in-scope `tpch` tables to Azure SQL Database. |
| FR-02 | Support an initial full load followed by frequent incremental synchronization. |
| FR-03 | Incremental processing must account for inserts, updates and deletes. Timestamp-only watermarking must not be assumed sufficient. |
| FR-04 | Maintain batch identifiers, source/target counts, execution status, checkpoints and exception details for each migration run. |
| FR-05 | Support safe retry and restart of failed batches without silent data loss or unintended duplication. |
| FR-06 | Provide a repeatable analytical ingestion and transformation path into ADLS Gen2 / Delta Lake and curated Databricks layers. |
| FR-07 | Recreate approved dashboard business logic in Databricks Gold and validate output equivalence. |

### 5.2 Migration Control and Audit

A target-side `migration_ops` schema is proposed to hold migration execution and reconciliation metadata.

Candidate entities include:

- `migration_batch`
- `migration_table_control`
- `migration_watermark`
- `migration_audit_log`
- `migration_reconciliation`
- `migration_error_log`

These are design candidates, not yet finalized schemas or implemented objects.

Migration execution records and security audit records serve different purposes and must remain distinguishable.

Databricks pipeline and data-quality outcomes are to be retained in the lakehouse/platform monitoring layer.

---

## 6. Non-Functional Requirements

### 6.1 Data Integrity and Reconciliation

**Approved principle: Strict reconciliation.**

Every approved business record must be accounted for. All differences must be investigated, documented and approved before cutover.

Validation must cover three levels:

1. Structural validation.
2. Data-level validation.
3. Business-level validation.

#### Data Reconciliation Acceptance Criteria

| ID | Acceptance Criterion |
|---|---|
| AC-01 | Every approved source business record is accounted for in the target or has an approved, documented disposition. |
| AC-02 | Source and target row counts reconcile exactly for each in-scope table at the agreed comparison boundary. |
| AC-03 | No missing or duplicate primary keys; primary-key integrity is preserved. |
| AC-04 | All in-scope foreign-key relationships remain valid. |
| AC-05 | Column-level differences are absent or explained by approved transformation and conversion rules. |
| AC-06 | Numeric precision, scale, rounding and aggregate results conform to approved mapping rules. |
| AC-07 | Date and timestamp values are converted consistently, with timezone and precision behaviour validated. |
| AC-08 | Target schema, data types, constraints and required indexes are validated against the approved design. |
| AC-09 | Incremental inserts, updates and deletes are completely accounted for. |
| AC-10 | All exceptions are investigated, recorded and approved by the designated authority. |
| AC-11 | No unresolved critical discrepancy remains at cutover approval. |

Exact comparison techniques, such as checksums, key-based comparison or row-level comparison, will be established during detailed design.

Any permitted numeric tolerances must also be defined during design.

Business-level reconciliation must validate Databricks Gold outputs against approved business logic.

### 6.2 Performance and Throughput

| ID | Requirement |
|---|---|
| PERF-01 | The initial full load must complete within a migration window agreed before execution. |
| PERF-02 | Incremental synchronization must run frequently. A 5–15 minute interval is the preliminary planning target, subject to technical validation and business confirmation. |
| PERF-03 | Synchronization must capture inserts, updates and deletes and expose measurable end-to-end lag. |
| PERF-04 | Monitor synchronization backlog, oldest unapplied change, throughput, duration and failed batches. |
| PERF-05 | Extraction and synchronization must not cause unacceptable degradation to source workloads. |
| PERF-06 | Failed batches must be recoverable without silent loss, duplication or uncontrolled replay. |
| PERF-07 | Databricks processing must complete within business processing windows to be agreed during design. |

#### Important Source Constraints

The source currently has:

- No configured logical CDC publication or slot.
- No universal last-modified timestamp across the business tables.

Therefore, a reliable change-capture method, transaction ordering and consistent full-load/capture boundary are unresolved architecture decisions.

Azure Data Factory is an orchestration candidate. Its use does not by itself establish that the required PostgreSQL CDC behaviour is available.

### 6.3 Availability, Business Continuity and Recovery

| ID | Requirement |
|---|---|
| BC-01 | Preserve every committed in-scope business transaction through migration, synchronization and planned cutover. Business tolerance for committed-transaction loss is zero. |
| BC-02 | Demonstrate complete change capture, including inserts, updates and deletes, with no gaps or overlaps. |
| BC-03 | Establish a consistent full-load snapshot and a reliable boundary for applying subsequent changes. |
| BC-04 | At cutover, stop source writes, resolve active transactions, apply all committed changes, reconcile and obtain approval before switching consumers. |
| BC-05 | Define and test recovery procedures for failed extraction, transfer, loading, synchronization and target services. |
| BC-06 | Define rollback protection, including treatment of writes accepted by the target after cutover. A connection switch alone is insufficient. |
| BC-07 | Protect backups through encryption and restricted access, and periodically test restoration. |
| BC-08 | After recovery or restoration, perform reconciliation before resuming normal operations. |

#### Recovery Objectives

| Continuity Measure | Requirement / Status |
|---|---|
| Data-loss objective | Zero loss of committed in-scope transactions for migration and planned cutover/rollback scenarios. Technical achievement is not yet proven. |
| Recovery Time Objective (RTO) | 60 minutes is the provisional planning target for restoring operational database services after a migration-related failure. Confirmation and feasibility testing are pending. |
| Downtime | Minimal business disruption is required. The permitted cutover outage must be agreed and demonstrated. |
| Disaster recovery | Regional/cloud disaster scenarios and their RPO/RTO require separate architecture decisions. The migration zero-loss requirement does not automatically establish zero-loss DR for every disaster. |

#### Cutover and Rollback Considerations

The planned cutover process must include:

1. Stop writes to the source system.
2. Resolve or complete active transactions.
3. Capture all committed source changes.
4. Apply all remaining changes to the target.
5. Complete reconciliation.
6. Obtain formal cutover approval.
7. Switch application and consumer connectivity.
8. Monitor the target after transition.

Rollback after the target begins accepting writes requires a defined strategy to preserve those target-side transactions.

A simple connection-string reversal is not sufficient.

### 6.4 Security, Access Control and Data Protection

#### Data Classification

| Classification | Application |
|---|---|
| Confidential | All eight operational business tables. |
| Restricted | Credentials, passwords, keys and secrets. |
| Internal | Internal operational metadata, where applicable. |
| Public | Information explicitly approved for public access. |

The classification is a forward-looking enterprise requirement. The assessed POC uses TPC-H benchmark data; this does not establish that real personal data or regulated production data is present.

#### Security Requirements

| ID | Requirement |
|---|---|
| SEC-01 | Classify all eight operational business tables as Confidential for the target enterprise scenario. |
| SEC-02 | Classify credentials and secrets as Restricted; public information as Public and other internal operational metadata as Internal, as applicable. |
| SEC-03 | Require authenticated identities, role-based access and least-privilege permissions across source, target, storage, orchestration and analytics services. |
| SEC-04 | Use dedicated extraction and loading identities. Do not use the PostgreSQL superuser for migration pipelines. |
| SEC-05 | Encrypt data in transit and at rest, including databases, lake storage, backups and retained migration extracts. |
| SEC-06 | Manage credentials and secrets through an approved secrets-management service. Azure Key Vault is a candidate for design evaluation. |
| SEC-07 | Restrict network paths and service access to approved connectivity routes. |
| SEC-08 | Provide appropriate auditability for authentication, administrative changes, permission changes and sensitive data access. |
| SEC-09 | Apply Databricks workspace, catalog, schema and data access controls consistent with least privilege. |
| SEC-10 | Use masked or anonymized production-derived data in non-production environments unless an approved exception exists. |
| SEC-11 | Retain operational data according to approved business retention policy. Exact durations remain to be defined. |
| SEC-12 | Retain temporary migration extracts only as long as required for migration, validation, evidence or recovery. |
| SEC-13 | Retain migration evidence separately from temporary working data. |
| SEC-14 | Encrypt backups, restrict access, define backup retention and perform periodic restore testing. |
| SEC-15 | Securely delete or render temporary migration files inaccessible through an approved, auditable disposal process. |
| SEC-16 | Account for backup and platform retention copies. Deletion of a working file does not imply immediate removal of retained backup copies. |

#### Retention, Backup Protection and Secure Disposal

Approved requirements:

- Operational data must be retained according to business policy.
- Temporary migration extracts must be retained only as long as required for migration and validation, unless evidence or recovery requirements justify longer retention.
- Migration evidence must be retained separately from temporary working data.
- Backups must be encrypted and access restricted.
- Backup retention and restoration procedures must be defined.
- Periodic restoration testing is required.
- Temporary migration files must be securely deleted or made inaccessible through an approved, auditable process.
- Backup and platform retention copies must be considered when defining disposal procedures.

Exact retention periods remain a business decision.

Compliance applicability and exact retention requirements require business and security confirmation.

### 6.5 Scalability and Future Growth

**Approved direction: Future-ready architecture.**

The analytical platform should accommodate additional business systems in the future without expanding the current migration scope.

| ID | Requirement |
|---|---|
| SC-01 | Support expected operational data growth through a scalable Azure SQL Database sizing and capacity approach. |
| SC-02 | Allow Azure SQL Database capacity to be adjusted as operational workload grows. |
| SC-03 | Support historical data growth in ADLS Gen2 using suitable storage organization and lifecycle practices. |
| SC-04 | Scale Databricks processing resources independently of operational database capacity where appropriate. |
| SC-05 | Provide reusable ingestion patterns that can accommodate additional sources in future. |
| SC-06 | Keep ingestion configuration and metadata-driven behaviour extensible without embedding source-specific assumptions throughout the pipeline. |
| SC-07 | Maintain source identity, lineage and isolation so future source onboarding does not compromise traceability. |
| SC-08 | Keep analytical workloads independent from operational transaction processing. |
| SC-09 | Allow future analytical datasets and reporting outputs to be added without redesigning the entire platform. |

Potential future sources include:

- E-commerce platforms.
- Point-of-sale systems.
- Inventory management systems.
- CRM platforms.

These are illustrative future possibilities only and are excluded from the current implementation scope.

The architecture should be extensible without overengineering or purchasing excessive capacity for the current proof of concept.

### 6.6 Maintainability and Operational Support

The solution must remain maintainable, observable, recoverable and supportable after go-live.

#### Monitoring and Operational Requirements

| ID | Requirement |
|---|---|
| MON-01 | Monitor ADF pipelines, Databricks jobs and relevant platform services, including execution state and duration. |
| MON-02 | Maintain structured operational logs with correlation, batch and run identifiers to support end-to-end troubleshooting. |
| MON-03 | Alert on pipeline/job failures, synchronization lag, reconciliation failures and relevant service availability issues. |
| MON-04 | Track operational metrics including execution duration, throughput, backlog, failures and other agreed capacity/cost indicators. |

#### Maintainability and Support Requirements

| ID | Requirement |
|---|---|
| OPS-01 | Store code, SQL scripts, YAML/metadata definitions and infrastructure scripts in version control. |
| OPS-02 | Separate environment-specific configuration from code and securely manage secrets. |
| OPS-03 | Maintain operational, troubleshooting, recovery and support runbooks. |
| OPS-04 | Define platform ownership, support responsibilities and escalation paths. |
| OPS-05 | Use repeatable deployment processes and controlled change management. |
| OPS-06 | Complete documentation, knowledge transfer and operational readiness checks before handover. |

Azure Monitor and Log Analytics are candidate Azure-native monitoring and logging services.

Tool selection, alert thresholds, log retention settings and support ownership will be finalized during architecture and operational design.

---

## 7. Acceptance, Governance and Sign-Off

### 7.1 Cutover Readiness Gate

Cutover approval requires:

- Completion of agreed structural, data-level and business-level validation.
- Exact reconciliation of approved records.
- Investigation and approval of all exceptions.
- Successful synchronization to the cutover boundary.
- Demonstrated recovery and rollback procedures.
- Security readiness and access validation.
- Operational support readiness and documented runbooks.
- No unresolved critical discrepancy.

Cutover must not proceed solely because the initial data load completed successfully.

### 7.2 Requirement Status Convention

| Status | Meaning |
|---|---|
| Approved | Business requirement or direction explicitly accepted for this project. |
| Provisional | Planning target recommended for use until business/technical validation confirms or changes it. |
| To be designed | Requirement is approved, but the implementation mechanism is not yet selected. |
| To be validated | Evidence or testing is required to prove feasibility or achievement. |

### 7.3 Approval Record

| Approval Role | Name | Status / Date |
|---|---|---|
| Business Sponsor / Product Owner | To be assigned | Pending formal project sign-off |
| Data / Migration Lead | To be assigned | Requirements reviewed and approved during planning discussions; formal sign-off pending |
| Security / Platform Owner | To be assigned | Security design and compliance applicability review pending |

---

## 8. Assumptions, Dependencies and Open Decisions

The following items require resolution during architecture, design or business validation.

| ID | Item | Disposition / Next Activity |
|---|---|---|
| OD-01 | PostgreSQL change-capture strategy | **Open.** Assess logical decoding/CDC options, connector capabilities, permissions, transaction ordering, retention and recovery. No CDC configuration is currently established. |
| OD-02 | Full-load snapshot and change-capture boundary | **Open.** Design a consistent snapshot and a no-gap/no-overlap transition to incremental processing. |
| OD-03 | 5–15 minute synchronization interval | **Provisional.** Validate source impact, connector latency, throughput and business freshness expectations. |
| OD-04 | 60-minute RTO target | **Provisional.** Confirm business acceptance and demonstrate recovery within the target. |
| OD-05 | Zero-loss requirement | **Approved business requirement.** Prove for planned migration/cutover/rollback scenarios; do not represent as achieved until tested. |
| OD-06 | Cutover downtime tolerance | Minimal downtime approved as the direction; exact maximum outage duration remains to be agreed. |
| OD-07 | Rollback after target writes | **Open.** Define reverse synchronization or another controlled method to preserve target-side transactions. |
| OD-08 | Analytical feed source | **Open.** Decide whether analytics initially ingest from PostgreSQL and later switch to Azure SQL Database, or use Azure SQL Database as the final operational feed. |
| OD-09 | Target `migration_ops` design | **Open.** Finalize control, watermark, audit, reconciliation and error metadata structures. |
| OD-10 | Application and consumer dependencies | **Open.** Identify actual consumers, connection requirements, SQL compatibility and cutover coordination. Application build/migration remains out of scope. |
| OD-11 | Security and compliance | **Open.** Confirm applicable regulatory obligations, identity/network patterns, audit requirements and production-data handling. |
| OD-12 | Retention periods | **Open.** Business owners must define operational, backup, temporary extract and evidence retention durations. |
| OD-13 | Monitoring and support tooling | **Open.** Select services, thresholds, log retention, ownership and escalation arrangements during design. |
| OD-14 | Growth and capacity assumptions | **Open.** Obtain business growth expectations and size the target based on measured workloads; avoid over-provisioning the POC. |

### 8.1 Important Assumptions

- The current source remains PostgreSQL `retail_legacy`.
- The approved business migration scope consists of the eight `tpch` tables.
- Source `retail_ops` objects are implementation/support artifacts and are not business migration objects.
- Existing dashboard views are treated as reporting logic to be recreated in Databricks Gold.
- No application has been implemented in the current POC.
- The current dataset is TPC-H benchmark data, not production data.
- Azure Data Factory is a proposed orchestration and data-movement service; the final change-capture approach is not yet selected.
- Future data-source integration is an architectural consideration, not current implementation scope.

---

## 9. Next Lifecycle Activities

This requirements specification is the baseline input to Migration Architecture & Planning and subsequent Migration Design.

The next activities are to:

1. Resolve architecture-level open decisions.
2. Select and validate the synchronization and change-capture approach.
3. Define the full-load snapshot and incremental synchronization boundary.
4. Define target schemas and source-to-target mappings.
5. Establish security, identity and network design.
6. Decide the operational-to-analytical data flow.
7. Define migration control and reconciliation structures.
8. Convert approved requirements into detailed technical designs and executable test cases.

The companion Source System Assessment provides the evidence-based baseline for the existing PostgreSQL environment.

This specification captures the business and project requirements that govern how that source is to be migrated and modernized.

---

**End of Document**
