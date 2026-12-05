"""Check the captured direct-surface candidate and its native render evidence."""
import argparse
import hashlib
import json
import math
from pathlib import Path


REQUIRED_RENDERS = {
    f"{kind}-{view}.png"
    for kind in ("frame", "candidate", "cage-landmarks")
    for view in ("front", "side", "rear", "threequarter")
}


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(), parse_constant=lambda value: (_ for _ in ()).throw(
        ValueError(f"non-finite JSON value {value}")))


def finite_mesh(mesh):
    vertices, faces = mesh.get("vertices", []), mesh.get("faces", [])
    valid_faces = bool(faces) and all(
        len(face) >= 3 and len(set(face)) == len(face)
        and all(isinstance(index, int) and 0 <= index < len(vertices) for index in face)
        for face in faces
    )
    finite = bool(vertices) and all(
        len(point) == 3 and all(math.isfinite(float(value)) for value in point)
        for point in vertices
    )
    return finite and valid_faces


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True,
                        help="candidate output directory containing blender-output")
    args = parser.parse_args()
    root = args.root.resolve()
    run = read_json(root / "run.json")
    output = Path(run["output"])
    result = read_json(output / "result.json")
    capture = read_json(output / "mesh-capture.json")
    authored = read_json(output / "authored-body.json")
    checks = []

    def record(name, passed, detail):
        checks.append({"name": name, "passed": bool(passed), "detail": detail})

    record("launcher_completed", run.get("status") == "completed" and run.get("exit_code") == 0,
           f"status={run.get('status')}, exit_code={run.get('exit_code')}")
    record("sources_unchanged", run.get("sources_unchanged") is True,
           "pre-run and post-run input hashes match")
    record("result_provenance", result.get("sources", {}).get("author_body.py", {}).get("sha256")
           == run.get("sources_sha256_before", {}).get("author_body.py")
           and result.get("sources", {}).get("integrate_body.py", {}).get("sha256")
           == run.get("sources_sha256_before", {}).get("integrate_body.py")
           and result.get("sources", {}).get("render_scene.py", {}).get("sha256")
           == run.get("sources_sha256_before", {}).get("render_scene.py"),
           "result identifies the frozen author, frame and renderer sources")
    record("candidate_source_mesh_valid", finite_mesh(capture.get("candidate_control_cage", {})),
           "authored cage coordinates and polygon indices are finite and valid")
    for name in ("candidate_control_cage", "candidate_evaluated",
                 "frame_control_cage", "frame_evaluated"):
        metrics = result.get("mesh_checks", {}).get(name, {})
        record(f"{name}_closed_connected", metrics.get("connected_closed_valid") is True,
               f"components={metrics.get('connected_components')}, boundary={metrics.get('boundary_edge_count')}, nonmanifold={metrics.get('nonmanifold_edge_count')}, degenerate={metrics.get('degenerate_face_indices')}")
    expected = {f"renders/{name}" for name in REQUIRED_RENDERS}
    recorded = set(result.get("artifacts", {}))
    record("required_native_views", expected <= recorded and all((output / path).is_file() for path in expected),
           f"expected {len(expected)} matched frame/candidate/cage-landmark images")
    artifact_hashes_valid = True
    for relative, digest in result.get("artifacts", {}).items():
        path = output / relative
        if not path.is_file() or sha256(path) != digest:
            artifact_hashes_valid = False
            break
    record("recorded_artifact_hashes", bool(recorded) and artifact_hashes_valid,
           f"verified {len(recorded)} recorded render and project artifacts")
    record("author_output_identity", result.get("author_version") == authored.get("version")
           and result.get("definition_sha256") is not None
           and len(authored.get("vertices", [])) == len(authored.get("vertex_ids", []))
           and len(authored.get("faces", [])) == len(authored.get("face_ids", []))
           and len(authored.get("faces", [])) == len(authored.get("face_regions", [])),
           "version, definition hash, and stable ID/region array lengths agree")
    outcome = "pass" if all(item["passed"] for item in checks) else "fail"
    report = {"study": "static direct-surface human reference comparison",
              "candidate": str(root), "status": outcome, "checks": checks,
              "quality_judgment": "not assessed by mechanical checker"}
    (root / "check.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"status": outcome, "passed": sum(x["passed"] for x in checks),
                      "failed": sum(not x["passed"] for x in checks),
                      "report": str(root / "check.json")}))
    if outcome != "pass":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
