import asyncio
import json


async def generate_paid_report(order_id: str) -> str:
    """Return a deterministic serialized report a real exporter will replace.

    This function is deliberately the only fixture boundary in the backend. A
    future implementation can call the existing Next.js report exporter with
    `order_id` as its idempotency key without changing the Reboot workflow.
    The fixture is derived from checked-in public 2025/2026 Appeal Prepper data
    for APN 0027-064; it contains no owner, contact, or payment information.
    """

    await asyncio.sleep(0.35)
    return json.dumps(
        {
            "artifact_ref": f"appeal-prepper://reports/{order_id}/2026",
            "summary": (
                "Demo report snapshot generated from checked-in 2025/2026 "
                "public evidence."
            ),
            "subject_label": "768 Bay St, San Francisco",
            "subject_apn": "0027-064",
            "assessment_summary": (
                "Provisional 2026 assessment estimate: $1,750,000 "
                "(carried forward from the 2025 closed roll)"
            ),
            "appeal_signal": (
                "No current appeal signal. The provisional assessment "
                "estimate is below the supported comparison range."
            ),
            "supported_range": "$1.92M–$2.64M",
            "comparables": [
                {
                    "address": "935 Filbert St #4",
                    "event_date": "January 6, 2026",
                    "value": "$1,975,000",
                    "recorded_facts": "1,614 sq ft · 3 bd · 2 ba",
                    "source": (
                        "Recorded consideration · document 2026000454"
                    ),
                },
                {
                    "address": "1060 Francisco St",
                    "event_date": "October 31, 2025",
                    "value": "$3,400,000",
                    "recorded_facts": "1,836 sq ft · 2 bd · 2 ba",
                    "source": (
                        "Recorded consideration · document 2025091933"
                    ),
                },
                {
                    "address": "757 North Point St #7",
                    "event_date": "November 3, 2025",
                    "value": "$1,775,000",
                    "recorded_facts": "1,540 sq ft · 2 bd · 2 ba",
                    "source": (
                        "Recorded consideration · document 2025092239"
                    ),
                },
            ],
            "evidence_checklist": [
                "Confirm the 2026 assessment against the owner's notice.",
                "Verify consideration and arm's-length status for each peer.",
                (
                    "Review condition, view, floor, parking, and HOA "
                    "differences."
                ),
            ],
            "next_steps": [
                (
                    "Keep the report with the assessment notice and source "
                    "documents."
                ),
                (
                    "Recheck the comparison set if the confirmed assessment "
                    "differs from the provisional estimate."
                ),
                (
                    "Confirm current City filing rules, deadline, and fee "
                    "before filing."
                ),
            ],
            "data_version": (
                "appeal-prepper-current-year-evidence-v1 · "
                "transparent-peer-v1.0-published-framework-zoning"
            ),
            "evidence_cutoff": "March 31, 2026",
            "limitations": [
                (
                    "The assessment is provisional until confirmed from the "
                    "owner's 2026 notice."
                ),
                (
                    "Public records do not establish interior condition, "
                    "view, floor, parking, or HOA economics."
                ),
                (
                    "Recorded consideration does not by itself prove an "
                    "arm's-length sale."
                ),
            ],
        },
        sort_keys=True,
    )
