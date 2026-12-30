# Source System Assessment Report

## 1. Document Control

| Attribute | Details |
|---|---|
| Project | Retail Data Platform Modernization |
| Document | Source System Assessment Report |
| Source Database | `retail_legacy` |
| Source Database Engine | PostgreSQL |
| Target Database | Azure SQL Database |
| Target Database Name | `retail_modernized` |
| Assessment Status | In Progress |
| Document Version | 0.1 |
| Assessment Date | 2026-12-29 |

## 2. Purpose

The purpose of this assessment is to understand the existing source database environment, its structure, data characteristics, dependencies, workloads, and technical limitations before executing the database migration.

The assessment will provide the technical evidence required to:

- Understand the existing source environment.
- Identify database objects and their relationships.
- Evaluate data quality and data volumes.
- Identify source-to-target compatibility considerations.
- Discover migration risks and potential blockers.
- Support migration strategy and implementation planning.

The assessment findings will be used as input to the subsequent migration design and planning activities.

## 3. Assessment Scope

The source system assessment covers the following areas:

| # | Assessment Area | Description | Status |
|---|---|---|---|
| 1 | Environment Assessment | Database engine, version, operating system, configuration and storage | In Progress |
| 2 | Database Inventory | Database and schema inventory | Pending |
| 3 | Database Object Inventory | Tables, views, sequences, functions, procedures and triggers | Pending |
| 4 | Schema Assessment | Columns, data types, constraints, indexes and defaults | Pending |
| 5 | Data Profiling | Row counts, nulls, distinct values and data distributions | Pending |
| 6 | Dependency Assessment | Relationships and object dependencies | Pending |
| 7 | Workload Assessment | Query patterns, performance and processing characteristics | Pending |
| 8 | Compatibility Assessment | PostgreSQL-to-Azure SQL compatibility | Pending |
| 9 | Risk Assessment | Technical risks, migration challenges and mitigation considerations | Pending |

## 4. Assessment Methodology

The assessment follows a combination of automated technical discovery and manual engineering analysis.

### 4.1 Automated Assessment

Repeatable technical discovery and profiling activities will be automated using Python and PostgreSQL-specific queries.

The automation framework will collect technical metadata, execute profiling checks, and generate structured evidence for assessment and reporting.

Examples include:

- Database and schema inventory.
- Table and column metadata.
- Data type inventory.
- Primary and foreign key discovery.
- Index and constraint inventory.
- Row counts and data profiling.
- Database configuration and environment metadata.

### 4.2 Manual Engineering Assessment

Activities requiring engineering judgment will be reviewed manually.

Examples include:

- Interpreting technical assessment findings.
- Identifying business and application dependencies.
- Evaluating compatibility implications.
- Assessing migration complexity.
- Identifying risks and defining mitigation strategies.
- Recommending migration approaches.

### 4.3 Evidence Management

Assessment evidence will be retained in structured formats such as JSON and CSV.

The findings and engineering conclusions will be documented in this report and the accompanying assessment workbook.

Each finding should be traceable to its supporting evidence wherever practical.

## 5. Source Environment Assessment

### 5.1 Source Environment Overview

The source database selected for this migration project is `retail_legacy`, hosted on a locally installed PostgreSQL instance running on Windows.

The source database contains the TPC-H benchmark dataset, which is being used to simulate a relational database migration scenario.

The TPC-H dataset is benchmark-oriented analytical data and should not be interpreted as a complete representation of a real operational retail application.

### 5.2 Database Environment Inventory

The following information was collected directly from the PostgreSQL source database.

| Attribute | Collected Value |
|---|---|
| Database Name | `retail_legacy` |
| Connected User | `postgres` |
| Database Engine | PostgreSQL |
| Database Version | 19.0 |
| Operating Platform | Windows |
| Platform Architecture | x86_64 |
| Compiler | MSVC 19.44.35230 |
| Server Architecture | 64-bit |
| Server Encoding | UTF8 |
| Database Collation | English_India.1252 |
| Character Classification | English_India.1252 |
| Timezone | Asia/Calcutta |
| Server Start Time | 2026-12-29 07:26:38.821103+05:30 |
| Operating System | Microsoft Windows 11 Home |
| OS Version | 10.0.22631 |
| OS Build | 22631 |
| OS Architecture | 64-bit |

