import re
import requests

from urllib.parse import quote
from collections import defaultdict


def resolve_metabolite(metabolite_name: str) -> dict | None:
    """Find KEGG compound IDs by exact metabolite name."""

    metabolite_name = metabolite_name.lower().strip()

    if not metabolite_name:
        raise ValueError("Metabolite name cannot be empty")

    encoded_name = quote(metabolite_name, safe="")

    url = f"https://rest.kegg.jp/find/compound/{encoded_name}"
    response = requests.get(url, timeout=30)
    response.raise_for_status()

    results = None

    for line in response.text.splitlines():
        if not line.strip() or "\t" not in line:
            continue

        compound_id, names = line.split("\t", 1)
        aliases = [name.strip() for name in names.split(";")]

        # Perform case-insensitive exact match
        if metabolite_name in [name.lower() for name in aliases]:
            results = {
                "kegg_cpd_id": compound_id,
                "name": aliases[0]
            }

    return results


def get_metabolite_kegg(metabolite_id: str) -> dict:
    """Retrieve and parse metabolite information from the KEGG REST API."""
     
    url = f"https://rest.kegg.jp/get/{metabolite_id}"
    response = requests.get(url, timeout=30)
    response.raise_for_status()

    # Parse KEGG response
    fields = defaultdict(list)
    current_field = None

    for line in response.text.splitlines():
        if line.startswith("///"):
            break

        field = line[:12].strip()
        value = line[12:].strip()

        if field:
            current_field = field

        if current_field and value:
            fields[current_field].append(value)

    # Extract single-value fields
    def get_value(key, dtype=str):
        values = fields[key]
        return dtype(values[0]) if values else None

    # Extract metabolite names
    names = [name.rstrip(";") for name in fields["NAME"]]

    # Extract KNApSAcK ID
    knapsack = re.search(
        r"KNApSAcK:\s*([A-Z0-9]+)",
        "\n".join(fields["DBLINKS"])
    )

    return {
        "kegg_cpd_id": get_value("ENTRY").split()[0],
        "name": names[0] if names else None,
        "alternative_names": names[1:],
        "formula": get_value("FORMULA"),
        "exact_mass": get_value("EXACT_MASS", float),
        "mol_weight": get_value("MOL_WEIGHT", float),
        "kegg_reaction_ids": " ".join(fields["REACTION"]).split(),
        "pathways": fields["PATHWAY"],
        "modules": fields["MODULE"],
        "kegg_ec_numbers": " ".join(fields["ENZYME"]).split(),
        "knapsack_id": knapsack.group(1) if knapsack else None,
        "kegg_url": url
    }


if __name__ == "__main__":
    from pprint import pprint
    
    metabolite_name = "Putrescine"
    match = resolve_metabolite(metabolite_name)
    if match is None:
        raise SystemExit(f"No exact KEGG match for {metabolite_name!r}")

    pprint(get_metabolite_kegg(match["kegg_cpd_id"]))
