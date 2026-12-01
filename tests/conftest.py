from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Callable

import pytest
from rdkit import Chem


def _mol_with_coordinates(smiles: str, coordinates: list[tuple[float, float, float]]) -> Chem.Mol:
    molecule = Chem.MolFromSmiles(smiles)
    assert molecule is not None
    conformer = Chem.Conformer(molecule.GetNumAtoms())
    for index, position in enumerate(coordinates):
        conformer.SetAtomPosition(index, position)
    molecule.AddConformer(conformer)
    return molecule


@pytest.fixture
def write_sdf() -> Callable[[Path, Chem.Mol], None]:
    def write(path: Path, molecule: Chem.Mol) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        writer = Chem.SDWriter(str(path))
        try:
            writer.write(molecule)
        finally:
            writer.close()

    return write


@pytest.fixture
def ethanol() -> Chem.Mol:
    return _mol_with_coordinates(
        "CCO",
        [(0.0, 0.0, 0.0), (1.5, 0.0, 0.0), (2.4, 1.3, 0.0)],
    )


@pytest.fixture
def benzene() -> Chem.Mol:
    coordinates = [
        (1.4 * math.cos(index * math.pi / 3),
         1.4 * math.sin(index * math.pi / 3), 0.0)
        for index in range(6)
    ]
    return _mol_with_coordinates("c1ccccc1", coordinates)


@pytest.fixture
def receptor_path(tmp_path: Path) -> Path:
    path = tmp_path / "receptor.pdb"
    lines = []
    for index, x in enumerate((50.0, 53.0, 56.0), start=1):
        lines.append(
            f"ATOM  {index:5d}  CA  ALA A{index:4d}    {x:8.3f}{0.0:8.3f}{0.0:8.3f}"
            f"{1.0:6.2f}{0.0:6.2f}           C  \n"
        )
    lines.append("END\n")
    path.write_text("".join(lines), encoding="utf-8")
    return path


@pytest.fixture
def inverse_manifest(tmp_path: Path) -> tuple[Path, list[dict[str, Any]]]:
    sequences = {
        "case_a": "ACDEFGHIKLMNPQRSTVWY",
        "case_b": "MKTWLLLFAVYTAGLGH",
    }
    cases = []
    for case_id, sequence in sequences.items():
        backbone = tmp_path / f"{case_id}.pdb"
        backbone.write_text("END\n", encoding="utf-8")
        cases.append(
            {
                "case_id": case_id,
                "backbone_path": backbone.name,
                "reference_sequence": sequence,
            }
        )
    path = tmp_path / "inverse.json"
    path.write_text(json.dumps({"cases": cases}), encoding="utf-8")
    return path, cases


@pytest.fixture
def variant_manifest(tmp_path: Path) -> tuple[Path, list[dict[str, Any]]]:
    sets = []
    for set_index in range(2):
        variants = [
            {
                "variant_id": f"s{set_index}_v{index:02d}",
                "sequence": "A" * 10,
                "experimental_score": float(set_index * 100 + index),
            }
            for index in range(20)
        ]
        sets.append(
            {
                "set_id": f"set_{set_index}",
                "wild_type_sequence": "A" * 10,
                "variants": variants,
            }
        )
    path = tmp_path / "variants.json"
    path.write_text(json.dumps({"sets": sets}), encoding="utf-8")
    return path, sets


@pytest.fixture
def docking_manifest(
    tmp_path: Path, receptor_path: Path, ethanol: Chem.Mol, write_sdf: Callable[[Path, Chem.Mol], None]
) -> tuple[Path, list[dict[str, Any]], Path]:
    reference = tmp_path / "reference.sdf"
    write_sdf(reference, ethanol)
    predictions = tmp_path / "predictions"
    predictions.mkdir()
    write_sdf(predictions / "dock_a.sdf", ethanol)
    cases = [
        {
            "case_id": "dock_a",
            "receptor_path": receptor_path.name,
            "reference_ligand_path": reference.name,
            "ligand_smiles": "CCO",
        }
    ]
    path = tmp_path / "docking.json"
    path.write_text(json.dumps({"cases": cases}), encoding="utf-8")
    return path, cases, predictions
