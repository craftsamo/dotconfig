# Instagram Captions

Documentary check: 2026-09-08. No logged-in composer test was performed.

| Expression | Draft representation |
| --- | --- |
| Caption | Plain text accompanying supplied feed/reel media |
| Line breaks, mentions, hashtags | Text, with actual handles and deliberate breaks |
| Markdown emphasis, tables, anchored links | No native Markdown contract; do not rely on rendering |
| Caption URLs | Universal clickability is unverified; do not promise it |
| Image alternative text | Separate from the post caption, based on known media content |
| In-image lettering | A separate production input, not the caption |

Connect the caption to supplied media without repeating everything already
visible or inventing what an unavailable image shows. Describe the source
of visual information honestly: inspected file or caller description.
An optional call to action must name an action the audience can actually
take; an unknown link surface is not a verified conversion path.

Do not fill a hashtag quota or add emoji because the platform is Instagram.
Check the current destination/account limits before publishing. Writer
creates text, not media, and this reference does not establish that the
requester has an Instagram publishing integration. Without one, draft-only.

Source:
- https://www.facebook.com/help/instagram/442418472487929

## Craft Decisions

Connect the caption to the supplied image/carousel's point without reciting
every visual detail. If a claim needs a key caveat, state it in caption text,
not exclusively in image lettering, color or emoji that a reader may miss.
For requested alt text, describe meaningful inspected content, not unseen
details or inferred emotions; attribute a supplied description as such.
An action must name its real destination if requested. No hashtag quota,
algorithm/growth promise or personal experience is required for a useful caption.

## Worked Example (Fictional, MATERIAL-COMPLETE)

Supplied material: caption C10 and alt text for fictional image I10. A fictional
inspection record describes a ramp leading to an entrance beside a sign reading
"Ground floor only". Approved brief: the ramp serves only the ground floor;
upper floors require stairs. Voice is welcoming but factual; no action requested.
Creative-fiction allowance: this scenario's wording, not more access facilities.
Draft, with caption and separate alt field:
```text
C10 caption: The entrance ramp provides access to the ground floor only.
Upper floors still require stairs.
I10 alt: Ramp leading to the entrance beside a sign reading "Ground floor only".
```
Rationale: the caption explains the ramp's practical scope; alt conveys the
supplied visible content. Neither leaves the access restriction only in the image.
Retain: "only" and the stairs sentence are essential qualifications, not a
negative tone to soften away. Not every caption needs a hook or next step.
Counterexample: "Everyone can explore every floor" contradicts the material;
adding trees, smiles or a lift to alt text invents unseen details.
QA: map C10 to I10; compare caveat to brief and alt to the fictional inspection record.
This text is not an actual image inspection; unseen media limits alt verification.
Platform acceptance and audience response remain unverified, never growth promises.

LOCAL adaptation; upstream has no specialized Instagram guide. Selectively use
[writing-constitution.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/writing-constitution.md) for evidential scope,
[genre-notes.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/genre-notes.md) for conditional pacing, and
[revision-guide.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/revision-guide.md) for supplied voice and selective changes.
[ONS social media](https://service-manual.ons.gov.uk/content/content-types/social-media#alt-text-and-accessibility) supports informative alt text and independently understandable posts.
[W3C informative images](https://www.w3.org/WAI/tutorials/images/informative/) grounds alternatives in the image's purpose, context and content; the no-invented-details boundary is local.
No conclusion-first template or personal anecdote is imported.
Japanese review follows the `writing-tools:japanese-writing` workflow.
