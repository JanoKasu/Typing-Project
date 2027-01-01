# Where the finger effort numbers come from

Keystroke scores a keyboard arrangement by adding up two costs over a text: moving from one
key to the next, and pressing each key. This page says what each number in
[`core/optimize.blood`](../core/optimize.blood) rests on. `blood run --release study.main`
downloads the data, measures the numbers again and fails if the optimizer no longer
matches them.

## The formula

```text
effort = sum over pairs (share of pairs x moving cost) + sum over keys (share of keys x pressing cost)

moving cost = 0 when the hands alternate, otherwise
              8 + 6 for each row crossed + 15 if one finger types both keys
```

Pressing costs, for the left hand. The right hand mirrors it.

| | Little | Ring | Middle | Index | Inner column |
| --- | --- | --- | --- | --- | --- |
| Top row | 26 | 16 | 11 | 13 | 21 |
| Home row | 18 | 12 | 5 | 1 | 13 |
| Bottom row | 24 | 27 | 18 | 13 | 25 |

One unit is a millisecond of delay, or the discomfort judged to match it. The easiest key
costs 1 so that no text is free. A doubled letter costs the same in every arrangement, so it
is left out.

## What each number rests on

| Number | Evidence | How firm |
| --- | --- | --- |
| Same hand, 8 | Typing speed | Measured: 8.4 ± 5.5 ms |
| Each row crossed, 6 | Typing speed | Measured, loosely: 6.0 ± 5.1 ms |
| Same finger, 15 more | Typing speed | Measured: 15.0 ± 8.4 ms |
| Twelve keys against each other | Comfort | Measured, for the left hand only |
| Comfort against speed | Both | Judgment, resting on one shared measurement |
| Inner columns | Comfort | Judgment, from pairs that used them |
| Right hand as a mirror of the left | None | Assumption |

The ± figures are 95% confidence intervals.

### Moving: how long typists take

The [136 Million Keystrokes](https://userinterfaces.aalto.fi/136Mkeystrokes/) study (Dhakal,
Feit, Kristensson and Oulasvirta, 2018) logged every key that volunteers pressed in an online
typing test. We used the 10,165 logs that Williams and others corrected and published with
their [Typability Index](https://github.com/EA-Williams/The-Typability-Index). They were
chosen because their clocks needed repair, not for how those people type.

Only words typed right the first time count. Only practiced typists count: a typical gap
between 70 and 130 ms, and fewer than 10 backspaces for every 100 characters. That leaves
998,847 gaps from 3,696 people. Each gap is compared with that person's own typical gap, then
averaged for each of the 258 letter pairs that were typed at least 300 times. A least squares
fit splits what is left into causes:

| Cause | Milliseconds |
| --- | --- |
| Each time a pair is 2.7 times as common | -10.3 ± 1.7 |
| Second key is on the left | 7.9 ± 3.6 |
| Doubled letter | 28.3 ± 6.4 |
| Same hand | 8.4 ± 5.5 |
| Each row crossed | 6.0 ± 5.1 |
| Same finger | 15.0 ± 8.4 |

How common a pair is has to be in the fit. Everyone here practiced on QWERTY, so a common pair
is quick whichever fingers type it. Without that, the fit would mistake practice for ease.

**Speed says little about single keys.** With the causes above allowed for, no finger and no
row was reliably slower to land on than another. Only the inner column was, by about 5 ms. So
the pressing costs cannot come from this data.

### Pressing: which keys people would rather type

The Typing Preference Study behind Arno Klein's
[Engram study](https://doi.org/10.1080/10447318.2026.2665409) (2026) asked people which of two
short strings was more comfortable. Comparing doubled letters such as "ff" and "dd" ranks the
keys themselves: F, D, E, S, V, R, W, A, C, Z, Q, X. We use the published strengths, from the
volunteer sample (756 comparisons), in
[Engram Scoring Empirical Basis](https://github.com/binarybottle/keyboard_layout_scorers/tree/main/prep).
Neighbors in that list are often statistical ties, such as E and S, or Z, Q and X.

Those strengths have no milliseconds. To give them some, we used the one thing both studies
measure: crossing a row. In the comfort scores for 144 left-hand pairs, one step of dislike
feels as bad as crossing 0.57 rows. A row costs 6.0 ms, so a step costs 3.4.

Nobody compared single keys in the inner column. In 804 choices, 65.4% went to the pair that
avoided it. So each inner key costs the average of its row plus that much dislike, which comes
to about 4. Typing speed put it at about 5.

## Where the evidence disagrees

- **Same finger.** The comfort study found almost no dislike of using one finger twice, once
  rows are allowed for. Typing speed shows a clear cost, as did a smaller lab study by
  [İşeri and Ekşioğlu](https://www.researchgate.net/publication/277414750_Estimation_of_digraph_costs_for_keyboard_layout_optimization)
  (7 people). We went with speed.
- **Left hand.** It was about 8 ms slower. We left that out, because it may only reflect that
  most people are right-handed, and because scoring it would push work onto one hand.
- **Self-taught typists.** The logs do not say which finger pressed a key. Some people break
  the textbook rules, so the true cost of reusing a finger is probably higher than 15.

## What changed

The old weights were set by hand. This compares how well each formula lines up with the data,
where 1 would be perfect. The speed column allows for how common each pair is.

| | Speed (258 pairs) | Comfort (144 pairs) |
| --- | --- | --- |
| Old formula | 0.28 | 0.85 |
| New formula | 0.57 | 0.82 |

The new formula fits speed much better and comfort about as well. It was fitted to this data,
so some gain is expected. Fitting the moving costs without a pair and then predicting that
pair gives nearly the same result as including it (0.57 against 0.59, for moving costs alone).

- Distance along a row no longer counts. The old formula charged A to F as much as reusing a
  finger on neighboring keys. Nothing in the speed data supports that.
- The middle of the top row now beats the little finger's home key, because people prefer it.
- Pressing no longer counts three times by decree. Its scale comes from the two studies.
- Moving now counts in full. A slip in the old code halved it, so pressing really counted six
  times as much.

For the 60 books, with QWERTY as 100:

| | Old formula | New formula |
| --- | --- | --- |
| Colemak | 65 | 70 |
| Keystroke's arrangement for the books | 58 | 61 |

## How much the uncertainty matters

We moved each weight to both ends of its margin and solved again. The arrangement on the site
stayed within 2 points of the best one found each time, and always ahead of Colemak and
QWERTY. That is partly because it was tuned for these books. Single letters do move around,
so the exact places of rarer keys mean little.

The comparison of formulas, this check and the look at single keys were done once, by hand.
`study.main` repeats everything else.

## Using the data

The typing logs are free for research and other non-commercial use, with credit to their
authors. This repository holds only the numbers measured from them, never the logs. The
comfort scores are published under the MIT License.
