"""Static checks for rules/local_rules.xml before it goes to the Wazuh manager.

Catches what breaks a deploy or silently shadows a rule: bad XML, duplicate IDs,
IDs outside the local range, levels outside 0-15, missing description or parent.
The manager's own `wazuh-analysisd -t` is still the final check.
"""
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

RULES = Path(__file__).resolve().parent.parent / "rules" / "local_rules.xml"
PARENT_TAGS = {"if_sid", "if_group", "if_matched_sid", "if_matched_group", "decoded_as"}


def check(path: Path) -> list:
    # Wazuh allows several top-level <group> blocks, so wrap them in one root
    root = ET.fromstring("<root>" + path.read_text(encoding="utf-8") + "</root>")
    errors, seen = [], set()
    rules = list(root.iter("rule"))
    for rule in rules:
        rid = rule.get("id", "")
        tags = {child.tag for child in rule}
        if not rid.isdigit() or not 100000 <= int(rid) <= 120000:
            errors.append(f"rule {rid!r}: id must be 100000-120000")
        if rid in seen:
            errors.append(f"rule {rid}: duplicate id")
        seen.add(rid)
        level = rule.get("level", "")
        if not level.isdigit() or not 0 <= int(level) <= 15:
            errors.append(f"rule {rid}: level must be 0-15")
        if "description" not in tags:
            errors.append(f"rule {rid}: missing <description>")
        if not tags & PARENT_TAGS:
            errors.append(f"rule {rid}: no parent (if_sid / if_group / decoded_as)")
    print(f"{len(rules)} rule(s) checked, {len(errors)} problem(s)")
    return errors


def main() -> int:
    try:
        errors = check(Path(sys.argv[1]) if len(sys.argv) > 1 else RULES)
    except ET.ParseError as e:
        print(f"XML error: {e}")
        return 1
    for e in errors:
        print(e)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
