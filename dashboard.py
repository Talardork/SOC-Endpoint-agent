import json
import os
from datetime import datetime, timezone

import httpx
import streamlit as st


DEFAULT_API_URL = "http://127.0.0.1:8000"
MAX_UPLOAD_BYTES = 5 * 1024 * 1024
MAX_LOG_CHARS = 20_000

st.set_page_config(
    page_title="SOC Endpoint Investigation Dashboard",
    page_icon="🛡️",
    layout="wide",
)

st.title("SOC Endpoint Investigation Dashboard")
st.caption("Read-only prototype: submit mock alerts and review agent + RAG results.")

api_url = st.sidebar.text_input(
    "FastAPI base URL",
    value=os.getenv(
        "SOC_API_URL",
        st.secrets.get("SOC_API_URL", DEFAULT_API_URL),
    ),
)
top_k = st.sidebar.slider("RAG chunks", min_value=1, max_value=10, value=5)


def post_json(url: str, payload: dict) -> tuple[bool, dict | str]:
    try:
        response = httpx.post(url, json=payload, timeout=60.0)
        response.raise_for_status()
        return True, response.json()
    except httpx.HTTPStatusError as exc:
        try:
            detail = exc.response.json()
        except (json.JSONDecodeError, ValueError):
            detail = exc.response.text
        return False, {"status_code": exc.response.status_code, "detail": detail}
    except httpx.RequestError as exc:
        return False, f"Could not connect to FastAPI: {exc}"


def uploaded_log_evidence(uploaded_file) -> dict | None:
    file_bytes = uploaded_file.getvalue()
    if len(file_bytes) > MAX_UPLOAD_BYTES:
        st.error(
            f"{uploaded_file.name} exceeds the 5 MB upload limit and will not be included."
        )
        return None

    raw_text = file_bytes.decode("utf-8", errors="replace")
    truncated = len(raw_text) > MAX_LOG_CHARS
    content = raw_text[:MAX_LOG_CHARS]
    if truncated:
        content += "\n... [content truncated for the investigation request]"

    data: dict[str, object] = {
        "file_name": uploaded_file.name,
        "content": content,
        "truncated": truncated,
    }

    if uploaded_file.name.lower().endswith(".json") and not truncated:
        try:
            parsed = json.loads(raw_text)
            data = {
                "file_name": uploaded_file.name,
                "format": "json",
                "content": parsed if isinstance(parsed, dict) else {"entries": parsed},
                "truncated": truncated,
            }
        except json.JSONDecodeError:
            data["format"] = "text"

    return {
        "source": "dashboard-upload",
        "type": "log_file",
        "data": data,
    }


with st.sidebar:
    st.markdown("### API status")
    try:
        health_response = httpx.get(f"{api_url.rstrip('/')}/health", timeout=5.0)
        if health_response.status_code == 200:
            st.success("FastAPI is reachable")
        else:
            st.warning(f"Health check returned {health_response.status_code}")
    except httpx.RequestError as exc:
        st.error(f"FastAPI is unreachable: {exc}")

st.subheader("Mock endpoint alert")

col1, col2 = st.columns(2)
with col1:
    alert_id = st.text_input("Alert ID", value="mock-alert-001")
    source = st.text_input("Source", value="mock")
    title = st.text_input("Alert title", value="Suspicious PowerShell activity")
    severity = st.selectbox(
        "Severity",
        ["informational", "low", "medium", "high", "critical"],
        index=3,
    )
with col2:
    endpoint_id = st.text_input("Endpoint ID", value="device-001")
    endpoint_name = st.text_input("Endpoint name", value="WS-FIN-01")
    endpoint_user = st.text_input("Endpoint user", value="jsmith")
    description = st.text_area(
        "Description",
        value="PowerShell launched by an unusual parent process and ran an encoded command.",
        height=120,
    )

evidence_text = st.text_area(
    "Evidence JSON",
    value=json.dumps(
        [
            {
                "source": "mock",
                "type": "process",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "data": {
                    "process_name": "powershell.exe",
                    "parent_process": "winword.exe",
                    "command_line": "[mocked encoded command]",
                },
            }
        ],
        indent=2,
    ),
    height=220,
)