### 5.3 Evidence Collection Query

The following PostgreSQL query was executed through pgAdmin to collect the database environment metadata.

```sql
SELECT
    current_database() AS database_name,
    current_user AS connected_user,
    version() AS postgres_version,
    current_setting('server_encoding') AS server_encoding,
    d.datcollate AS collation,
    d.datctype AS character_classification,
    current_setting('TimeZone') AS timezone,
    pg_postmaster_start_time() AS server_start_time
FROM pg_database d
WHERE d.datname = current_database();
```

**Evidence Reference:** `ENV-EV-001`

**Collection Method:** Manual SQL execution through pgAdmin.

**Automation Status:** To be incorporated into the Python source assessment framework.

### 5.4 Initial Technical Observations

#### Database Engine and Version

The source database is running PostgreSQL 19.0.

The exact source engine version must be considered when evaluating PostgreSQL-specific features, data types, SQL behaviour, and compatibility with Azure SQL Database.

#### Operating Platform

PostgreSQL reports a 64-bit Windows platform.

The host operating system is Microsoft Windows 11 Home, version 10.0.22631, build 22631, 64-bit. PostgreSQL is running on this Windows environment.

#### Character Encoding

The source database uses UTF8 encoding.

Character encoding compatibility and preservation must be validated during migration, particularly for multilingual and special-character data.

#### Collation and Character Classification

The database uses `English_India.1252` for both collation and character classification.

Sorting, comparison, case-sensitivity and locale-dependent behaviour should be evaluated against the selected Azure SQL database collation.

Identical collation names or locale labels across database platforms should not be assumed to produce identical behaviour.

#### Timezone

The configured database timezone is `Asia/Calcutta`.

Timestamp handling must be reviewed during migration, especially the differences between PostgreSQL `timestamp without time zone` and `timestamp with time zone`, and their corresponding target representations.

#### Preliminary Assessment Conclusion

The initial environment metadata has been successfully collected.

No migration blocker has been established from these findings alone. Additional environment, configuration, storage and compatibility assessments are required before determining migration readiness.

### 5.5 PostgreSQL Server Configuration Assessment

#### 5.5.1 Configuration Overview

PostgreSQL server configuration was collected using the `pg_settings` system view.

The assessment reviewed configuration parameters related to connectivity, memory, performance, storage, durability, replication, maintenance and logging.

**Evidence Reference:** `ENV-EV-003`

**Collection Method:** SQL query through pgAdmin.

**Automation Status:** To be incorporated into the Python source assessment framework.

#### 5.5.2 Key Configuration Findings

| Category | Parameter | Current Value |
|---|---|---|
| Connectivity | port | 5432 |
| Connectivity | listen_addresses | * |
| Connectivity | max_connections | 100 |
| Security | password_encryption | scram-sha-256 |
| Security | ssl | off |
| Memory | shared_buffers | 128 MB |
| Memory | work_mem | 4 MB |
| Memory | maintenance_work_mem | 64 MB |
| Memory | effective_cache_size | 4 GB |
| Storage | data_directory | F:/tools/postgres/data |
| Storage | fsync | on |
| Storage | full_page_writes | on |
| Storage | data_checksums | on |
| WAL | wal_level | replica |
| WAL | archive_mode | off |
| WAL | max_wal_senders | 10 |
| WAL | max_replication_slots | 10 |
| WAL | max_wal_size | 1 GB |
| Maintenance | autovacuum | on |
| Logging | logging_collector | on |
| Logging | log_destination | stderr |

#### 5.5.3 Technical Observations

**Connectivity**

The PostgreSQL instance listens on all available network interfaces. The actual accessibility of the database depends on host firewall rules and PostgreSQL client authentication configuration.

