---
name: x-algorithm
description: Write and review X (Twitter) posts and threads using what X's open-source For You ranker actually rewards and penalises, with citations to the published weights instead of growth-hacker folklore. Use for "write a tweet", "draft an X post or thread", "make this post perform better on X", "what does the X algorithm reward", "should I put the link in a reply", "does Premium boost reach", or reviewing post copy before it is scheduled.
metadata:
  category: docs
---

# X algorithm

Write X posts that the published For You ranker is built to distribute, and
stop agents repeating ranking myths. This skill covers *what to write and
how to shape it*. To get the post into a scheduler with its formatting and
images intact, use the `postiz-posting` skill alongside it.

Evidence snapshot: `xai-org/x-algorithm` at commit
`52d45989090e63992ba04e4f6cfccd73bf8cc05c` (2026-11-25). The full weight table,
file paths and the list of debunked claims are in
[references/ranking-evidence.md](references/ranking-evidence.md).

**Check it is still current first.** X changes this code almost daily. Run the
bundled checker, resolving `scripts/` relative to this skill's directory:

```bash
python3 <skill-dir>/scripts/check_freshness.py
```

It compares the snapshot with X's latest commit and prints any action weight
that now differs, read from the live source.

- **Exit 0:** the evidence holds. Background files may have changed; ignore them.
- **Exit 2:** a source behind the skill's claims changed. Use any printed live
  weights over the tables here, and say in your hand-back that the snapshot is
  stale. Do not read the changed files for ordinary writing. Read one only when
  you are about to quote the specific claim it backs as current; the
  file-to-claim table is in [references/refresh.md](references/refresh.md).
- **Exit 3:** X's code moved but the checker could not confirm what changed
  (no GitHub token, rate-limited, or the weights file could not be read). If
  it says "Weights are current as printed", the weights were compared live;
  otherwise treat every number as of the snapshot date. Do not call the
  snapshot stale on this alone.
- **Exit 1:** GitHub was unreachable. Say the numbers are as of the snapshot
  date.

[references/refresh.md](references/refresh.md) also says how to update the
skill itself.

## What the ranker optimises

For each viewer, the model predicts the probability of each action on a post
and adds them up with fixed weights. A few facts follow from the code:

- **Conversation and sharing beat likes.** Per unit of predicted probability a
  reply, quote or DM share is worth about 7× a like, copying the post's link
  about 28×, and a follow from the post about 5.6×. A reply from a mutual
  follower on an original post is worth far more again.
- **Negative reactions are very expensive.** "Not interested", mute, block and
  report carry large negative weights. Content that a minority finds annoying
  can cost more than the likes it earns elsewhere.
- **Attention counts.** Dwell and click-dwell time are scored. Since October
  2026 the ranker predicts time spent better, and retrieval (which posts get
  considered at all) is trained toward posts people read to the end. A post
  that holds attention helps; one that is skimmed and abandoned does not.
- **Posts have a 48-hour life.** Anything older is filtered out of For You.
- **Reach beyond followers costs a 0.75× multiplier**, and an author's second
  post in the same feed gets 0.625×, the third less. Several posts in a burst
  compete with each other.
- **Small accounts get a trial.** An original post less than 2 hours old from an
  account with at most 50,000 followers can be lifted into a test slot while it
  has few impressions. The first two hours matter.

What the code cannot tell you: the trained model is not published, so nobody can
derive which wording or topics raise those probabilities for a given audience.
Treat everything below as direction, never as a reach guarantee, and never quote
a weight as "1 reply = 7 likes" — the weights apply to predicted probabilities,
not counts.

## Procedure

1. **Find the house voice first.** If the project has a brand-voice or style
   document, follow it over your own defaults. If there is none, or it is an
   empty template, write plainly in the register of the account's recent posts
   and say in your hand-back that no voice guide was available. Check what the
   account has already posted on the topic so you do not repeat it.
2. **Pick one job for the post.** One announcement, one question, one result.
   A post that tries to do three things gets skimmed.
3. **Write the first line as the hook.** It is what shows in the feed and
   decides whether anyone reads on. Lead with the most concrete true thing you
   have — the result, the date, the change — or, when there is nothing specific
   to announce, a sharp question or a vivid one-line description. Never a
   preamble like "Big news!", and never invent a number, prize or date to make
   the hook land.
4. **Shape it for reading, not for a wall of text.**
   - One idea per short paragraph, with a **blank line between paragraphs**.
     Agents routinely omit these; dense blocks lose readers before the end.
   - Use lists only for real lists (dates, steps, prizes), each item on its own
     line.
   - Keep it as short as the message allows. A long post is fine only when every
     line earns the next one.
5. **Give people a reason to reply, quote or share.** Ask a real question you
   want answered, invite a prediction, or include something worth sending to a
   friend. Do not beg for engagement ("like and RT!", "comment below!"): it reads
   as spam and invites "not interested".
6. **Add media when it carries information.** A screenshot, gameplay clip, chart
   or card image the post is about. Media is not boosted by the ranker itself,
   but it holds attention. Do not attach decorative stock images.
7. **Links: include them in the post when the post needs them**, with enough
   context that people engage before leaving. The code has no link penalty and
   X's head of product says links are not deboosted; the cost is that people who
   click away often do not come back to engage.
8. **Threads only when the story genuinely needs several posts.** Threads are
   not boosted: your own follow-up replies are filtered for most non-followers,
   and the conversation is collapsed to one branch. The first post must stand on
   its own.
9. **Avoid what triggers negative signals:** misleading hooks, engagement bait,
   repeated near-identical posts, piling on hashtags or @mentions, and
   reply-spamming other accounts.
10. **Space posts out.** Because later posts from the same author are
    discounted in a viewer's feed, spread several announcements across the day
    rather than firing them together.

Before handing a draft over, check: does the first line work on its own, are the
paragraphs separated, is there one clear reason to reply or share, and would any
reasonable follower mute you for it?

## Claims to correct when you hear them

- "Premium/verified accounts get 2–4× reach" — that was 2023 code; it is not in
  the 2026 For You ranking.
- "Put the link in the first reply" — there is no link penalty, and your own
  replies are mostly hidden from non-followers.
- "Use 3–5 hashtags" — no ranking logic rewards hashtags.
- "Replies are worth 75× a like" / "author replies are 75×" — 2023 weights that
  no longer exist.
- "Threads get boosted" — they do not; see step 8.
- "One report cancels hundreds of likes" — the weights apply to predicted
  probabilities, and the code comments rebut this directly.

Details and sources are in [references/ranking-evidence.md](references/ranking-evidence.md).
