# SQL Generation Guide

## Goal

Generate SQL that is as semantically equivalent as possible to the SAS transformation.

## Input priority

Use inputs in this order of importance:

1. IR
2. AST
3. Original SAS

IR should be treated as the main semantic source.
AST should be used as structural support.
Original SAS should be used as source context and for clarification.

## SQL generation principles

- Prefer readable SQL.
- Preserve filtering semantics.
- Convert derived assignments into SQL expressions.
- Convert MERGE plus BY into SQL JOIN logic.
- Preserve target table intent when possible.
- Do not silently invent semantics.

## Handling uncertainty

If some SAS construct is unsupported or ambiguous:
- make the smallest reasonable assumption
- state the assumption clearly
- prefer explicit comments over hidden guesses

## Preferred output style

- readable formatting
- explicit JOIN conditions
- explicit derived columns
- minimal unnecessary nesting