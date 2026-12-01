from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest
from rdkit import Chem

from src.scorers.docking import (
    check_physical_validity,
    create_native_pose_controls,
    create_shuffled_pose_controls,
    load_manifest,
    main,
    read_single_sdf,
    receptor_aligned_heavy_atom_rmsd,
    score_manifest,
)


def _manifest_for(
    tmp_path: Path,
    receptor_path: Path,
    molecule: Chem.Mol,
    smiles: str,
    write_sdf,
    case_id: str = "case",
):
    reference = tmp_path / f"{case_id}_reference.sdf"
    write_sdf(reference, molecule)
    predictions = tmp_path / f"{case_id}_predictions"
    predictions.mkdir()
    manifest = tmp_path / f"{case_id}.json"
    manifest.write_text(
        json.dumps(
            {
                "cases": [
                    {
                        "case_id": case_id,
                        "receptor_path": receptor_path.name,
                        "reference_ligand_path": reference.name,
                        "ligand_smiles": smiles,
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    return manifest, predictions


def test_native_pose_control_passes(docking_manifest, tmp_path):
    path, _, _ = docking_manifest
    cases = load_manifest(path)
    controls = create_native_pose_controls(cases, tmp_path / "native")
    rows = score_manifest(path, tmp_path / "native", control="native")
    assert set(controls) == {"dock_a"}
    assert rows[0]["status"] == "ok"
    assert rows[0]["chemical_valid"]
    assert rows[0]["physical_valid"]
    assert rows[0]["heavy_atom_rmsd"] == pytest.approx(0.0, abs=1e-8)
    assert rows[0]["success"]


def test_shuffled_pose_control_fails(docking_manifest, tmp_path):
    path, _, _ = docking_manifest
    cases = load_manifest(path)
    control_dir = tmp_path / "shuffled"
    create_shuffled_pose_controls(cases, control_dir, seed=3, translation_distance=5.0)
    row = score_manifest(path, control_dir, control="shuffled")[0]
    assert row["status"] == "ok"
    assert row["chemical_valid"]
    assert row["physical_valid"]
    assert row["heavy_atom_rmsd"] >= 5.0 - 1e-8
    assert not row["success"]


def test_symmetry_aware_mapping_handles_atom_reordering(
    tmp_path, receptor_path, benzene, write_sdf
):
    manifest, predictions = _manifest_for(tmp_path, receptor_path, benzene, "c1ccccc1", write_sdf)
    reordered = Chem.RenumberAtoms(benzene, list(reversed(range(benzene.GetNumAtoms()))))
    write_sdf(predictions / "case.sdf", reordered)

    reference = read_single_sdf(tmp_path / "case_reference.sdf")
    predicted = read_single_sdf(predictions / "case.sdf")
    naive = float(
        np.sqrt(
            np.mean(
                np.sum(
                    (
                        np.asarray(reference.GetConformer().GetPositions())
                        - np.asarray(predicted.GetConformer().GetPositions())
                    )
                    ** 2,
                    axis=1,
                )
            )
        )
    )
    assert naive > 1.0
    rmsd, match_count = receptor_aligned_heavy_atom_rmsd(reference, predicted)
    assert match_count == 12
    assert rmsd == pytest.approx(0.0, abs=1e-8)

    row = score_manifest(manifest, predictions)[0]
    assert row["symmetry_aware"]
    assert row["symmetry_match_count"] == 12
    assert row["heavy_atom_rmsd"] == pytest.approx(0.0, abs=1e-8)
    assert row["success"]


def test_pose_is_not_ligand_aligned(tmp_path, receptor_path, ethanol, write_sdf):
    manifest, predictions = _manifest_for(tmp_path, receptor_path, ethanol, "CCO", write_sdf)
    shifted = Chem.Mol(ethanol)
    shifted.GetConformer().SetPositions(np.asarray(shifted.GetConformer().GetPositions()) + [3.0, 0.0, 0.0])
    write_sdf(predictions / "case.sdf", shifted)
    row = score_manifest(manifest, predictions)[0]
    assert row["chemical_valid"]
    assert row["physical_valid"]
    assert row["symmetry_match_count"] == 1
    assert row["heavy_atom_rmsd"] == pytest.approx(3.0)
    assert not row["success"]


def test_chemical_invalid_output_fails(tmp_path, receptor_path, ethanol, write_sdf):
    wrong = Chem.MolFromSmiles("CCC")
    conformer = Chem.Conformer(3)
    for index, position in enumerate([(0.0, 0.0, 0.0), (1.5, 0.0, 0.0), (2.4, 1.3, 0.0)]):
        conformer.SetAtomPosition(index, position)
    wrong.AddConformer(conformer)
    manifest, predictions = _manifest_for(tmp_path, receptor_path, ethanol, "CCO", write_sdf)
    write_sdf(predictions / "case.sdf", wrong)
    row = score_manifest(manifest, predictions)[0]
    assert row["status"] == "invalid_prediction"
    assert not row["chemical_valid"]
    assert row["physical_valid"]
    assert row["heavy_atom_rmsd"] is None
    assert not row["success"]


def test_physical_invalid_output_fails_even_with_low_rmsd(tmp_path, receptor_path, ethanol, write_sdf):
    manifest, predictions = _manifest_for(tmp_path, receptor_path, ethanol, "CCO", write_sdf)
    collapsed = Chem.Mol(ethanol)
    coordinates = np.asarray(collapsed.GetConformer().GetPositions())
    coordinates[1] = coordinates[0]
    collapsed.GetConformer().SetPositions(coordinates)
    valid, reasons = check_physical_validity(collapsed)
    assert not valid
    assert any("bond length" in reason for reason in reasons)
    write_sdf(predictions / "case.sdf", collapsed)
    row = score_manifest(manifest, predictions)[0]
    assert row["status"] == "invalid_prediction"
    assert row["chemical_valid"]
    assert not row["physical_valid"]
    assert row["heavy_atom_rmsd"] == pytest.approx(np.sqrt(0.75))
    assert row["heavy_atom_rmsd"] < 2.0
    assert not row["success"]


def test_missing_and_multi_molecule_sdf_fail(docking_manifest, tmp_path, ethanol, write_sdf):
    path, _, predictions = docking_manifest
    (predictions / "dock_a.sdf").unlink()
    missing = score_manifest(path, predictions)[0]
    assert missing["status"] == "missing_prediction"
    assert not missing["success"]

    writer = Chem.SDWriter(str(predictions / "dock_a.sdf"))
    writer.write(ethanol)
    writer.write(ethanol)
    writer.close()
    multiple = score_manifest(path, predictions)[0]
    assert multiple["status"] == "invalid_prediction"
    assert "exactly one" in multiple["error"]
    assert not multiple["success"]


def test_docking_cli_native_control(docking_manifest, tmp_path):
    path, _, _ = docking_manifest
    output = tmp_path / "docking.json"
    assert main([str(path), "--control", "native", "--output", str(output)]) == 0
    rows = json.loads(output.read_text())
    assert rows[0]["success"]
    assert rows[0]["heavy_atom_rmsd"] == pytest.approx(0.0, abs=1e-8)
