# Ranking evidence

What the published X For You code says, with paths, so a claim can be checked
instead of trusted. All paths are in `xai-org/x-algorithm` at commit
`52d45989090e63992ba04e4f6cfccd73bf8cc05c` (2026-11-25) unless stated.

Keep three kinds of claim apart when you use this:

1. **In the code** — cite the file.
2. **Said by X** — official statements, which can differ from the code.
3. **Folklore** — repeated widely, not supported by either.

## Sources

| Repository | Status |
|---|---|
| `xai-org/x-algorithm` (Apache-2.0) | Current For You stack (Rust/JAX, Grok-based "Phoenix" transformer). Created 2026-01-19; near-daily commits since August 2026. |
| `twitter/the-algorithm` | Old Scala stack, last updated `c54bec0d` (2025-09-03). Superseded for For You. |
| `twitter/the-algorithm-ml` | 2023 heavy ranker, `b8521086` (2023-04-06). Superseded. |

## How a post is scored

The model predicts, per viewer, the probability of each action. The score is
the weighted sum (`xai-value-model/scoring.rs`, `fuse_heads`). Negative totals
are squashed below a small offset (`NEGATIVE_SCORES_OFFSET = 0.001`,
`xai-value-model/weights.rs`).

Weights from `home-mixer/params/param.rs`, which the README says a job keeps in
sync with production:

| Action | Weight |
|---|---|
| share via copy link | 20.0 |
| reply | 5.0, +15.0 when a mutual follow replies to an original post |
| quote | 5.0 |
| share via DM | 5.0 |
| follow author | 4.0 |
| share | 2.118 |
| repost | 1.0 |
| favorite (like) | 0.708 |
| click-dwell time | 0.385 |
| post click | 0.274 |
| link open | 0.2 |
| dwell, photo expand, quoted-post click | 0.05 each |
| unexplored post (in-network only) | 0.015 |
| dwell time | 0.0075 |
| profile click, video quality view, video open | 0 |
| not dwelled | −0.02 |
| block | −31.2 |
| not interested | −53.07 |
| mute | −58.8 |
| report | −234 |

Notes:

- The mutual-follow reply boost applies to original posts only
  (`xai-value-model/inputs.rs`, `bidirectional_boost_eligible`). History in
  `docs/BIDIRECTIONAL_BOOST_CHANGE.md`: tested from 2026-07-10 at 20, cut to 15
  on 2026-07-24.
- **Weights are not exchange rates between counts.** Comments in `param.rs` and
  `scoring.rs` say so: a report's base probability is more than 1000× lower than
  a like's, which is why its weight is large. Do not write "1 report = 330
  likes".
- Only engagement on posts served in Home counts toward ranking, so traffic
  arriving by direct link does not feed the score.
- `vm-ranker/params.rs` carries a second, slightly different set (favorite 0.5,
  not interested −47.52). Treat `home-mixer/params/param.rs` as canonical;
  experiments may run other values.
- README changelog: from 2026-10-08 the ranker better predicts time spent; from
  2026-10-13 retrieval is trained toward posts people read to the end.

## Where candidates come from

- **In-network:** recent posts from accounts the viewer follows (`thunder/`).
- **Out-of-network:** Phoenix two-tower retrieval from the viewer's engagement
  history, `simclusters/`, and a shared popular-posts list
  (`home-mixer/sources/popular_posts_source.rs`).
- All are ranked by the same model, then adjusted (`vm-ranker/params.rs`,
  `xai-value-model/scoring.rs`):
  - out-of-network × 0.75 (`OonWeightFactor`); in-network replies and reposts
    are treated as out-of-network; topic feeds use × 0.5
    (`TopicOonWeightFactor`);
  - author diversity: an author's k-th post × `(1 − 0.25)·0.5^k + 0.25`, so
    0.625 for the second and never below 0.25;
  - a DPP rerank trades a little score for less similarity between neighbours.
- **New-author trial** (`home-mixer/scorers/author_cold_start.rs` and the
  cold-start params): original posts from authors with ≤ 50,000 followers, at
  most 2 hours old, with fewer than 200 home impressions. One eligible post can
  be lifted toward roughly slot 15–16. Viewers are split into experiment arms,
  so this may not apply to everyone.

## Filters

`home-mixer/filters/`:

- posts older than 48 hours are dropped (`MAX_POST_AGE`, `home-mixer/params/config.rs`);
- out-of-network reposts and replies are dropped (`oon_retweet_reply_filter.rs`);
- `self_reply_chain_filter.rs` keeps a reply only if the first non-self account
  up its thread is someone the viewer follows — so most of a thread's follow-up
  posts never reach non-followers;
- duplicates, already-seen posts, muted keywords, blocked and muted authors;
- `DedupConversationFilter` collapses several branches of one conversation.

After selection, `visibility-filtering/` can allow, label, interstitial or drop
a post, using spam, abuse, authenticity and reputation classifiers (`grox/`,
`agatha/`, `bdsm/`, `user-cred-v2/`). Some spam rules hide a post only from
non-followers.

## Content features

- **Links:** no penalty in the scoring path; link open is weighted +0.2.
- **Length, URLs, newlines, media count:** computed in
  `home-mixer/models/content_features.rs` for an optional debias payload that is
  off by default (`UserDebiasEnabled = false`). They do not change the score
  directly today.
- **Video:** quality views only count for videos of 10 seconds or more, and that
  weight is currently 0. Watch time counts through the dwell heads.
- **Age:** a post-age bucket is a model input; beyond that there is no
  hand-written decay curve, just the 48-hour cutoff.
- **Premium / verified:** no boost in 2026 For You ranking. The 2023 code had
  4× in-network and 2× out-of-network multipliers; by 2025 they were renamed and
  set to 1.0. "Author verified" survives only as an input to the separate model
  that orders replies inside a conversation.
- **Hashtags and mentions:** no ranking logic found.

## What X has said

- January 2026: Musk said the new algorithm would be open-sourced and updated
  every four weeks; X Engineering announced the release on 2026-01-20. The
  four-week cadence is not confirmed; commits are far more frequent.
- Nikita Bier (head of product), October 2025 and April 2026, via secondary
  reports: links are not deboosted; link posts do worse because people leave and
  forget to engage, so put the link in the post with context.
- The README documents the mutual-follow boost history and a label-transparency
  page at `x.com/i/jf/under_the_hood`.

## What is not knowable from the code

- No trained Phoenix checkpoints are published (`phoenix/README.md`: code and
  synthetic data only). Which wording or topics raise the predicted
  probabilities for an audience cannot be read off the repository.
- Grox prompts and some spam rules are withheld (README, "What's not in this
  repo?").
- Live experiment buckets can differ from the defaults in the repository.
