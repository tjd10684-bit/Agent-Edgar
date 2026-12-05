# Edgar development

Before building an Edgar capability, inspect Open ERP's existing workflows and
implementation for a suitable function or service. Prefer a small integration
that reuses the existing behavior over duplicating its business logic.

Before reusing it, verify its database and file access, side effects, error
handling, dependencies, and suitability for Edgar's permissions and snapshot.
Preserve required user confirmations. If it is not safe or suitable to reuse,
explain why and use an appropriate alternative. Reading Open ERP's source during
development does not give Edgar runtime access to source code.
