# Design Delivery Skill

Purpose: package approved design truth into complete, portable, owner-controlled deliverables.

## Inputs
Only G4-approved validation output plus the approved brand manifest and tokens.

## Package
- brand book: HTML + print-ready PDF when required
- logo/identity assets: SVG, PNG and required variants
- design tokens: color, type, spacing and motion
- living style guide
- social/template assets defined by scope
- launch pack (icons, social images, Meta and Google ad cards) built by `kits/launch-kit/`, whose checker also enforces the vector master logo
- developer handoff: implementation notes, CSS/JSON tokens, responsive rules
- provenance/rights receipt
- version and rollback/recovery notes

## Laws
- Do not change brand strategy while packaging.
- Do not hide missing assets with placeholders.
- Preserve portable owner-controlled copies; cloud mirrors are not the only copy.
- Final package approval remains human-gated where ICM G5 requires it.

## Output
Write only to `40_deliver/` and emit a handoff packet with package inventory, proof receipt, open risks, and publish readiness.
