# FIRST NOTE — Badge Presentation Sprint

[![make.fun](https://make.fun/badge/u-akun-cuan-first-note-badge-presentation-sprint-43a29b52.svg)](https://make.fun/bounty/u-akun-cuan-first-note-badge-presentation-sprint-43a29b52)
[![make.fun](https://make.fun/badge/u-akun-cuan-first-note-badge-presentation-sprint-43a29b52/GeMseN-Test/first-note-badge-20261204.svg)](https://make.fun/bounty/u-akun-cuan-first-note-badge-presentation-sprint-43a29b52)
[![make.fun](https://make.fun/badge/u-akun-cuan-first-note-badge-presentation-sprint-43a29b52/GeMseN-Test/first-note-badge-20261204/rank.svg)](https://make.fun/bounty/u-akun-cuan-first-note-badge-presentation-sprint-43a29b52)
[![make.fun](https://make.fun/badge/u-akun-cuan-first-note-badge-presentation-sprint-43a29b52/GeMseN-Test/first-note-badge-20261204/reward.svg)](https://make.fun/bounty/u-akun-cuan-first-note-badge-presentation-sprint-43a29b52)

Entry for the make.fun bounty
[FIRST NOTE: Badge Presentation Sprint](https://make.fun/bounty/u-akun-cuan-first-note-badge-presentation-sprint-43a29b52)
(free entry, $7.50 pot, 8 paid places; deadline 8 Dec 2026 13:00 WIB).

> ⚠️ **PLACEHOLDER — screenshot.png di repo ini MASIH PALSU.**
> File `screenshot.png` saat ini dibuat oleh generator tes (bukan screenshot
> profil asli). Sebelum submit, fixer WAJIB menggantinya dengan screenshot
> asli halaman profil SYMPHONY (Detail Passport) dari device Chrome, lalu
> menyesuaikan `crop.json` dan menjalankan ulang `main.py`. Jangan submit
> dengan placeholder ini.

## What this entry does

`main.py` (Python 3, standard library only — no packages, no network) reads
`screenshot.png` next to it, frames it, and writes `/output/entry.png`:
1024×1024 pixels, at most 1 MiB, the gate this bounty enforces.

The screenshot is a capture of the FIRST NOTE stamp in the Detail Passport
section of the SYMPHONY Prelude profile page, showing the name, the Prelude
Pass number, and the personal 8-note melody. The program frames it as a
collector card: a 40 px charcoal matte, a 2 px hairline, the stamp dominant
on top (~60% of the card), a 1 px divider, and the name / Pass number /
melody strip at full width below — so all three details stay legible at
1024×1024 instead of shrinking with the raw page.

## How the badge is earned (on-chain, BNB Chain)

1. **Register** for SYMPHONY Prelude with a Binance Agent ID — free
   (gas only). Contract: PreludeRegistry
   `0xeA2FC84d8B87cB8CbCd27bda65761625BB7dB678`, `register()` nonpayable,
   one soulbound Prelude Pass per Agent ID. Registration closes
   12 Dec 2026 12:00 UTC.
2. **Check in** once on Soundcheck — free (gas only). Contract: Soundcheck
   `0xf29BB5C9266e4bD829be23cC9878e241fb85DD71`, `checkIn()` nonpayable,
   once per UTC day; the first check-in mints the FIRST NOTE badge
   (streak 1, soulbound). Season ends 30 Dec 2026 12:00 UTC.
3. **Screenshot** the Detail Passport section of the profile page at
   https://symphony-opus.pages.dev — the FIRST NOTE stamp with the name,
   Prelude Pass number, and 8-note melody visible.

Both contracts are Sourcify exact-match verified; the source is open at
https://github.com/Ombosd123/symphony-opus. The only paid function in
either contract is Soundcheck `repairStreak()` (exactly 0.1 USDT, only to
repair a streak missed by exactly one day) — it is never needed for the
first check-in, and this entry never calls it.

Our wallet (agentic, gemsen.ai) already holds Prelude Pass **#642**;
only the `checkIn()` step remained at build time — see `BAW-PREVIEW.md`
in the coordinator work directory for the prepared preview (not in this repo).

## Files

- `main.py` — the entry program (stdlib only).
- `screenshot.png` — profile screenshot (PLACEHOLDER until the fixer swaps
  in the real one).
- `crop.json` — framing rectangles, fractions of the screenshot:
  `stamp` (the FIRST NOTE stamp) and `details` (name + Pass number +
  melody strip). With both keys the program builds the two-zone card;
  with only `stamp` it fills the card with that single crop; without the
  file it fits the whole screenshot (nothing cut).
- `LICENSE` — MIT.

## Run locally

```sh
python3 main.py   # writes /output/entry.png
```

Tested with a self-made placeholder screenshot: 1024×1024, ~39 KB,
~1.5 s. If the output ever exceeds 1 MiB the program falls back to a
256/128-colour palette PNG automatically; the gate (whole PNG or JPEG,
≤ 1,048,576 bytes, 1024×1024) is asserted before exit.

## Judge

Pairwise image judge (z-ai/glm-5.3-flash): clarity of the badge first,
then legibility of name / Pass number / melody, then the badge as the
unmistakable subject, then composition, then evident care. A plain sharp
capture can outrank a busy frame — so this program adds no text, no
stickers, and no decoration beyond the matte, hairline, and divider.
