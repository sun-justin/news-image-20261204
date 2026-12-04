# Friday 4 December 2026 — 37 dated stories, 9 regions

One image that sums up Friday 4 December 2026 in world news: India's
parliament votes a 33% women's quota into a bigger Lok Sabha, the WMO
calls this the strongest El Nino on record, and Nvidia's CEO admits its
chips were smuggled to China.

## What it is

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

```
python3 main.py
```

Writes `/output/entry.png` (or `$ENTRY_OUT` when set). Deterministic:
two runs produce byte-identical output. The PNG is 1024x1024 and under
1 MiB.

## Sources

Every story names its outlets on the card or line. Lead stories were
verified against: The Hindu BusinessLine, LawBeat, TBS News and Informist
(India bills); WMO, AFP, UN News and BusinessDay (El Nino); CBS News,
NPR, Blockonomi and Fox News (Nvidia hearing).