uploaded_logs = st.file_uploader(
    "Upload log files",
    type=["log", "txt", "csv", "json"],
    accept_multiple_files=True,
    help="UTF-8 text/log/CSV/JSON files up to 5 MB each. Text is limited to 20,000 characters per file.",
)
if uploaded_logs:
    st.caption(
        "Upload files: "
        + ", ".join(
            f"{uploaded_file.name} ({uploaded_file.size / 1024:.1f} KB)"
            for uploaded_file in uploaded_logs
        )
    )

if st.button("Run endpoint investigation", type="primary", use_container_width=True):
    try:
        evidence = json.loads(evidence_text)
        if not isinstance(evidence, list):
            st.error("Evidence JSON must be a JSON array.")
            st.stop()
    except json.JSONDecodeError as exc:
        st.error(f"Evidence JSON is invalid: {exc}")
        st.stop()

    for uploaded_file in uploaded_logs or []:
        uploaded_evidence = uploaded_log_evidence(uploaded_file)
        if uploaded_evidence is not None:
            evidence.append(uploaded_evidence)

    alert = {
        "alert_id": alert_id,
        "source": source,
        "received_at": datetime.now(timezone.utc).isoformat(),
        "title": title,
        "description": description,
        "severity": severity,
        "endpoint": {
            "id": endpoint_id,
            "name": endpoint_name or None,
            "user": endpoint_user or None,
            "tags": {},
        },
        "evidence": evidence,
    }

    rag_query = f"{title}\n{description}"
    rag_ok, rag_result = post_json(
        f"{api_url.rstrip('/')}/knowledge/search",
        {"query": rag_query, "top_k": top_k},
    )

    investigation_ok, investigation_result = post_json(
        f"{api_url.rstrip('/')}/agents/endpoint/investigate",
        alert,
    )

    st.divider()
    left, right = st.columns([1.15, 1])

    with left:
        st.subheader("Investigation result")
        if not investigation_ok:
            st.error("Investigation request failed")
            st.json(investigation_result)
        else:
            status_labels = {
                "true_positive": "True Positive",
                "benign_positive": "Benign Positive",
                "false_positive": "False Positive",
                "inconclusive": "Inconclusive",
            }
            status = investigation_result.get("status", "inconclusive")
            status_label = status_labels.get(status, "Inconclusive")
            if status == "true_positive":
                st.error(f"Status: {status_label}")
            elif status == "benign_positive":
                st.warning(f"Status: {status_label}")
            elif status == "false_positive":
                st.info(f"Status: {status_label}")
            else:
                st.warning(f"Status: {status_label}")

            st.markdown("### Summary")
            st.write(investigation_result.get("summary", "No summary returned."))

            st.markdown("### Findings")
            findings = investigation_result.get("findings", [])
            if findings:
                for finding in findings:
                    certainty = finding.get("certainty", "unknown")
                    with st.container(border=True):
                        st.markdown(f"**{certainty.capitalize()}**")
                        st.write(finding.get("statement", ""))
                        references = finding.get("evidence_references", [])
                        if references:
                            st.caption("Evidence references: " + ", ".join(references))
            else:
                st.info("No findings returned.")

            st.markdown("### Recommended actions")
            actions = investigation_result.get("recommended_actions", [])
            if actions:
                for action in actions:
                    st.write(f"- {action}")
            else:
                st.info("No recommended actions returned.")

            st.markdown("### Evidence gaps")
            gaps = investigation_result.get("evidence_gaps", [])
            if gaps:
                for gap in gaps:
                    st.write(f"- {gap}")
            else:
                st.info("No evidence gaps returned.")

            st.markdown("### Citations")
            citations = investigation_result.get("citations", [])
            if citations:
                for citation in citations:
                    st.write(f"- {citation}")
            else:
                st.info("No citations returned.")

    with right:
        st.subheader("Retrieved RAG context")
        if not rag_ok:
            st.error("RAG search request failed")
            st.json(rag_result)
        else:
            results = rag_result.get("results", [])
            if not results:
                st.info("No knowledge chunks retrieved.")
            for result in results:
                with st.container(border=True):
                    st.markdown(
                        f"**{result.get('document', 'Unknown document')}** "
                        f"— {result.get('section', 'Unknown section')}"
                    )
                    st.caption(
                        f"Chunk ID: {result.get('id', 'unknown')} "
                        f"| Score: {result.get('score', 0):.4f}"
                    )
                    st.write(result.get("text", ""))

    with st.expander("Submitted alert JSON"):
        st.json(alert)

