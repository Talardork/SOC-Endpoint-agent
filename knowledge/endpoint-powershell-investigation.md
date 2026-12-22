# Endpoint PowerShell Investigation Runbook

## Scope and prerequisites

Use this runbook for suspicious or unauthorized PowerShell activity on managed endpoints. Confirm that the alert came from an approved endpoint telemetry source and preserve the original alert and evidence identifiers. This is an investigation guide, not authority to execute remediation.

## Initial triage

Review the PowerShell process, parent process, command line, user context, endpoint identity, execution time, and source alert severity. Determine whether the activity is expected administrative use, a signed management tool, an approved script, or anomalous behavior. Treat encoded, obfuscated, or downloaded content as requiring additional validation.

## Process ancestry

Trace the process parent chain and identify whether Office applications, browsers, scripting hosts, or unusual services launched PowerShell. Look for child processes, network connections, file writes, persistence mechanisms, and related endpoint detections. Record observed facts separately from hypotheses.

## Evidence to collect

Collect process creation events, command lines, hashes, script block or transcript logs when available, user/session context, endpoint telemetry, and relevant network destinations. If a command or script cannot be reconstructed, mark evidence gaps rather than inferring its purpose.

## Escalation criteria

Escalate for credential access, defense evasion, payload download, suspicious persistence, uncommon outbound connections, or evidence of lateral movement. Do not claim compromise solely from PowerShell use; confirm supporting evidence.

