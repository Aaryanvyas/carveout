"""Lean 4 exporter for carveout packs (SPEC.md § "Semantics", re-checked independently).

From the main CLI: ``carveout export-lean <pack> <out> [--build]`` and
``carveout certify <pack> --facts f.yaml [--expect JSON]`` (expected decision defaults to the
engine's; rule statuses are the engine's effective statuses). Module entry points:

* ``python -m carveout.lean.export <pack-dir> <out-dir> [--corpus DIR] [--build]`` — a Lake
  project with the static ``Lexcore`` library (lexcore's semantics and generic theorems, from
  ``vendor/lexcore``) and the generated ``CarveoutPack`` library.
* ``python -m carveout.lean.certify <pack-dir> <facts.yaml> <expected-verdict-json>`` —
  per-decision certificate, checked by the Lean kernel.
* ``python -m carveout.lean.difftest <pack-dir> [--engine]`` — Lean model vs
  ``carveout.lean.reference`` (and ``carveout.engine``) on random inputs.

Reads pack YAML directly (``packio``); it does not depend on ``carveout.model``. The vendored
Lean core ships in the wheel under ``carveout/_bundled/vendor/lexcore``.

Delegation (``{pack: [P, v]}``): the sub-verdict is an input of the Lean model (``Env.pack``);
a parent certificate is conditional on the sub-certificate it names (SPEC.md "Delegation").
"""

from .packio import PackError, load_pack

__all__ = ["PackError", "load_pack"]
