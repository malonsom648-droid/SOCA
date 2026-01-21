import re
import os
import json


# --- Heuristics from calculo.py ---
SOCIAL_KEYWORDS = {
    "forced",
    "labour",
    "labor",
    "child",
    "wage",
    "poverty",
    "gender",
    "rights",
    "employment",
    "corruption",
    "education",
    "safety",
    "human",
    "work",
    "living wage",
    "displaced",
    "unemployment",
    "union",
    "illiteracy",
    "maternity",
    "food insecurity",
    "internet",
    "health expenditure",
    "freedom",
    "traffick",
    "marriage",
    "human rights",
}

RISK_OPPORT_PATTERN = re.compile(
    r";\s*(very\s+high|high|medium|low|very\s+low|no\s+data)\b(?:\s*(risk|opportunity))?",
    flags=re.IGNORECASE,
)

PSILCA_FACTOR = {
    "very low": 0.01,
    "low": 0.1,
    "medium": 1.0,
    "high": 10.0,
    "very high": 100.0,
    "no data": 0.1,
}


def looks_like_social_by_name(name):
    if not name or not isinstance(name, str):
        return False
    nl = name.lower()
    if RISK_OPPORT_PATTERN.search(name):
        return True
    for k in SOCIAL_KEYWORDS:
        if k in nl:
            return True
    return False


def get_exchange_name(ex):
    name = ex.get("name") or ex.get("label") or (ex.get("flow") or {}).get("name")
    if isinstance(name, dict):
        name = name.get("en") if name.get("en") else next(iter(name.values()), None)
    return name


def get_amount(ex):
    try:
        val = ex.get("amount", 0)
        return float(val) if val is not None else 0.0
    except:
        return 0.0


# --- Environmental Logic ---
def calculate_environmental(process, stop_event=None):
    """
    Iterates exchanges and sums up flows that do NOT match social keywords.
    Returns: dict {flow_name: amount}
    """
    env = {}
    exchanges = process.get("exchanges", [])

    # helper for dict normalization if needed (some JSONs have exchanges as dict)
    if isinstance(exchanges, dict):
        tmp = []
        for v in exchanges.values():
            if isinstance(v, list):
                tmp.extend(v)
        exchanges = tmp

    if not isinstance(exchanges, list):
        exchanges = []

    for ex in exchanges:
        if stop_event and stop_event.is_set():
            break
        if not isinstance(ex, dict):
            continue

        name = get_exchange_name(ex)
        if not name:
            continue

        if not looks_like_social_by_name(name):
            amt = get_amount(ex)
            env[name] = env.get(name, 0.0) + amt

    return env


# --- Social Logic ---


# --- Social Logic ---
def calculate_social_hierarchical(process, stop_event=None):
    """
    1. Scans 'socialAspects' to build the hierarchical data.
    2. Uses 'activityValue' and 'rawAmount' directly from the JSON to ensure coherence.

    Returns: dict[Stakeholder][Category] -> list of {name, value, unit/risk, raw_value, raw_unit}
    """
    soc_tree = {}  # soc_tree[stakeholder][category] -> list of items

    social_data = process.get("socialAspects", [])
    if isinstance(social_data, list) and len(social_data) > 0:
        for item in social_data:
            if not isinstance(item, dict):
                continue

            ind = item.get("socialIndicator") or {}
            name = ind.get("name")
            if not name:
                continue

            cat_path = ind.get("category", "Unspecified/Unspecified")
            risk_level = item.get("riskLevel", "")

            # Value & Raw Amount
            # activityValue is the calculated result (Activity Variable * Risk Factor)
            # Use 0.0 if None or non-numeric
            try:
                val = float(item.get("activityValue", 0.0))
            except:
                val = 0.0

            try:
                raw_val = float(item.get("rawAmount", 0.0))
            except:
                raw_val = 0.0

            # clean mapping
            parts = cat_path.split("/")
            if len(parts) >= 2:
                sh = parts[0].strip()
                cat = parts[1].strip()
            elif len(parts) == 1:
                sh = "Unspecified"
                cat = parts[0].strip()
            else:
                sh = "Unspecified"
                cat = "Unspecified"

            if sh not in soc_tree:
                soc_tree[sh] = {}
            if cat not in soc_tree[sh]:
                soc_tree[sh][cat] = []

            soc_tree[sh][cat].append(
                {
                    "name": name,
                    "value": val,
                    "raw_value": raw_val,
                    "unit": risk_level if risk_level else "N/A",
                    "risk": risk_level,
                }
            )

    else:
        # Fallback for Legacy/Flat processes (if no socialAspects)
        exchanges = process.get("exchanges", [])
        if isinstance(exchanges, dict):
            tmp = []
            for v in exchanges.values():
                if isinstance(v, list):
                    tmp.extend(v)
            exchanges = tmp
        if not isinstance(exchanges, list):
            exchanges = []

        for ex in exchanges:
            if stop_event and stop_event.is_set():
                break
            if not isinstance(ex, dict):
                continue

            name = get_exchange_name(ex)
            if not name:
                continue

            if looks_like_social_by_name(name):
                # Legacy calculation
                amount = get_amount(ex)
                factor = 1.0  # default
                match = RISK_OPPORT_PATTERN.search(name)
                risk_display = "Legacy Risk"
                if match:
                    risk_key = match.group(1).lower()
                    factor = PSILCA_FACTOR.get(risk_key, 1.0)
                    risk_display = match.group(0).strip(" ;")

                # If legacy logic, maybe amount is raw?
                val = amount * factor

                sh = "Legacy / Unmapped"
                cat = "General"

                if sh not in soc_tree:
                    soc_tree[sh] = {}
                if cat not in soc_tree[sh]:
                    soc_tree[sh][cat] = []

                soc_tree[sh][cat].append(
                    {
                        "name": name,
                        "value": val,
                        "raw_value": amount,
                        "unit": risk_display,
                        "risk": risk_display,
                    }
                )

    return soc_tree