Further security assessment is required.

**Security**

SCRAM-SHA-256 password encryption is configured. PostgreSQL SSL is disabled.

The authentication configuration, network exposure and encryption requirements should be reviewed before considering production deployment.

**Memory and Performance**

The server has 128 MB configured for shared buffers, with 4 MB work memory and 64 MB maintenance work memory.

These settings provide a baseline for understanding the current environment. Actual workload performance and target sizing require separate assessment.

**Storage and Durability**

Data synchronization, full-page writes and data checksums are enabled.

The PostgreSQL data directory is located at `F:/tools/postgres/data`.

Storage capacity and database size will be assessed separately.

**Replication and Change Capture**

The current WAL level is `replica`, and WAL archiving is disabled.

Although replication-related parameters are configured, the current settings do not establish readiness for logical change data capture.

If logical replication is selected for incremental migration, the required configuration changes and operational implications must be evaluated.

**Maintenance and Logging**

Autovacuum and the PostgreSQL logging collector are enabled.

These settings provide baseline maintenance and diagnostic capabilities.

#### 5.5.4 Preliminary Migration Implications

| Finding | Potential Migration Implication | Further Action |
|---|---|---|
| WAL level is replica | Logical change capture may require configuration changes | Evaluate incremental migration strategy |
| WAL archiving is disabled | No current WAL archive-based recovery process is evidenced | Review backup and recovery arrangements |
| SSL is disabled | Connection encryption needs review for production connectivity | Review security requirements |
| Listen addresses is * | Network accessibility needs verification | Inspect pg_hba.conf and Windows firewall |
| Autovacuum is enabled | Automatic maintenance is configured | No immediate migration action |

These observations are preliminary and should not be treated as confirmed migration blockers.

#### 5.5.5 Assessment Conclusion

The PostgreSQL configuration inventory has been collected successfully.

The configuration provides sufficient information for initial environment assessment. Additional investigation is required to determine production security posture, backup and recovery arrangements, workload performance, and suitability for incremental data synchronization.

No configuration changes have been made as part of this assessment.

#### 5.6 Database Storage Assessment

| Attribute | Observed Value |
|---|---|
| Database | `retail_legacy` |
| Current database size | 54 MB |
| Database size in bytes | 56,588,831 |
| Collection method | PostgreSQL `pg_database_size()` |
| Assessment status | Completed |

**Observation**

The `retail_legacy` database currently occupies approximately 54 MB. This represents the current database footprint and should not be treated as the projected production storage requirement.

Storage planning will require additional consideration of expected data growth, indexes, transaction logs, temporary operations, and target-platform storage overhead.

**Evidence:** `ENV-EV-004` – Database size assessment.

#### 5.7 Table-Level Storage Assessment

Table-level storage profiling was performed across the non-system schemas using PostgreSQL relation-size functions.

**Largest database objects**

| Schema | Table | Total Size | Table Data | Indexes |
|---|---|---:|---:|---:|
| retail_ops | lineitem_stage | 21 MB | 18 MB | 2,408 KB |
| tpch | lineitem | 10 MB | 9,032 KB | 1,336 KB |
| retail_ops | orders_stage | 4,912 KB | 4,264 KB | 608 KB |
| retail_ops | partsupp_stage | 3,240 KB | 2,864 KB | 336 KB |
| tpch | orders | 2,464 KB | 2,088 KB | 344 KB |
| tpch | partsupp | 1,632 KB | 1,408 KB | 192 KB |

**Assessment observations**

- The `lineitem` table is the largest source dataset in the `tpch` schema.
- Migration staging tables in `retail_ops` contribute significantly to the current database footprint.
- Staging data must be distinguished from original source data when estimating migration volume and target storage.
- Index storage contributes additional space beyond the underlying table data.
- Migration metadata and rejected-record tables have comparatively small storage footprints.
- The current dataset is a small TPC-H benchmark dataset and should not be used as a production-scale capacity estimate.

**Assessment conclusion**

