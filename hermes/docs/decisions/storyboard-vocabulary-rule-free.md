# The motion vocabulary stays rule-free

Status: in force
Owner doc: [agents/README.md](../../../agents/README.md) "Motion vocabulary"
(the shared skills)

## Decision

The shared `motion-vocabulary` skill (`agents/skills/`) lists names, looks
and the detail that tells an entry apart (`references/*.md`), and the usual
build of each in a rendered video (`references/video/*.md`), all
descriptive. Whoever plans a film or a page's motion may
name its entries; it adds no plan field, schema or rule. The web builds
(`references/web/`) are outside this decision: a shipped page needs typical
values and reduced-motion forms.

## Why

In a blind swap the same storyboard scored the same whether Hermes or OpenCode
built it, so taste is decided in the storyboard, and naming concrete entries
instead of generic "fade" or "card" raised the films' ranking. A rules layer
(numeric defaults, avoid-lists, self-scoring), a static-frame metrics gate and
a cross-family critic were tried in the same study and lowered or did not move
the ratings.

## Do not

- Add numeric defaults, avoid-lists or self-scoring to the vocabulary.
- Add a static-frame metrics gate or a cross-family critic to the authoring
  loop.
