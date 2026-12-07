"""The pipeline takes the agent's word for it."""


def accept(report):
    return report.get("status") == "success"
