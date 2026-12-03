# AMOS Database & APN 8 Trace Reference Rules

## 1. APN 8 Log Format Mechanics
- **Reverse Chronological Order:** Row 0 is the latest SQL statement; the bottom row is the first SQL statement executed by the screen/action.
- **Two-Phase Logging:**
  - Start line: `(1ms) SELECT ...`
  - End line: `(2ms/15rows/1.4kb) SELECT ...`
  - Always filter for lines containing `/rows/` to avoid double-counting queries and to inspect actual row counts returned during the user session.

## 2. AMOS SQL Browser Constraints (PostgreSQL Backend)
- **Parser Entry Rule:** Every batch must begin directly with `SELECT`, `INSERT`, `UPDATE`, or `DELETE`. Leading `WITH` clauses (CTEs) and leading `--` or `/* */` comments fail with *"A batch has to begin with a select/update/insert/delete-command"*.
- **String Aggregation:** Use PostgreSQL `STRING_AGG(expr, delimiter ORDER BY ...)` instead of Oracle `LISTAGG`.
- **Soft Deletes:** Most AMOS operational tables mark deleted/cancelled rows with `status = 9`. Always include `status <> 9`.

## 3. Core Operational Table Relationships
- **Open ADD (MEL / HIL) Standard Filter on `wo_header`:**
  - `wo_header.event_perfno_i > 0`
  - `wo_header.workorderno_display IS NOT NULL`
  - `wo_header.state = 'O'`
  - `wo_header.type = 'C'`
  - `(wo_header.mel_code IN ('A', 'B', 'C', 'D', 'L', 'F') OR wo_header.hil = 'Y')`
  - `wo_header.event_type NOT IN ('Q', 'T')`
- **Header Extensions (`1:0..1` via `event_perfno_i`):**
  - `wo_header_crx`: `add_ata_chapter`, `aog_risk`, `daily_check`, `transit_check`, `weekly_perf`.
  - `wo_header_4`: `mel_detailno_i`, `mel_sla`, `ops_proc_req`, `cost_type`, `costcenter`.
  - `wo_header_more`: `mel_chapter`, `wo_class`, `tal`, `corrosion`, `srm_repair`, `struc_damage`.
- **Descriptions & Actions:**
  - Descriptions: `wo_header.event_perfno_i` -> `workstep_link.event_perfno_i` -> `workstep_link.descno_i` -> `wo_text_description.descno_i` (ordered by `workstep_link.sequenceno`).
  - Actions: `wo_header.event_perfno_i` -> `wo_text_action.event_perfno_i` (ordered by `action_date`, `action_time`, `actionno_i`).
- **Due Dates & Deferral History:**
  - Active forecast: `forecast.event_perfno_i` (`expected_date`, `expected_time`, `togo`, `est_mh`) -> `forecast_dimension.event_perfno_i` (`dimension`, `interval_value`, `absolute_due_at_ac`).
  - Transfer/Extension history: `wo_transfer.event_perfno_i` (`event_transferno_i`, `defer`, `transfer_type`, `reason_code`, `is_last_transfer`) -> `wo_transfer_dimension.event_transferno_i`.
- **Workpack Assignment:**
  - Current assignment: `wp_assignment.event_perfno_i` (`status <> 9`) -> `wp_header.wpno_i`.
  - Historical WP content (includes deassigned items): `wp_content.event_perfno_i` -> `wp_header.wpno_i`.
- **Manhours, Material, Resources & Links:**
  - Manhours: `time_captured.primkey = wo_header.event_perfno_i` (`mime_type IN ('WO', 'MET', 'SCA', 'JCA', 'CR', 'NT')`) -> `time_captured_additional.bookingno_i`.
  - Material requests: `part_request_2.event_key = workstep_link.workstep_linkno_i` (`event_type = 'WSL'`) -> `part.partno_i`.
  - Resource requests: `rm_resource_request.request_owner_amos_key = workstep_link.workstep_linkno_i` (`request_owner_amos_type = 'WS'`).
  - References/Links: `db_link.source_pk` (`::text` of `event_perfno_i` for `WO`, `descno_i` for `WS`, `actionno_i` for `WOA`).
