# IR design for SAS → SQL projekt

## Formål

Dette dokument beskriver formålet med projektets første IR-lag (Intermediate Representation).

IR-laget skal fungere som et bevidst mellemtrin mellem:

- parserens AST, som ligger tæt på SAS-koden
- SQL-generatoren, som skal producere gyldig og læsbar SQL

Målet er at undgå, at SQL-generatoren også skal være ansvarlig for semantisk fortolkning af SAS.

---

## Overordnet pipeline

Projektets nuværende pipeline er:

SAS kode  
→ `sas_splitter`  
→ `step_parser`  
→ `statement_parser`  
→ `expression_parser`  
→ AST (`src/ast/nodes.py`)  
→ enrichment (`merge_transformer`)  

Den ønskede pipeline bliver:

SAS kode  
→ `sas_splitter`  
→ `step_parser`  
→ `statement_parser`  
→ `expression_parser`  
→ AST  
→ enrichment  
→ IR  
→ SQL generator

---

## Ansvarsfordeling

### AST
AST beskriver, hvad der stod i SAS-koden.

Eksempler:
- `AssignmentNode`
- `SubsettingIfNode`
- `DropNode`
- `MergeNode`
- `ByNode`

AST må gerne være SAS-nær.

### Enrichment
Enrichment-laget beriger AST med semantik, som ikke er direkte eksplicit i en enkelt node.

Eksempel:
- udlede `join_type` fra `MERGE`, `IN=` og `if a and b`

### IR
IR beskriver datatransformationen operationelt og mere SQL-orienteret.

IR skal gøre det muligt at svare på:
- hvad er input-tabellen?
- hvad er output-tabellen?
- hvilke joins findes der?
- hvilke filtre gælder?
- hvilke kolonner beregnes?
- hvilke kolonner fjernes?

### SQL generator
SQL-generatoren skal kun fokusere på at omsætte IR til SQL.

SQL-generatoren skal helst ikke:
- fortolke SAS-semantik
- analysere `if a and b`
- udlede join-typer
- forstå parserens stack/nesting-logik

---

## Scope for IR version 1

Første version af IR skal kun understøtte simple og lineære `DATA step`-transformationer.

### I scope
- `data out; set in;`
- assignments
- subsetting `if`
- `drop`
- `merge`
- `by`
- enrich'et `join_type`

### Ikke i scope endnu
- `retain`
- `do` loops
- flere `output`-grene
- stateful række-for-række logik
- `proc`-oversættelse
- avancerede SAS-funktioner
- komplet expression-normalisering

---

## Første IR-model

Første version af IR skal være simpel.

Eksempel på centrale begreber:

- `target_table`
- `source_table`
- `joins`
- `assignments`
- `filters`
- `drop_columns`

Eksempel på Python-struktur:

```python
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class IRExpression:
    sql: str


@dataclass
class IRAssignment:
    target: str
    expression: IRExpression


@dataclass
class IRJoin:
    right_table: str
    join_type: str
    on: List[str] = field(default_factory=list)


@dataclass
class IRQuery:
    target_table: str
    source_table: Optional[str] = None
    joins: List[IRJoin] = field(default_factory=list)
    assignments: List[IRAssignment] = field(default_factory=list)
    filters: List[IRExpression] = field(default_factory=list)
    drop_columns: List[str] = field(default_factory=list)