import re
import requests

from collections import defaultdict


def get_orthology_kegg(ko_id: str) -> dict:
    """
    Retrieve and parse orthology information from the KEGG REST API.
    """
    ko_id = ko_id.removeprefix("ko:")

    url = f"https://rest.kegg.jp/get/{ko_id}"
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

    # Extract orthology information
    name = " ".join(fields["NAME"])

    ec_numbers = re.findall(
        r"\[EC:(.*?)\]",
        name
    )

    ec_numbers = " ".join(ec_numbers).split()

    enzyme_name = re.sub(
        r"\s*\[EC:.*?\]", "", name
    ).strip()

    # Extract related identifiers
    reaction_ids = re.findall(
        r"\bR\d{5}\b",
        " ".join(fields["REACTION"] + fields["DBLINKS"])
    )

    pathway_ids = re.findall(
        r"\b(?:map|ko)\d{5}\b",
        " ".join(fields["PATHWAY"])
    )

    module_ids = re.findall(
        r"\bM\d{5}\b",
        " ".join(fields["MODULE"])
    )

    # Extract genes grouped by organism code
    genes = defaultdict(list)
    organism_code = None

    for line in fields["GENES"]:
        match = re.match(r"^([A-Za-z0-9]+):\s*(.*)$", line)

        if match:
            organism_code = match.group(1).lower()
            gene_entries = match.group(2)
        else:
            gene_entries = line

        if organism_code:
            genes[organism_code].extend(gene_entries.split())

    return {
        "kegg_ko_id": ko_id,
        "symbol": " ".join(fields["SYMBOL"]),
        "name": enzyme_name,
        "kegg_ec_numbers": ec_numbers,
        "kegg_reaction_ids": sorted(set(reaction_ids)),
        "kegg_pathway_ids": sorted(set(pathway_ids)),
        "pathways": fields["PATHWAY"],
        "kegg_module_ids": sorted(set(module_ids)),
        "modules": fields["MODULE"],
        "kegg_organism_codes": sorted(genes.keys()),
        "organism_count": len(genes),
        "kegg_genes_by_organism": dict(genes),
        "brite": fields["BRITE"],
        "dblinks": fields["DBLINKS"],
        "kegg_url": f"https://www.kegg.jp/entry/{ko_id}"
    }
    

if __name__ == "__main__":
    from pprint import pprint
    
    orthology = get_orthology_kegg("K01583")
    pprint(orthology, sort_dicts=False)
