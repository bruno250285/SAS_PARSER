CREATE TABLE out AS
SELECT
  *
FROM a
LEFT JOIN b
  ON a.key = b.key
WHERE a;

CREATE TABLE output.tabel AS
SELECT
  *
FROM out;

CREATE TABLE work.out AS
SELECT
  *
FROM work.out;

CREATE TABLE output.tabel1 AS
SELECT
  *,
  1 AS test
FROM work.out;

CREATE TABLE output.tabel2 AS
SELECT
  *
FROM output.tabel1;