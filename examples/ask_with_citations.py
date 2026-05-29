"""Citation-enforced QA over the bundled GST/IT/Companies Act corpus."""
from __future__ import annotations

from gst_ai.agents import Orchestrator
from gst_ai.reporters import to_markdown


def main() -> None:
    qa = Orchestrator().qa
    for q in [
        "What are the conditions for taking input tax credit under GST?",
        "How does Section 87A rebate work in income tax?",
        "Which colour are Saturn's rings?",     # off-corpus — must refuse
    ]:
        print(to_markdown(qa.ask(q)))
        print("\n---\n")


if __name__ == "__main__":
    main()
