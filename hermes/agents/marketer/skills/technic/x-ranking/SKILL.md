---
name: x-ranking
description: >-
  Knowledge for X content review, result analysis and conversation discovery:
  how For You selects a post, the published weights and how to read them,
  claims not to encode, review lenses for an X draft, measuring from public
  counts and discovering conversations. A Marketer workflow loads it when an X
  question concerns content, results or conversations; never selected alone.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: technic
    tags: [marketing, platform, x, ranking]
---

# X: For You ranking, review lenses and discovery

Knowledge for X content review, result analysis and conversation discovery.
It informs advice; it is not a posting formula, a score to optimize or a new
prohibition list, and it never authorizes an action on X. Marketer has no write
tool for X: the person engages there, and Writer drafts the words.

## Source and expiry

Source: [xai-org/x-algorithm](https://github.com/xai-org/x-algorithm), commit
`9106e9f` (2026-10-31); X syncs production defaults into
`home-mixer/params/param.rs` by cron. Reviewed 2026-11-01. Production runs
experiments on parts of the traffic, so a default is not every viewer's value.
Grox prompts and some anti-abuse rules are unpublished. Recheck the README
"Notable Updates", `docs/` and `param.rs` when this note is older than three
months or a claim decides a recommendation; record the commit you read.

The 2023 `twitter/the-algorithm` weights (reply 13.5, reply engaged by author
75 and so on) describe a retired ranker. Never cite them as current.

## How For You selects a post

1. Candidates: recent posts of followed accounts (Thunder), out-of-network
   posts found by embedding similarity to the viewer's history (Phoenix
   retrieval, multimodal, also trained to surface posts people read all the
   way through), SimClusters, and a shared list of popular recent posts
   (initially from the most-followed active accounts).
2. Filters before scoring include: posts older than 48 hours; reposts and
   replies from accounts the viewer does not follow; already seen posts;
   muted keywords; blocked or muted authors; for new accounts, out-of-network
   posts below an engagement threshold. When more candidates arrive than the
   ranker scores (2,800), each source is cut by the same share, so no one
   source crowds out the others.
3. Phoenix predicts, per viewer, the probability of each action and, for
   time spent, a predicted duration (better estimated since October 2026).
   Final score = Σ weight × prediction.
4. Adjustments: author diversity (each further post of one author in the same
   feed request is multiplied by a decaying factor down to a floor); an
   out-of-network discount below 1, also applied to replies and reposts from
   followed accounts; a cold-start boost lifting a post toward roughly
   position 15 when its author has at most 50,000 followers, the post is at
   most 2 hours old and has fewer than 200 impressions.
