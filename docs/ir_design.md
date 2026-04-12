# IR Design

## Purpose

The IR (Intermediate Representation) is the semantic bridge between parsed SAS AST and SQL generation.

The parser is responsible for understanding SAS syntax.
The IR is responsible for representing the transformation meaning in a SQL-oriented form.
SQL generation should use IR as its main semantic input.

## Current pipeline

SAS
-> splitter
-> AST
-> AST to IR
-> prompt building
-> LLM SQL generation

## Why IR exists

AST is close to SAS syntax.
IR is closer to SQL transformation semantics.

This makes IR a better input than raw AST for:
- SQL generation
- validation
- debugging
- prompt building for an LLM

## Current supported concepts

The current IR is intended to support:
- target table
- source table
- assignments
- filters
- joins
- dropped columns

## Current supported SAS patterns

Current focus:
- DATA step with SET
- assignments
- subsetting IF
- MERGE with inferred join type
- DROP metadata

## Not yet supported

Not yet fully supported:
- full PROC translation
- complete KEEP/DROP pushdown
- advanced SAS function mapping
- complex procedural control flow
- full fidelity execution semantics

## Design principle

AST captures syntax.
IR captures meaning.
LLM or SQL generation consumes IR.