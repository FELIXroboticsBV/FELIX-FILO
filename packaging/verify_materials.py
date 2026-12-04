# Copyright (c) 2026 FELIX Robotics
# Cura is released under the terms of the LGPLv3 or higher.

"""Check that a FELIX Filo distribution ships exactly the materials of the FELIX fdm_materials repository.

Fails (exit code 1) when the distribution contains materials that are not in the repository (e.g. UltiMaker's
materials were pulled in instead), misses materials, contains a different version of a material, or contains a
material that is not valid XML (which FELIX Filo reports as a corrupt configuration).
"""

import argparse
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def _read(path: Path) -> bytes:
    # Git checks files out with CRLF line endings on Windows runners; that difference does not matter.
    return path.read_bytes().replace(b"\r\n", b"\n")


def verify(expected_dir: Path, shipped_dir: Path) -> list[str]:
    expected = {path.name: path for path in expected_dir.glob("*.fdm_material")}
    shipped = {path.name: path for path in shipped_dir.glob("*.fdm_material")}

    errors = []
    if not expected:
        errors.append(f"No materials found in the FELIX repository checkout {expected_dir}.")
    if not shipped:
        errors.append(f"No materials found in the distribution at {shipped_dir}.")
    errors += [f"Shipped, but not in the FELIX repository: {name}" for name in sorted(shipped.keys() - expected.keys())]
    errors += [f"In the FELIX repository, but not shipped: {name}" for name in sorted(expected.keys() - shipped.keys())]
    errors += [f"Shipped version differs from the FELIX repository: {name}"
               for name in sorted(expected.keys() & shipped.keys()) if _read(expected[name]) != _read(shipped[name])]
    for name, path in sorted(shipped.items()):
        try:
            ET.parse(path)
        except ET.ParseError as e:
            errors.append(f"Not valid XML: {name}: {e}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description = __doc__)
    parser.add_argument("--expected", type = Path, required = True, help = "Checkout of FELIXroboticsBV/fdm_materials.")
    parser.add_argument("--shipped", type = Path, required = True, help = "The materials folder of the distribution, e.g. dist/FELIX-Filo/share/cura/resources/materials.")
    args = parser.parse_args()

    errors = verify(args.expected, args.shipped)
    shipped_count = len(list(args.shipped.glob("*.fdm_material")))
    if errors:
        print(f"Material check FAILED ({shipped_count} materials shipped):")
        for error in errors:
            print(f"  - {error}")
        return 1
    print(f"Material check passed: the distribution ships exactly the {shipped_count} materials of the FELIX repository.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
