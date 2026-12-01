#!/usr/bin/env python3
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def load_list(path: Path):
    return json.loads(path.read_text())


def write_json(path: Path, data) -> None:
    path.write_text(json.dumps(data, indent=2) + "\n")


def sanitize_backbone(path: Path) -> None:
    allowed = {"N", "CA", "C", "O"}
    lines = []
    for line in path.read_text().splitlines():
        if not line.startswith("ATOM"):
            continue
        atom_name = line[12:16].strip()
        if atom_name not in allowed:
            continue
        residue_name = "UNK"
        chain_id = line[21]
        residue_number = line[22:26]
        insertion_code = line[26]
        coordinates = line[30:54]
        occupancy = line[54:60]
        temp_factor = line[60:66]
        element = line[76:78].strip() or atom_name[0]
        serial = line[6:11]
        lines.append(
            f"ATOM  {serial:>5} {atom_name:^4} {residue_name:>3} {chain_id}{residue_number}{insertion_code}   "
            f"{coordinates}  {occupancy}{temp_factor}          {element:>2}"
        )
    if not lines:
        raise ValueError(f"No backbone atoms found in {path}")
    path.write_text("\n".join(lines) + "\n")


def main() -> None:
    inverse_path = ROOT / "datasets/manifests/inverse_folding.json"
    inverse = load_list(inverse_path)
    for case in inverse:
        sanitize_backbone(ROOT / case["backbone_path"])
        case["sanitization"] = "Residue names replaced with UNK; only N, CA, C and O ATOM records retained."
    write_json(inverse_path, {"cases": inverse})

    variant_path = ROOT / "datasets/manifests/variant_ranking.json"
    variant = load_list(variant_path)
    for item in variant:
        input_path = ROOT / item["input_path"]
        agent_input = load_list(input_path) if isinstance(load_list(input_path), list) else json.loads(input_path.read_text())
        if isinstance(agent_input, dict):
            agent_input.pop("source_set_id", None)
            agent_input.pop("source_identifiers", None)
            write_json(input_path, agent_input)
    write_json(variant_path, {"sets": variant})

    docking_path = ROOT / "datasets/manifests/docking.json"
    docking = load_list(docking_path)
    write_json(docking_path, {"cases": docking})

    print("Sanitized 10 inverse-folding backbones and normalized all manifests.")


if __name__ == "__main__":
    main()