5. Visibility filtering decides separately whether a post may be shown at all,
   or shown with a notice attached, from viewer actions and labels. The
   account owner can inspect labels on
   [Under the Hood](https://x.com/i/jf/under_the_hood).

## Published weights

Defaults in `param.rs` at the commit above:

| Positive | Weight | Negative | Weight |
| --- | ---: | --- | ---: |
| share via copy link | 20 | report | −234 |
| reply | 5 | mute author | −58.8 |
| quote | 5 | not interested | −52.272 |
| share via DM | 5 | block author | −31.2 |
| follow author | 4 | not dwelled | −0.02 |
| share | 2 | | |
| repost | 1 | | |
| like | 0.66 | | |
| continuous click dwell time | 0.4 | | |
| post click | 0.3 | | |
| open link | 0.2 | | |
| photo expand / dwell / video open | 0.05 / 0.05 / 0.02 | | |
| continuous dwell time | 0.006 | | |

Profile click and video quality view are 0. Video continuation seconds and
profile visit seconds are predicted but carry no weight in the default yet.
An original post from an account the viewer mutually follows gets +15 on the
reply weight (5 → 20). The continuous rows multiply a predicted duration, not
a probability, so their size is not comparable with the others.

Read them correctly:

- A weight multiplies one viewer's predicted probability, not a count. "One
  report cancels 468 likes" is explicitly wrong in the source; rare actions
  carry large weights so their prediction can matter at all.
- Negative weights are viewer actions (mute, not interested), not the
  sentiment of the text. There is no published positivity coefficient.
- The score cannot be reconstructed from visible counts; nothing measurable
  here is the ranking score.

## Claims not to encode

Treat these as unsupported unless new evidence appears: a fixed link penalty
(the code scores opening a link positively; X staff denied a link penalty in
July 2026, as reported); "links in replies bypass the algorithm"; a universal
best posting time, length or video duration; a hard early-engagement gate;
a Premium reach multiplier (X advertises reply prioritization, not a feed
multiplier); every reach drop being a shadowban; engagement pods or reply
counts as a lever. Experiments on the person's own account decide these.

## Review lenses for an X draft

Use in the `review-content` workflow when the
destination is X. Report each lens as observed / risk / direction for Writer,
which you send to Writer directly with `message_agent` when the person wants the
fix; label judgments as hypotheses and never rewrite the text yourself. A lens
that does not fit the message's purpose is skipped, not forced.

- Worth sharing: would the target reader send it to a specific person or keep
  its link (a reference, a tool, a sourced number, a clear explanation)?
- Room to respond: is there an honest opening to reply or quote (a stance to
  add to, a real question), without engagement bait?
- Attention: does the first line earn the stop, and does the rest reward the
  reading time, all the way to the end? Ranking and retrieval both lean on
  time spent and read-through. Length is fine when it holds attention;
  padding is not. For video, holding the viewer is the question, not getting
  the tap (a hypothesis: the open weight fell while time spent rose).
- Reason to follow: does it show what this account is reliably for?
- Negative feedback risk: what would make the intended reader choose "not
  interested" or mute: off-topic for this audience, bait, a misleading hook,
  repetitive promotion, provocation for its own sake?
- Standalone value: a post with a link must say enough to be worth reading
  without the click.
- Cadence: several posts in a short window compete with each other in one
  viewer's feed (author diversity). Spacing is a hypothesis to test.

## Measuring

There is no stored history of past counts: read the person's own posts' public
counts at the read time (`x_post_read` `timeline` of the account the request
names, or `view` for specific posts), which returns views, likes, replies, reposts, quotes and
bookmarks together with `read_at`. Record `read_at` and compare posts read at
a similar age; For You stops ranking a post after 48 hours, so most change
happens before then. Shares, dwell, profile and link clicks, follows and
negative feedback are not visible in public counts (those stay in X's own
analytics, which come from the person as `x-channel` says); views are
not unique readers, and missing is not zero. Interpret through
`analyze-outcomes`; small samples stay inconclusive.

## Discovering conversations

Goal: places where the person can add something genuine, returned as
candidates (link, why it fits, suggested angle for Writer). The person replies.

- Topic sweeps and trends: `x_search` (xAI's semantic search over X).
- Exact queries and context: `x_post_read` `search` (`latest` or `top`),
  `conversation` (ancestors + direct replies) and `thread` (author's self-reply
  chain). Reading-account reads are paced and capped (the budget shared with the
  other agents that read through x-tools): ask for what the question needs and
  never loop or poll.
- Numbers and checks for posts found elsewhere (an `x_search` citation, a
  competitor's launch): `x_post_read` `view` with up to 50 post URLs or ids at
  once. It tries FxTwitter's public API first so it stays mostly outside the
  reading account's caps, and returns the real author, `handle_mismatch`, text
  and public counts with `read_at`; only `ok` rows are evidence.
- A reply reaches mostly that conversation's readers and the person's
  followers: For You drops replies from accounts a viewer does not follow.
  Conversations of mutual follows and posts still inside 48 hours are where a
  reply is most visible.
- Marketer never replies, quotes, likes, follows or DMs on X.

## Keeping this note current

This technic and the baseline the ranking watch compares are refreshed together
by Engineer, never by Marketer: the watch's report gives the request the person
pastes into Engineer's chat. Until then the dated values above are what you read,
with their date and commit named in any advice that depends on them.
