import re
import requests

from collections import defaultdict


def get_reaction_kegg(reaction_id: str) -> dict:
    """
        Retrieve and parse reaction information from the KEGG REST API.
    """
    url = f"https://rest.kegg.jp/get/{reaction_id}"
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
    def get_value(key):
        return " ".join(fields[key]) or None

    # Extract reaction equation
    equation = get_value("EQUATION")

    if not equation or "<=>" not in equation:
        raise ValueError(f"Invalid equation for {reaction_id}")

    left_side, right_side = equation.split("<=>", 1)

    # Extract compound identifiers
    substrates = re.findall(r"\bC\d{5}\b", left_side)
    products = re.findall(r"\bC\d{5}\b", right_side)

    return {
        "kegg_reaction_id": reaction_id,
        "name": get_value("NAME"),
        "definition": get_value("DEFINITION"),
        "equation": equation,
        "kegg_substrate_ids": substrates,
        "kegg_product_ids": products,
        "kegg_ec_numbers": " ".join(fields["ENZYME"]).split(),
        "pathways": fields["PATHWAY"],
        "modules": fields["MODULE"],
        "orthologies": fields["ORTHOLOGY"],
        "kegg_url": url
    }

def classify_reaction(reaction: dict, metabolite_id: str) -> str:
    """
        Classify a reaction relative to a target metabolite.
    """
    in_substrates = metabolite_id in reaction["kegg_substrate_ids"]
    in_products = metabolite_id in reaction["kegg_product_ids"]

    if in_substrates and in_products:
        return "Both"

    if in_products:
        return "Biosynthesis"

    if in_substrates:
        return "Consumption"

    return "Not Involved"

if __name__ == "__main__":
    import pandas as pd

    from tqdm import tqdm
    from kegg_retrieval.get_metabolite_kegg import get_metabolite_kegg
    
    metabolite_id = "C00179"

    metabolite = get_metabolite_kegg(metabolite_id)

    reactions = []

    for reaction_id in tqdm(metabolite["kegg_reaction_ids"]):
        reaction = get_reaction_kegg(reaction_id)

        reaction["classification"] = classify_reaction(
            reaction, metabolite_id
        )

        reactions.append(reaction)

    reactions_df = pd.DataFrame(reactions)

    print(reactions_df[
        ["kegg_reaction_id", "name", "classification", "kegg_ec_numbers"]
    ])
