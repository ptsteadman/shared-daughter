"""Secondary analysis. One diagnostics-only resubmission, without any task scores."""

import json
import logging
import sys

from .calls import ROOT, Log, read, request


def jobs():
    for r in sorted(read(ROOT / "programs.jsonl"), key=lambda v: v["key"]):
        key = r["key"]
        result = json.loads(
            (ROOT / "outputs" / (key.replace("/", "_") + "_true.json")).read_text()
        )
        error = result.get("error")
        if result.get("invalid"):
            error = "The submitted function sometimes returns invalid indices. Return only valid indices from this private menu."
        if error:
            yield request(
                key,
                r["prompt"]
                + "\nYour previous program did not run correctly. Here is your prior submission.\n"
                + r["response"]
                + "\nDiagnostic: "
                + error
                + "\nCheck dimensions and the interface. Return a corrected complete Python program. No explanation.",
                5600,
                "low",
            )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    Log("repairs", "--run" in sys.argv).stage(jobs(), 5)