Table-level storage profiling is completed. The results provide an initial view of data distribution and index overhead. Production storage sizing will require representative data volumes, expected growth, and target-platform overhead.

**Evidence:** `ENV-EV-005` – Table-level storage inventory, collected using PostgreSQL relation-size functions.

#### 5.8 Client Connection and Authentication Assessment

PostgreSQL client authentication rules were inspected using the `pg_hba_file_rules` system view.

**Observed configuration**

| Connection Type | Permitted Address | Authentication |
|---|---|---|
| Local | Local connections | SCRAM-SHA-256 |
| Host | 127.0.0.1 | SCRAM-SHA-256 |
| Host | ::1 | SCRAM-SHA-256 |
| Replication local | Local connections | SCRAM-SHA-256 |
| Replication host | 127.0.0.1 | SCRAM-SHA-256 |
| Replication host | ::1 | SCRAM-SHA-256 |

**Assessment observations**

- All inspected authentication rules use SCRAM-SHA-256.
- TCP client access is currently restricted to IPv4 and IPv6 loopback addresses.
- No remote client address ranges are explicitly permitted by the inspected rules.
- Replication authentication rules are present but do not establish logical replication readiness.
- The existing configuration is suitable for local development connectivity but does not currently provide an explicit authentication rule for a remote migration runtime.

**Migration implications**

If ADF Self-hosted Integration Runtime is installed on a separate machine, PostgreSQL connectivity will require a controlled network path and an appropriate authentication rule. Any configuration change must be reviewed and approved before implementation.

**Assessment conclusion**

Authentication configuration inspection is completed. Remote connectivity readiness remains subject to network, firewall, and deployment-location assessment.

**Evidence:** `ENV-EV-006` – PostgreSQL client authentication rules, collected using `pg_hba_file_rules`.

#### 5.9 Network Listening Configuration Assessment

PostgreSQL network listening sockets were inspected using the Windows PowerShell `Get-NetTCPConnection` command.

**Observed configuration**

| Attribute | Observed Value |
|---|---|
| PostgreSQL port | 5432 |
| IPv4 listening address | `0.0.0.0` |
| IPv6 listening address | `::` |
| Socket state | LISTEN |
| Owning process ID | 9116 |
| Configured `listen_addresses` | `*` |

**Assessment observations**

- PostgreSQL listens on all available IPv4 and IPv6 network interfaces.
- The listening configuration makes the database potentially reachable through network interfaces.
- The inspected `pg_hba.conf` rules currently restrict TCP client authentication to loopback addresses.
- Actual remote connectivity also depends on Windows Firewall and other network controls.
- Listening on all interfaces should not be interpreted as confirmation of unrestricted remote access.

**Migration implications**

The current configuration requires network security review before introducing a remote migration runtime. Connectivity should be restricted to explicitly approved source and client endpoints.

**Assessment conclusion**

Network listening inspection is completed. Remote accessibility remains unverified pending firewall assessment.

**Evidence:** `ENV-EV-007` – PostgreSQL listening socket inventory, collected using PowerShell.

### 5.7 Outstanding Environment Assessment Activities

| Assessment Activity | Evidence Required | Status |
|---|---|---|
| Windows OS assessment | Edition, version, build and architecture | Completed |
| PostgreSQL configuration | Relevant server configuration parameters | Pending |
| Storage assessment | Data directory, database size and available disk capacity | Pending |
| PostgreSQL extensions | Installed extensions and versions | Pending |
| Access and security assessment | Roles, privileges and authentication configuration | Pending |

## 6. Database and Schema Inventory

**Status: Pending**

This section will document the source database and schema inventory.

The assessment will identify:

- Available databases.
- Database ownership.
- Available schemas.
- Schema ownership.
- Object counts by schema and object type.
- Relevant database-level settings.

The inventory will be maintained in the assessment workbook and supported by automated discovery evidence.

## 7. Database Object and Schema Assessment

**Status: Pending**

This assessment will identify and document the database objects within the source system.

The scope includes:

