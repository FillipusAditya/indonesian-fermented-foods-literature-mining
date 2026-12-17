import re
import requests

from collections import defaultdict


def get_enzymes_kegg(ec_number: str) -> dict:
    """
    Retrieve and parse enzyme information from the KEGG REST API.
    """
    ec_number = ec_number.removeprefix("ec:")

    url = f"https://rest.kegg.jp/get/ec:{ec_number}"
    response = requests.get(url, timeout=30)
    response.raise_for_status()

    # Parse KEGG response
    fields = defaultdict(list)
    current_field = None

    for line in response.text.splitlines():
        if line == "///":
            break

        field = line[:12].strip()
        value = line[12:].strip()

        if field:
            current_field = field

        if current_field and value:
            fields[current_field].append(value)

    # Extract enzyme information
    enzyme_names = " ".join(fields["NAME"]).split(";")
    enzyme_names = [
        name.strip() for name in enzyme_names if name.strip()
    ]

    # Extract related identifiers
    reaction_ids = re.findall(
        r"\bR\d{5}\b",
        " ".join(fields["ALL_REAC"] + fields["REACTION"])
    )

    substrate_ids = re.findall(
        r"\bC\d{5}\b",
        " ".join(fields["SUBSTRATE"])
    )

    product_ids = re.findall(
        r"\bC\d{5}\b",
        " ".join(fields["PRODUCT"])
    )

    ko_ids = re.findall(
        r"\bK\d{5}\b",
        " ".join(fields["ORTHOLOGY"])
    )

    pathway_ids = re.findall(
        r"\bec\d{5}\b",
        " ".join(fields["PATHWAY"])
    )

    return {
        "kegg_ec_number": ec_number,
        "name": enzyme_names[0] if enzyme_names else None,
        "alternative_names": enzyme_names[1:],
        "systematic_name": " ".join(fields["SYSNAME"]),
        "enzyme_class": fields["CLASS"],
        "equation": " ".join(fields["REACTION"]),
        "kegg_reaction_ids": sorted(set(reaction_ids)),
        "substrates": fields["SUBSTRATE"],
        "kegg_substrate_ids": sorted(set(substrate_ids)),
        "products": fields["PRODUCT"],
        "kegg_product_ids": sorted(set(product_ids)),
        "kegg_ko_ids": sorted(set(ko_ids)),
        "kegg_pathway_ids": sorted(set(pathway_ids)),
        "pathways": fields["PATHWAY"],
        "comment": " ".join(fields["COMMENT"]),
        "kegg_url": f"https://www.kegg.jp/entry/{ec_number}"
    }

if __name__ == "__main__":
    from pprint import pprint
    
    enzyme = get_enzymes_kegg("4.1.1.19")
    pprint(enzyme, sort_dicts=False)
