import json
import os
import sys

# Add current dir to path
sys.path.append(os.getcwd())
try:
    import lca_logic
except ImportError:
    print("Error: Could not import lca_logic")
    sys.exit(1)

# Path to the sample process we analyzed
SAMPLE_PROCESS_PATH = r"C:\Users\alonsomm\OneDrive - UNICAN\Escritorio\Todo\Antigravity SOCA\SOCA JSON\processes\00040ad4-2128-37a1-ba4b-d3e8ac1fb30b.json"


def verify():
    print(f"Loading sample process from: {SAMPLE_PROCESS_PATH}")
    if not os.path.exists(SAMPLE_PROCESS_PATH):
        print("Error: Sample file not found.")
    # Hardcoded path for testing
    root_path = r"C:\Users\alonsomm\OneDrive - UNICAN\Escritorio\Todo\Antigravity SOCA\SOCA JSON"
    # An example process file
    file_path = os.path.join(
        root_path, "processes", "00040ad4-2128-37a1-ba4b-d3e8ac1fb30b.json"
    )

    if not os.path.exists(file_path):
        print(f"File not found: {file_path}")
        return

    # Load and Parse
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    print(f"Analyzing: {data.get('name')}")

    # Test Environmental
    env = lca_logic.calculate_environmental(data)
    print(f"\nEnvironmental Flows detected: {len(env)}")
    if not env:
        print("FAILURE: No environmental flows found.")
    else:
        print("Success: Environmental flows found.")

    # Test Social
    soc = lca_logic.calculate_social_hierarchical(data)
    print(f"\nSocial Hierarchy detected: {len(soc)} stakeholders.")

    count = 0
    uniq_vals = set()
    uniq_raw = set()
    for stakeholder, categories in soc.items():
        print(f"Stakeholder: {stakeholder}")
        for category, items in categories.items():
            print(f"  Category: {category}")
            for item in items[:2]:
                print(f"    - Item: {item['name']}")
                print(f"      Act Val: {item['value']}")
                print(f"      Raw Val: {item.get('raw_value')}")
                print(f"      Risk: {item['risk']}")
                uniq_vals.add(item["value"])
                uniq_raw.add(item.get("raw_value"))
            count += len(items)

    if len(uniq_vals) > 1:
        print(f"\nSuccess: Activity Values differ (Found {len(uniq_vals)} unique).")
    else:
        print(f"\nNote: Activity Values are identical (Found {len(uniq_vals)} unique).")

    if len(uniq_raw) > 1:
        print(f"Success: Raw Values differ (Found {len(uniq_raw)} unique).")
    else:
        print(f"Warning: Raw Values are also identical (Found {len(uniq_raw)} unique).")


if __name__ == "__main__":
    verify()
