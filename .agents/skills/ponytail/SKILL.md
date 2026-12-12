---
name: ponytail
description: Review a proposed implementation or diff for unnecessary complexity while preserving behavior and verification.
---

1. Trace the changed behavior through entry points, callers and relevant tests.
2. Prefer an existing project primitive, then a suitable platform feature or installed dependency. Add code only for the remaining behavior.
3. Remove speculative options and abstractions. Keep validation, error handling, accessibility, animation quality and requested behavior.
4. Verify the changed path and relevant edge cases. Keep reproduction inputs deterministic and report any material gap in coverage.

Adapted from [Ponytail](https://github.com/DietrichGebert/ponytail/tree/4b36f09c2754e7663f93afe1ee8b79b684e59356/skills/ponytail) under the included MIT license.
