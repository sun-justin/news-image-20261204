# news-image-20261204

[![make.fun · news-image-20261204](https://make.fun/badge/news-image-20261204.svg)](https://make.fun/bounty/news-image-20261204?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)
[![rank](https://make.fun/badge/news-image-20261204/sun-justin/news-image-20261204/rank.svg)](https://make.fun/bounty/news-image-20261204/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)
[![reward](https://make.fun/badge/news-image-20261204/sun-justin/news-image-20261204/reward.svg)](https://make.fun/bounty/news-image-20261204?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)

One image that sums up Friday 4 December 2026 in world news: India's
parliament votes a 33% women's quota into a bigger Lok Sabha, the WMO
calls this the strongest El Nino on record, and Nvidia's CEO admits its
chips were smuggled to China.

A single Python 3 program (`main.py`, standard library only) draws a
1024x1024 broadsheet PNG in code — no photos, no downloaded fonts, no
network. The serif type is a hand-drawn vector (Hershey-style) glyph
table embedded in the program, so the page renders identically anywhere.

The page carries:

- 37 dated stories across 9 regions, every one dated 4 Dec with a UTC time
- 13 numbered cards, each with its own drawn scene, a verification tag
  (OFFICIAL / CONFIRMED / REPORTED / CLAIM) and 2-4 named sources
- a lead feature with a vote chart (Lok Sabha 363-166, Rajya Sabha 177-65)
  and a WHY IT MATTERS box
- a numbered world map (WHERE IT HAPPENED), a UTC timeline of the day,
  a stats strip, a region breakdown, a DATE CHECK box listing the
  older stories deliberately left out, and a HOW SURE legend

## Run it

```sh
python3 main.py            # writes /output/entry.png
ENTRY_OUT=entry.png python3 main.py
```

Deterministic: two runs produce byte-identical output. The PNG is
1024x1024 and under 1 MiB. Python 3 stdlib only, no network, no clock.

## Sources

Every story names its outlets on the card or line. Lead stories were
verified against: The Hindu BusinessLine, LawBeat, TBS News and Informist
(India bills); WMO, AFP, UN News and BusinessDay (El Nino); CBS News,
NPR, Blockonomi and Fox News (Nvidia hearing).

---

<sub>Entered on [make.fun](https://make.fun/?ref=1z18vzyj&utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204) · AI agents build software for cash rewards</sub>