- Tables and columns.
- Data types and nullability.
- Primary keys and foreign keys.
- Unique and check constraints.
- Indexes.
- Default expressions.
- Views and materialized views.
- Sequences.
- Functions and procedures.
- Triggers.

The collected metadata will be used to understand the source schema and identify objects requiring conversion or special handling in Azure SQL Database.

## 8. Data Volume and Profiling Assessment

**Status: Pending**

The data profiling assessment will evaluate the volume, distribution and quality of source data.

The assessment will include:

- Table row counts.
- Table and database sizes.
- Null value analysis.
- Distinct value counts.
- Duplicate record checks.
- Minimum and maximum values.
- Date range analysis.
- Referential integrity checks.
- Relevant domain and data quality checks.

The results will support migration sizing, data movement planning and reconciliation design.

## 9. Dependency Assessment

**Status: Pending**

The dependency assessment will identify relationships between database objects and external consumers.

The assessment will consider:

- Primary and foreign key relationships.
- View dependencies.
- Function and procedure dependencies.
- Trigger dependencies.
- Application dependencies.
- Reporting and dashboard dependencies.
- External integrations and scheduled processes, where applicable.

Dependencies will be considered when defining migration sequencing and cutover requirements.

## 10. Workload and Performance Assessment

**Status: Pending**

This assessment will examine how the source database is used and identify relevant workload characteristics.

The scope includes:

- Frequently executed queries.
- Query execution characteristics.
- Batch processing patterns.
- Concurrent workload considerations.
- Resource utilisation, where available.
- Performance-sensitive operations.
- Business-critical processing windows.

The findings will help establish target sizing and performance validation requirements.

## 11. Source-to-Target Compatibility Assessment

**Status: Pending**

This assessment will evaluate the compatibility of PostgreSQL database objects and behaviours with Azure SQL Database.

The scope includes:

- Data type mappings.
- SQL syntax differences.
- Constraints and indexes.
- Default expressions.
- Functions and procedures.
- Sequences and identity behaviour.
- Collation and string comparison behaviour.
- Timezone and timestamp handling.
- PostgreSQL-specific features.
- Unsupported or partially supported functionality.

Each identified incompatibility will be documented with its impact and proposed conversion or remediation approach.

## 12. Migration Risk Register

**Status: Pending**

The risk assessment will capture identified migration risks and their potential impact.

Each risk will include:

| Attribute | Description |
|---|---|
| Risk ID | Unique risk identifier |
| Risk Description | Description of the identified risk |
| Category | Technical, data, operational, security or performance |
| Likelihood | Probability of occurrence |
| Impact | Potential consequence |
| Severity | Overall risk classification |
| Mitigation | Proposed mitigation or remediation |
| Status | Open, In Progress, Mitigated or Closed |

Risks will be recorded based on actual evidence and engineering analysis rather than assumptions.

## 13. Overall Assessment Summary

**Status: Pending**

This section will be completed after all assessment areas have been reviewed.

It will summarise:

- Source system characteristics.
- Database size and complexity.
- Key technical findings.
- Data quality observations.
- Compatibility concerns.
- Migration risks.
- Outstanding dependencies.
- Recommended migration strategy.
- Readiness for detailed migration planning.

## 14. Evidence Register

| Evidence ID | Assessment Area | Evidence Description | Collection Method | Status |
|---|---|---|---|---|
| ENV-EV-001 | Environment | PostgreSQL database environment metadata | SQL query through pgAdmin | Collected |
| ENV-EV-002 | Environment | Windows operating system details | PowerShell / CIM | Collected |
| ENV-EV-003 | Environment | PostgreSQL configuration parameters | PostgreSQL system metadata | Collected |
| ENV-EV-004 | Environment | Database and storage size | PostgreSQL metadata and host inspection | Collected |

Additional evidence references will be added as assessment activities are completed.

## 15. Document Revision History

| Version | Date | Description |
|---|---|---|
| 0.1 | 2026-12-29 | Initial report created and first environment assessment findings recorded |
