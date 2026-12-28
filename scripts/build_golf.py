#!/usr/bin/env python3
"""Render the golf section: golf.html (hub) plus the deep pages, from data/golf.json
(written daily by Archibald's ghin-handicap skill) and data/golf-stats.json (computed
from Arccos-tracked rounds; strokes gained vs a scratch baseline calibrated to Arccos).

The section has its own skin (assets/css/golf.css), copied from the look of Arccos's
web dashboard at Jack's request: black canvas, dark cards, green gained / red lost.
Pages are generated whole. Run from the repo root: python3 scripts/build_golf.py
"""
import json
import math
import os
from html import escape
from datetime import date, timedelta
import golf_goals
import golf_privacy
import golf_story

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAR_HOLES = {'3': 4, '4': 10, '5': 4}  # a typical 18-hole card

PAGES = [('golf.html', 'Overview'), ('golf-story.html', 'My game'), ('golf-driving.html', 'Driving'), ('golf-approach.html', 'Approach'),
         ('golf-short-game.html', 'Short game'), ('golf-putting.html', 'Putting'),
         ('golf-rounds.html', 'Rounds'), ('golf-courses.html', 'Courses'),
         ('golf-trackman.html', 'TrackMan')]
CATS = [('driving', 'Driving', 'golf-driving.html'), ('approach', 'Approach', 'golf-approach.html'),
        ('short', 'Short', 'golf-short-game.html'), ('putting', 'Putting', 'golf-putting.html')]
BAND_COLORS = {'eagle': 'var(--accent-2)', 'birdie': 'var(--accent)', 'par': 'var(--mark)',
               'bogey': 'var(--signal-fill)', 'double+': 'var(--signal)'}


def num(v):
    return -float(v[1:]) if str(v).startswith('+') else float(v)


def show(v):
    return f'+{abs(v):.1f}' if v < 0 else f'{v:.1f}'


def month(d):
    return date.fromisoformat(d).strftime('%b %Y')


def decisive(rng):
    return bool(rng) and (rng[1] < 0 or rng[0] > 0)


def rng_text(ci):
    if not ci:
        return ''
    fmt = lambda x: ('−' if x < 0 else '+') + f'{abs(x):.1f}'
    return f'{fmt(ci[0])} to {fmt(ci[1])}'


def sg(v, dec=1):
    cls = 'pos' if v > 0 else 'neg' if v < 0 else ''
    txt = ('+' if v > 0 else '−' if v < 0 else '') + f'{abs(v):.{dec}f}'
    return f'<span class="{cls}">{txt}</span>' if cls else txt


def over_par(v):
    """Score relative to par: positive is worse, unlike strokes gained."""
    return f'<span class="{"neg" if v > 0 else "pos" if v < 0 else ""}">{v:+.1f}</span>'


def chart(revs, today):
    x0, x1, y0, y1 = 44, 704, 24, 276
    pts = [(date.fromisoformat(r['date']), num(r['index'])) for r in revs]
    start, end = pts[0][0], date.fromisoformat(today)
    span = max((end - start).days, 1)
    top = max(2, math.ceil(max(v for _, v in pts) / 2) * 2)
    bottom = min(0, math.floor(min(v for _, v in pts) / 2) * 2)
    X = lambda d: x0 + (d - start).days / span * (x1 - x0)
    Y = lambda v: y1 - (v - bottom) / (top - bottom) * (y1 - y0)
    out = []
    for g in range(bottom, top + 1, 2):
        out.append(f'<line x1="{x0}" x2="{x1}" y1="{Y(g):.1f}" y2="{Y(g):.1f}" class="g"/>'
                   f'<text x="{x0 - 8}" y="{Y(g) + 4:.1f}" class="yl">{g}</text>')
    out.append(f'<line x1="{x0}" x2="{x1}" y1="{Y(0):.1f}" y2="{Y(0):.1f}" class="inv" stroke-dasharray="6 5"/>'
               f'<text x="{x1}" y="{Y(0) - 8:.1f}" class="ml" text-anchor="end">Scratch</text>')
    m = date(start.year, start.month, 1)
    while m <= end:
        if m >= start:
            out.append(f'<text x="{X(m):.1f}" y="300" class="xl">{m.strftime("%b")}</text>')
        m = date(m.year + (m.month == 12), m.month % 12 + 1, 1)
    path, prev = [], None
    for d, v in pts:
        path.append(f'{"M" if prev is None else "L"}{X(d):.1f},{Y(prev if prev is not None else v):.1f}')
        path.append(f'L{X(d):.1f},{Y(v):.1f}')
        prev = v
    path.append(f'L{X(end):.1f},{Y(prev):.1f}')
    out.append(f'<path d="{" ".join(path)}" class="val"/>')
    low_d, low_v = min(pts, key=lambda p: (p[1], -p[0].toordinal()))
    out.append(f'<circle cx="{X(low_d):.1f}" cy="{Y(low_v):.1f}" r="4" class="dot"/>'
               f'<text x="{X(low_d):.1f}" y="{Y(low_v) + 20:.1f}" class="ml" text-anchor="middle">Low: {show(low_v)}</text>')
    out.append(f'<circle cx="{X(end):.1f}" cy="{Y(prev):.1f}" r="4" class="dot"/>'
               f'<text x="{X(end) - 6:.1f}" y="{Y(prev) - 12:.1f}" class="ml" text-anchor="end">Now: {show(prev)}</text>')
    return ('<div class="dca-scroll"><svg viewBox="0 0 720 312" role="img" class="dca-chart" '
            f'aria-label="Handicap Index from {month(revs[0]["date"])} to {month(today)}">\n' + '\n'.join(out) + '\n</svg></div>\n')


# ---------------------------------------------------------------------------
# shell
# ---------------------------------------------------------------------------

SHELL = '''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
  <title>{title}</title>
  <meta name="description" content="{desc}">
  <link rel="canonical" href="https://jackraney.com/{slug}">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="Jack Raney">
  <meta property="og:title" content="{ogtitle}">
  <meta property="og:description" content="{desc}">
  <meta property="og:url" content="https://jackraney.com/{slug}">
  <meta property="og:image" content="https://jackraney.com/assets/img/og.png">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="theme-color" content="#f4f1e8">
  <link rel="icon" href="assets/img/favicon-32.png" sizes="32x32" type="image/png">
  <link rel="icon" href="assets/img/favicon-64.png" sizes="64x64" type="image/png">
  <link rel="apple-touch-icon" href="assets/img/apple-touch-icon.png">
  <script>try{{var t=localStorage.getItem("theme");if(t==="light"||t==="dark")document.documentElement.setAttribute("data-theme",t)}}catch(e){{}}</script>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400..700&family=Overpass:ital,wght@0,300..900;1,300..900&family=Overpass+Mono:wght@400;500&display=swap">
  <link rel="stylesheet" href="assets/css/site.css">
  <link rel="stylesheet" href="assets/css/golf.css">
</head>
<body>

<a class="skip" href="#main">Skip to content</a>

<header class="gtop">
  <div class="who">
    <a class="wordmark" href="index.html">Jack Raney</a>
    <span class="chip">Index<b>{index}</b></span>
  </div>
  <nav class="gnav" aria-label="Golf section">{nav}</nav>
  <div class="gpills"><span class="gpill">Goal: Scratch</span><span class="gpill">{rounds_pill}</span>
    <button class="theme-toggle" type="button" aria-label="Switch theme">
      <svg viewBox="0 0 20 20" aria-hidden="true"><circle cx="10" cy="10" r="7.25" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M10 2.75a7.25 7.25 0 0 1 0 14.5z" fill="currentColor"/></svg>
    </button>
  </div>
</header>

<main id="main" class="gwrap">
{content}
<p class="gnote">{note}</p>
</main>
<script src="assets/js/site.js"></script>
</body>
</html>
'''


def nav_links(current):
    return ''.join(f'<strong>{t}</strong>' if p == current else f'<a href="{p}">{t}</a>' for p, t in PAGES)


EXPLAIN = {'index': ('What a Handicap Index is',
           'A measure of scoring potential, not average score. With at least 20 scores, it generally '
           'averages the best 8 Score Differentials from the latest 20, with safeguards and adjustments. A '
           'differential accounts for course difficulty. Fewer-score records use a different calculation. <a '
           'href="https://www.usga.org/content/usga/home-page/handicapping/world-handicap-system/topics/handicap-index-calculation.html">USGA '
           'method</a>.'),
 'differential': ('Score Differential',
                  'A score adjusted for course difficulty and playing conditions. Lower is better. The '
                  'colors here compare past differentials with my current index, not necessarily the index I '
                  'held on that date.'),
 'scratch': ('What scratch means',
             'Scratch means a 0.0 Handicap Index. Strokes gained here uses a locally calibrated scratch '
             'model. PGA Tour comparisons are separate and explicitly labeled; a scratch golfer is not a '
             'tour professional.'),
 'expected': ('Expected strokes',
              'The model estimates how many shots a scratch player needs to finish from a given position. A '
              'hypothetical position worth 3.0 expected strokes followed by one worth 1.8 produces 3.0 − 1.8 '
              '− 1 = +0.2 strokes gained.'),
 'sg': ('Strokes gained',
        'Expected strokes before the shot, minus expected strokes afterward, minus the shot and any '
        'penalties. Positive is better than the scratch model; negative is worse. −2.0 per 18 holes means '
        'about two strokes lost. Category totals include all shots; the putting distance table covers first '
        'putts only.'),
 'categories': ('Why the four categories add up to the total',
                'Every shot belongs to exactly one category, decided by where it was played from: off the '
                'tee on a par 4 or 5 is driving, a full shot to the green is approach, anything inside 50 '
                'yards that is not a putt is short game, and a putt is putting. Add the four up and you get '
                'the whole gap to scratch, which is why they always sum to the total.'),
 'range': ('How to read the uncertainty ranges',
           'These approximate 95% intervals describe sampling uncertainty under the model assumptions. They '
           'are not a 95% probability that a fixed true value lies inside the displayed band. A range '
           'touching or crossing zero does not clearly distinguish the result from scratch. Just five '
           'rounds, correlated shots and the calibrated baseline limit certainty beyond what these ranges '
           'capture.'),
 'thin': ('"Too few to read"',
          'A distance bucket with fewer than 8 shots behind it is greyed out and never chosen as a focus '
          'area. Three good chips in a row is not evidence. Under 3 shots it is not published at all.'),
 'gir': ('Green in regulation',
         'On the green in two shots fewer than par: one shot on a par 3, two on a par 4, three on a par 5. '
         'Miss it and I need an up and down to save par.'),
 'updown': ('Up and down',
            'Here: finish the hole in two strokes or fewer, including penalties, from the first non-putting '
            'shot inside 30 yards after a missed green. A chip-in counts too. This is not identical to '
            'scrambling, which asks whether par or better was saved after any missed green. Pitches from 30 '
            'to 50 yards are shown separately.'),
 'prox': ('Proximity',
          'The median distance from the ball to the hole after an approach: half the measured results finish '
          'closer, half farther away. The all-approach sample also includes shots that missed the green. '
          'This affects the next shot, but does not by itself diagnose putting skill.'),
 'leave150': ('Median leave from 150 yards',
              'Mark Broadie\'s one number for a mid-handicapper: approach shots that start 125 to 175 yards '
              'from the hole, off the tee or fairway, sorted from closest finish to farthest, and the middle '
              'one taken. Penalty balls are left out. Arccos does not record the lie, so "fairway" is inferred. '
              'The PGA Tour figure of about 23 feet is Broadie\'s, reported by golf.com; it is a tour '
              'comparison, not the scratch model.'),
 'split100': ('Outside and inside 100 yards',
              'The same strokes gained, split by where each shot started: more than 100 yards from the hole '
              '(tee shots and long approaches), or inside 100 yards (wedges, chips, bunker shots and every '
              'putt). Mark Broadie finds that a typical golfer going from 90 to 80 gains about two-thirds of '
              'the ten strokes outside 100 yards.'),
 'dispersion': ('Dispersion and miss tendency',
                'Dispersion describes how widely shots scatter. On the course, lateral and depth figures are '
                'sample standard deviations in yards, not a guaranteed percentage within a target. The '
                'tendency uses average left/right and long/short offsets. The TrackMan page uses a different '
                'spread measure: half the middle 80% range.'),
 'threeputt': ('Three-putts',
               'Three or more putts on one hole. What matters is what preceded them: the length of the first '
               'putt. The data records where each putt started but not how far the second one was left, so I '
               'can say long first putts come before three-putts, and not whether the lag or the short one '
               'was the miss.'),
 'leak': ('What a focus-area share means',
          'A candidate area losing strokes in this sample. The percentage is its share of the three '
          'displayed focus estimates, not of all strokes lost. These estimates overlap with category totals '
          'and are not guaranteed recoverable strokes or a forecast of a lower handicap.'),
 'adjusted': ('Raw score and adjusted score',
              'GHIN caps every hole at net double bogey before it works out a handicap, so a blow-up hole '
              'counts for less than it cost me. The scorecard shows the <b>raw</b> score, what I actually '
              'made. The round total beside the course name is the adjusted one GHIN posted, which is why '
              'the two can differ.'),
 'makerate': ('First-putt make rate',
              'The percentage of first putts holed within each distance band. Later putts are excluded from '
              'this table. The comparison is a broad scratch reference, and the distances and sample mix may '
              'differ. Differences are percentage points: 33% versus 48% is 15 points lower.'),
 'carry': ('Carry, and why it is not the number on the sign',
           'Carry is where the ball lands, not where it finishes. On the course it rolls out, sometimes a '
           'long way, so a 150 yard carry is not a 150 yard club on firm ground. The club yardages '
           'use carry because it is the part a swing controls.'),
 'smash': ('Ball speed, club speed and smash factor',
           'Smash factor is ball speed divided by clubhead speed. Around 1.50 is a useful driver reference, '
           'not a universal hard ceiling. Strike location, delivered loft and measurement conditions all '
           'matter; a low ratio alone does not prove an off-center strike.'),
 'spread': ('How TrackMan spread is calculated',
            'The spread is half the distance between the 10th and 90th percentiles. It describes the width '
            'of the middle 80% of recorded shots. It need not be symmetric around the median or target. The '
            'outer tails remain in the data, but this number does not describe them.'),
 'gapping': ('Gapping',
             'The difference in typical carry between adjacent clubs. Compare measured clubs hit with '
             'similar intent and conditions. A large gap may need a different club or partial swing; '
             'overlapping distances may still serve different trajectories or lies. Sample values cannot '
             'establish my actual gaps.'),
 'corridor': ('The practice corridor',
              'A 36-yard-wide strip, 18 yards either side of the target line. This uses TrackMan lateral '
              'position at carry, not fairways hit on the course. It is a practice accuracy measure; it does '
              'not reproduce hazards, slopes or penalty outcomes.'),
 'swinglen': ('Why swing lengths are "inferred"',
              'TrackMan records the ball, not the backswing. The wedge matrix groups each club’s shots by '
              'carry and calls the groups short, stock and full, which is a guess from the result. It only '
              'appears for a club with enough shots and clear separation between them, and it is never '
              'presented as something measured.'),
 'practicegrade': ('Session checks',
                   'Driver corridor percentage and wedge carry consistency are compared with saved '
                   'thresholds. A partial-bag or measurement session can still show these checks; they do '
                   'not establish that the original practice plan was completed. No intended carry target is '
                   'recorded, so target-distance accuracy cannot be graded.'),
 'preview': ('Why sample values remain',
             'Sample values illustrate the layout and are not my measurements. After a partial-bag session, '
             'unhit clubs keep their clearly labeled samples. Samples never enter my aggregate data, goals '
             'or session checks.'),
 'swingweight': ('Swingweight',
                 'How heavy a club feels through the swing rather than what it weighs on a scale: the '
                 'balance between head and grip, written as a letter and a number. C9 is slightly lighter '
                 'than the D0 to D2 most stock clubs are built to. The gap between C9 and C9+ is about the '
                 'weight of a dollar bill, which is why the wedges can sit either side of it without feeling '
                 'different.'),
 'lie': ('Lie angle',
         'The angle between the shaft and the ground when the club is soled as designed. Delivered lie can '
         'influence face direction, particularly with more loft. A one-sided miss can also come from aim, '
         'face, path or contact, so dispersion alone cannot diagnose a lie adjustment.'),
 'bestinstate': ('Golf Digest’s rankings, and which is which',
                 'Three different lists turn up here. <b>America’s 100 Greatest</b> is the national ranking, '
                 'every course in the country, public and private. <b>100 Greatest Public</b> is the same '
                 'idea for courses anyone can book. <b>Best in State</b> is the deep one: a separate ranking '
                 'inside each state, covering close to a thousand courses across the fifty, which is why a '
                 'course can sit high in California and nowhere near the national list.'),
 'tour': ('What the tour numbers mean',
          'These are TrackMan’s published 2023 averages, released in 2024. The men’s sample includes '
          'PGA Tour and DP World Tour players; the women’s includes LPGA and LET players. Both combine '
          'competition and range shots. They are a reference, not a personal target or a diagnosis. '
          'Speed, strike, launch, spin and conditions all affect carry. '
          '<a href="https://www.trackman.com/blog/introducing-updated-tour-averages">TrackMan source and methods</a>. '
          'The published club table stops at pitching wedge.'),
 'plans': ('How practice follows from this',
           'The leak table is read straight into my practice sessions: the top leaks become the blocks I '
           'hit, and the session is built around them rather than around whatever I feel like practising. '
           'That is also why a bucket with too few shots is never allowed to rank, because a fluke would set '
           'the agenda for weeks.'),
 'penalty': ('What the penalty estimate means',
             'The model compares my penalty tee shots with my clean tee shots across this sample. They are '
             'not matched shots on identical holes, so course difficulty and club choice can affect the '
             'estimate. It is an association worth investigating, not a guaranteed saving.')}

# Short labels for the buttons. The full title still heads the explanation, but a
# button reads better as a noun than as a sentence, and never in quote marks.
EX_LABEL = {
    'index': 'Handicap Index', 'differential': 'Differential', 'scratch': 'Scratch',
    'expected': 'Expected strokes', 'sg': 'Strokes gained', 'categories': 'Why they add up',
    'range': 'The ranges', 'thin': 'Too few to read', 'gir': 'Greens in regulation',
    'updown': 'Up and down', 'prox': 'Proximity', 'dispersion': 'Dispersion',
    'leave150': 'Leave from 150', 'split100': 'Outside and inside 100',
    'threeputt': 'Three-putts', 'leak': 'Leaks', 'penalty': 'Penalty cost',
    'plans': 'How practice follows', 'adjusted': 'Raw and adjusted', 'makerate': 'Make rate',
    'swingweight': 'Swingweight', 'lie': 'Lie angle', 'carry': 'Carry', 'smash': 'Ball speed',
    'spread': 'Spread', 'gapping': 'Gapping', 'corridor': 'The corridor',
    'swinglen': 'Inferred swing lengths', 'practicegrade': 'How it is graded',
    'preview': 'Why these are grey', 'tour': 'The PGA numbers', 'bestinstate': 'The rankings',
}


# The terms the page being built uses, in first-use order. Every page ends with one fold that
# defines each of them once (Jack, 2026-11-06: buttons under every card defined Carry three
# times on one page; 30 of them across the golf tabs). terms_fold empties it.
PAGE_TERMS = []


def ex(key):
    """Note that the page uses a term. Its definition goes in the page's one definitions fold,
    not beside the text, so this returns nothing to place."""
    if key not in EXPLAIN:
        raise KeyError(key)
    if key not in PAGE_TERMS:
        PAGE_TERMS.append(key)
    return ''


def an(score):
    """"an 84", "a 79": the eighties are the only scores that take "an"."""
    return ('an ' if 80 <= score < 90 else 'a ') + f'{score:.0f}'


def explainers(*keys):
    """Terms the page's numbers need: they go in its definitions fold."""
    for k in keys:
        ex(k)
    return ''


def card(section, inner, cls='', icon='', explain=()):
    head = f'  <h2 class="gsect">{section}</h2>\n' if section else ''
    for k in explain:
        ex(k)
    return f'<section>\n{head}  <div class="gcard {cls}">\n{inner}\n  </div>\n</section>\n'


def beats_list(beats):
    """A page's story: each beat a short claim with its number, then the evidence (golf_story)."""
    items = ''.join(f'<li><b>{lead}</b> {detail}</li>' for lead, detail in beats if lead)
    return f'    <ol class="beats">{items}</ol>\n' if items else ''


def story_card(beats):
    """A page's story, one line each; the evidence opens on tap (Jack, 2026-11-09: the
    paragraphs became one line each on every tab, as on the overview)."""
    items = ''.join(f'<li><details><summary>{lead}</summary><p>{detail}</p></details></li>'
                    for lead, detail in beats if lead)
    return card('What the numbers say', f'    <ul class="lately">{items}</ul>', cls='gcard--story') if items else ''


def dash(inner):
    """A dashboard page body: full-width strips and equal-height pairs, one gap between them."""
    return f'<div class="dash">{inner}</div>\n'


def pair(a, b):
    """Two cards side by side at the same height; one alone takes the full width."""
    both = a and b
    return f'<div class="dash-row{"" if both else " dash-row--one"}">{a}{b}</div>' if (a or b) else ''


def statpair(a_lbl, a_val, b_lbl, b_val):
    return (f'<div class="statpair"><div><span class="lbl">{a_lbl}</span><span class="num num--lg">{a_val}</span></div>'
            f'<div><span class="lbl">{b_lbl}</span><span class="num num--lg">{b_val}</span></div></div>')


def rbar(frac, cls='', tick=None):
    t = f'<span class="tick" style="left:{tick:.0f}%"></span>' if tick is not None else ''
    return f'<span class="rbar"><i class="{cls}" style="width:{max(3, min(frac, 1) * 100):.0f}%"></i>{t}</span>'


# ---------------------------------------------------------------------------
# hub cards
# ---------------------------------------------------------------------------



# The overview is a dashboard (Jack, 2026-11-09: "not very readable... not symmetrical... needs
# more of a dashboard type feel"): a strip of headline numbers, the index chart full width, then
# pairs of equal-height cards. The four story paragraphs became one line each that opens on tap.

LEAK_PAGES = (('short', 'golf-short-game.html'), ('approach', 'golf-approach.html'),
              ('putt', 'golf-putting.html'), ('driv', 'golf-driving.html'), ('tee', 'golf-driving.html'))


def leak_href(name):
    low = name.lower()
    return next((h for k, h in LEAK_PAGES if k in low), 'golf-story.html')


def kpi(label, value, sub, text=False, flag=False):
    cls = ' kpi-num--text' if text else ''
    cls += ' is-signal' if flag else ''
    return (f'<div class="kpi"><span class="lbl">{label}</span>'
            f'<span class="num kpi-num{cls}">{value}</span><small>{sub}</small></div>')


def kpi_row(tiles, label, cls=''):
    return (f'<section class="kpis{" " + cls if cls else ""}" style="--n:{len(tiles)}" aria-label="{label}">'
            + ''.join(tiles) + '</section>\n')


def kpi_strip(stats, g):
    """The headline numbers: where the index is, how far from scratch the shot data puts me,
    what I shoot, and the year's best index. Every value is read off the data."""
    revs = g['revisions']
    now = num(revs[-1]['index'])
    when = date.fromisoformat(revs[-1]['date']).strftime('%b %-d')
    moved = num(revs[-2]['index']) - now if len(revs) > 1 else 0   # positive: the index went down
    arrow, cls = ('\u2193', 'pos') if moved > 0 else ('\u2191', 'neg')   # 3.9: no backslash in f-string {}
    sub = (f'<span class="{cls}">{arrow} {abs(moved):.1f}</span> on {when}'
           if abs(moved) >= 0.05 else f'Updated {when}')
    year_ago = (date.fromisoformat(revs[-1]['date']) - timedelta(days=365)).isoformat()
    low = min(num(r['index']) for r in revs if r['date'] >= year_ago)
    r18 = [r for r in (g.get('recent_rounds') or []) if r.get('holes') == 18 and r.get('score')]
    tiles = [kpi('Handicap Index', show(now), sub)]
    if stats:
        tiles.append(kpi('Strokes from scratch', f'{abs(stats["sg"]["total"]):.1f}',
                         f'per 18 holes \u00b7 {stats["rounds_n"]} tracked rounds'))
    if r18:
        tiles.append(kpi('Average score', f'{sum(r["score"] for r in r18) / len(r18):.1f}',
                         f'adjusted \u00b7 last {len(r18)} 18-hole posts'))
    tiles.append(kpi('Low, 12 months', show(low),
                     f'started at {show(num(revs[0]["index"]))} in {month(revs[0]["date"])}'))
    ex('index')
    return kpi_row(tiles, 'Headline numbers')


def stat_strip(stats):
    """The four box-score numbers behind the strokes lost."""
    d, a, sh, p = stats['driving'], stats['approach'], stats['short'], stats['putting']
    rounds18 = stats['holes'] / 18
    gs = sh.get('updown_greenside') or sh['updown']
    tiles = [kpi('Tee penalties', f'{d["tee_penalties"] / rounds18:.1f}',
                 f'a round \u00b7 {d["tee_penalties"]} in {d["tee_shots"]} tee shots')]
    if gs.get('of'):
        tiles.append(kpi('Up and down, inside 30 yd', f'{round(gs["made"] / gs["of"] * 100)}%',
                         f'{gs["made"]} of {gs["of"]} chances'))
    if p['three_putts']:
        tiles.append(kpi('Three-putts', p['three_putts'],
                         f'in {stats["rounds_n"]} rounds \u00b7 first putts {p["three_putt_first_ft"]} ft, '
                         f'{p["two_putt_first_ft"]} ft on two-putts'))
    tiles.append(kpi('Greens in regulation', f'{a["gir_pct"]}%', 'on in par minus two strokes'))
    return kpi_row(tiles, 'Key stats', 'kpis--sm')


def work_card(stats):
    """The three biggest leaks, ranked, each linking to its page."""
    leaks = (stats.get('leaks') or [])[:3]
    if not leaks:
        return card('What to work on', '    <p class="card-sub">Not enough tracked rounds yet to say where '
                    'the strokes go. Play a few with Arccos running and this fills in.</p>')
    top = max(abs(l['per_round']) for l in leaks) or 1
    rows = ''.join(f'<li><a href="{leak_href(l["name"])}"><span class="r">{i}</span>'
                   f'<span class="k">{escape(l["name"])}<small>{escape(l.get("basis") or "")}</small></span>'
                   f'<span class="val">\u2212{abs(l["per_round"]):.1f}</span>{rbar(abs(l["per_round"]) / top)}</a></li>'
                   for i, l in enumerate(leaks, 1))
    return card('What to work on', '    <p class="card-sub">Strokes lost a round, biggest first</p>\n'
                f'    <ol class="worklist">{rows}</ol>')


def story_lines(stats, g):
    """The overview's story, one line each; the evidence opens on tap."""
    return story_card(golf_story.overview(stats, g))


def trend_card(stats):
    """Whether the numbers are moving, from the snapshots taken as rounds come in."""
    path = os.path.join(ROOT, 'data', 'golf-trend.json')
    if not os.path.exists(path):
        return ''
    try:
        snaps = json.load(open(path, encoding='utf-8'))
    except (OSError, ValueError):
        return ''
    if not isinstance(snaps, list) or len(snaps) < 2:
        return ''
    rows = ''
    for s in snaps:
        sg = s.get('sg') or {}
        cells = ''.join('<td>%s</td>' % sg_fmt(sg.get(k)) for k, _, _ in CATS)
        rows += ('<tr><td><b>%d rounds</b><small>%d holes</small></td>%s<td class="tot">%s</td>'
                 '<td>%s</td></tr>'
                 % (s.get('rounds', 0), s.get('holes', 0), cells,
                    sg_fmt(s.get('total')), s.get('scoring', '\u2013')))
    head = ''.join('<th>%s</th>' % n for _, n, _ in CATS)
    inner = ('    <div class="table-wrap"><table class="gtable trend"><thead><tr><th>Sample</th>%s'
             '<th>Total</th><th>Scoring</th></tr></thead><tbody>%s</tbody></table></div>\n'
             % (head, rows))
    note = ('These are snapshots of an accumulating dataset, not independent rounds or equal-length periods. '
            'Collection started %s; there are %d tracked rounds. More data and consistent methods are needed to judge a trend.'
            % (month(snaps[0]['date']), (stats or {}).get('rounds_n', 0)))
    if len({s['date'] for s in snaps}) < len(snaps):
        note += (' The first rows share a date because a round was added back by a correction to '
                 'the maths, not because of golf. Later changes can also reflect corrections rather than improvement.')
    inner += '    <p class="vs-note" style="text-align:left">%s</p>' % note
    return fold_section('Is it moving?', '%d snapshots of the tracked rounds' % len(snaps), inner)


def sg_fmt(v):
    return sg(v) if isinstance(v, (int, float)) else '\u2013'


def rounds_card(stats, g):
    recent = [r for r in (g.get('recent_rounds') or []) if r.get('score')]
    idx = num(g['revisions'][-1]['index'])
    tracked_dates = {r['date'] for r in stats['rounds']} if stats else set()
    rows = []
    for r in recent[:5]:
        d = date.fromisoformat(r['date']).strftime('%b %-d')
        name = r.get('course') or 'Posted round'
        sub = f'{d} \u00b7 {r["holes"]} holes' + (' \u00b7 shots tracked' if r['date'] in tracked_dates else '')
        diff = r.get('differential')
        dcls = 'pos' if diff is not None and diff <= idx else 'warn'
        dtxt = f'<span class="num num--md {dcls}">{diff:.1f}</span>' if diff is not None else ''
        rows.append(f'<li><span class="course"><b>{name}</b><small>{sub}</small></span>'
                    f'<span class="score"><span class="num num--md">{r["score"]}</span>{dtxt}</span></li>')
    inner = (f'    <p class="card-sub">Score and differential \u00b7 green is at or better than my index</p>\n'
             f'    <ul class="rounds-list">{"".join(rows)}</ul>\n'
             f'    <p class="vs-note" style="text-align:left">GHIN totals are handicap-adjusted scores. '
             f'Raw Arccos scores are a separate sample.</p>')
    return card('Recent rounds', inner, explain=('index', 'differential'))


def holes_card(stats, g):
    """Scoring bands (Arccos) and over-par by par type (GHIN) in one card: how holes turn out."""
    b = stats['scoring']['bands']
    total = sum(b.values()) or 1
    segs = ''.join(f'<i style="width:{v / total * 100:.1f}%;background:{BAND_COLORS[k]}"></i>' for k, v in b.items())
    cells = ''.join(f'<div><span class="num num--lg">{v}</span>'
                    f'<span class="blbl" style="color:{BAND_COLORS[k]}">{k.replace("double+", "dbl+").title()}</span>'
                    f'<small>{v / total:.0%}</small></div>' for k, v in b.items())
    inner = (f'    <p class="card-sub">{stats["holes"]} holes over {stats["rounds_n"]} tracked rounds; '
             f'raw average {stats["scoring"]["avg18"]:.1f} on complete 18s</p>\n'
             f'    <div class="bandbar">{segs}</div>\n    <div class="bands">{cells}</div>\n')
    rows = par_rows(g)
    if rows:
        inner += (f'    <p class="lbl" style="margin-top:1.4rem">Over par a round, by hole type</p>\n'
                  f'    <ul class="drows">{rows}</ul>\n'
                  '    <p class="vs-note" style="text-align:left">Bands: Arccos-tracked holes. By hole type: GHIN '
                  'hole scores scaled to a card of four par 3s, ten par 4s and four par 5s.</p>')
    return card('How my holes go', inner)


def sg_card(stats):
    per, worst = stats['sg']['per_round'], stats['sg']['focus']
    tiles = []
    for key, name, href in CATS:
        v = per[key]
        color = 'var(--gain)' if v > 0 else 'var(--lose-hard)' if key == worst else 'var(--lose)'
        chip = '<span class="focus-chip">Focus</span>' if key == worst else ''
        ci = (stats['sg'].get('ci') or {}).get(key)
        band = f'<span class="tile-ci">{rng_text(ci)}</span>' if ci else ''
        tiles.append(f'<a class="sg-tile{" focus" if key == worst else ""}" href="{href}">{chip}'
                     f'<span class="lbl">{name}</span><span class="tbar"><i style="width:{min(abs(v) / 5, 1) * 100:.0f}%;background:{color}"></i></span>'
                     f'<span class="num num--md">{sg(v)}</span>{band}</a>')
    worst_name = dict((k, n) for k, n, _ in CATS)[worst]
    inner = (f'    <div class="sg-total"><div><span class="lbl">Total SG</span><p>Per round vs scratch</p></div>'
             f'<span class="num num--lg">{sg(stats["sg"]["total"])}</span></div>\n'
             f'    <div class="sg-tiles">{"".join(tiles)}</div>\n'
             f'    <p class="sg-line"><b>{worst_name}</b> is my biggest opportunity.</p>'
             + split_line(stats))
    return card('Strokes gained breakdown', inner, cls='gcard--sg',
                explain=('sg', 'range') + (('split100',) if split_line(stats) else ()))


def split_line(stats):
    """Broadie's outside/inside 100 yd split, under the four tiles. Absent until the calculator
    publishes it; then one sentence with the share, only when both halves are losses."""
    b = (stats.get('sg') or {}).get('by_100') or {}
    out, inn = b.get('outside'), b.get('inside')
    if out is None or inn is None:
        return ''
    share = (f' {round(inn / (out + inn) * 100)}% of my gap is inside 100 yards; for a typical golfer '
             'going from 90 to 80, Mark Broadie finds about two-thirds of the gain comes from outside it.'
             if out < 0 and inn < 0 else '')
    return (f'\n    <p class="sg-line">Outside 100 yd <b>{sg(out)}</b> · inside 100 yd, putts included '
            f'<b>{sg(inn)}</b>.{share}</p>')




def handicap_card(g):
    revs, today = g['revisions'], g['updated']
    cur = num(revs[-1]['index'])
    year_ago = (date.fromisoformat(today) - timedelta(days=365)).isoformat()
    low = min(num(r['index']) for r in revs if r['date'] >= year_ago)
    best = g.get('best_differential')
    minus = '−'
    best_txt = (f'{minus if best < 0 else ""}{abs(best):.1f}') if best is not None else '–'
    start = num(revs[0]['index'])
    peak = max(num(r['index']) for r in revs)
    peak_date = next(r['date'] for r in revs if num(r['index']) == peak)
    # The current index and the 12-month low head the page in the numbers strip, so this card
    # carries only what is not up there.
    facts = [('Started', f'{show(start)} <small>{month(revs[0]["date"])}</small>'),
             ('Peak', f'{show(peak)} <small>{month(peak_date)}</small>'),
             ('Best differential', best_txt), ('Revisions', len(revs))]
    meta = ('    <dl class="chart-meta">' + ''.join(f'<div><dt class="lbl">{k}</dt><dd>{v}</dd></div>'
                                                   for k, v in facts) + '</dl>\n')
    moved = start - cur
    if moved > 0.05:
        note = (f'{moved:.1f} lower than where this record starts. Progress has not been linear, '
                'so this is not enough to forecast a date for reaching scratch.')
    elif moved < -0.05:
        note = f'{abs(moved):.1f} higher than where this record starts.'
    else:
        note = 'Level with where this record starts.'
    ex('differential')
    return card('Handicap Index, every revision',
                meta + chart(revs, today) + f'    <p class="vs-note" style="text-align:left">{note}</p>')


def par_rows(g):
    par = g.get('by_par') or {}
    return ''.join(f'<li><span class="from">Par {p}s</span>'
                   + rbar(par[p]['avg_over_par'] * PAR_HOLES[p] / 10)
                   + f'<span class="n">{par[p]["holes"]} holes</span>'
                   f'<span class="val neg">+{par[p]["avg_over_par"] * PAR_HOLES[p]:.1f}</span></li>'
                   for p in ('3', '4', '5') if p in par)


def bypar_card(g):
    """The no-shot-data fallback page's only scoring card."""
    par = g.get('by_par') or {}
    if not par:
        return ''
    rows = [par_rows(g)]
    per_round = {p: par[p]['avg_over_par'] * PAR_HOLES[p] for p in ('3', '4', '5') if p in par}
    worst = max(per_round, key=per_round.get)
    lead = (f'Par {worst}s contribute the most in this illustration. GHIN adjusted hole scores are scaled to '
            'a hypothetical card with four par 3s, ten par 4s and four par 5s; this is not an actual round average.')
    return card('Where the strokes go', f'    <p style="margin:0 0 0.8rem;font-size:0.92rem">{lead}</p>\n    <ul class="drows">{"".join(rows)}</ul>')




# ---------------------------------------------------------------------------
# facet pages
# ---------------------------------------------------------------------------

def focus_card(title, text, big_val, big_lbl):
    return card('', (f'    <div class="focus-card"><div><h2>Focus area: {title}</h2><p>{text}</p></div>'
                     f'<div class="big"><span class="num num--lg">{big_val}</span><small>{big_lbl}</small></div></div>'))


def drow(frm, bar, n, val, thin=False):
    cls = ' class="thin"' if thin else ''
    note = ' · too few to read' if thin else ''
    return (f'<li{cls}><span class="from">{frm}</span>{bar}<span class="n">{n}{note}</span>'
            f'<span class="val">{val}</span></li>')


def page_driving(stats, g):
    d = stats['driving']
    fw = d['fairways']
    explainers('penalty', 'sg')
    measured = f'median of {d["driver_measured"]} drives' if d.get('driver_measured') else 'median'
    tiles = kpi_row([kpi('Driver total', f'{d["driver_median_yd"]} yd', f'{measured} \u00b7 includes roll'),
                     kpi('Longest total', f'{d["driver_longest_yd"]} yd', 'driver, on the course'),
                     kpi('Tee-shot penalties', d['tee_penalties'], f'in {d["tee_shots"]} tee shots'),
                     kpi('Fairways', f'{fw["hit"] / fw["of"]:.0%}', f'{fw["hit"]} of {fw["of"]}')],
                    'Driving on the course')
    td = d.get('tee_decision') or {}
    tee_card = ''
    if td.get('clubs'):
        rows = []
        for c in td['clubs']:
            med = c['median_yd'] or '–'
            rows.append(f'<tr><td>{c["club"]}</td><td>{c["shots"]}</td><td>{sg(c["sg_per_shot"], 2)}</td>'
                        f'<td>{c["penalty_rate"]}%</td><td>{med}</td></tr>')
        rows = ''.join(rows)
        v = td.get('verdict') or {}
        if v:
            verdict = (f'<b>Descriptive comparison, not a club-selection rule.</b> {v["better"]} is ahead by '
                       f'{abs(v["gap_per_shot"]):.2f} strokes per tee shot in this sample. Clubs were used on '
                       'different holes and in different situations. The data does not isolate the effect of club choice.')
        else:
            verdict = 'Not enough tee shots yet to compare clubs.'
        tee_card = card('Is the lay-up paying?',
                        '    <div class="table-wrap"><table class="gtable"><thead><tr><th>Club</th><th>Tee shots</th>'
                        '<th>SG per shot</th><th>Penalty rate</th><th>Median total (yd)</th></tr></thead><tbody>'
                        + rows + '</tbody></table></div>\n'
                        f'    <p style="margin:0.8rem 0 0;font-size:0.92rem">{verdict}</p>')
    return dash(tiles + tee_card)


def leave_tile(a):
    """Broadie's median leave from 125-175 yd. No tile until the calculator publishes it, and a
    thin sample says so rather than posing as a settled number."""
    lv = a.get('leave_150') or {}
    if lv.get('median_ft') is None:
        return []
    sub = f'{lv["shots"]} shots off tee or fairway · PGA Tour about 23 ft'
    return [kpi('From 150 yd', f'{lv["median_ft"]} ft', sub + (' · too few to read' if lv.get('thin') else ''))]


def page_approach(stats, g):
    a = stats['approach']
    rows = ''.join(drow(f'{b}', rbar(abs(v['sg_round']) / 2.5, 'ok' if v['sg_round'] > 0 else ''),
                        f'{v["shots"]} shots', sg(v['sg_round']), v.get('thin')) for b, v in a['buckets'].items())
    m, disp = a['miss_dir'], a.get('dispersion') or {}
    missgrid = (f'    <div class="miss-grid">'
                f'<span class="miss miss--long">Long<b>{m["long"]}</b></span>'
                f'<span class="miss miss--left">Left<b>{m["left"]}</b></span>'
                f'<span class="miss miss--gir"><i class="pin"></i>On green<b>{a["gir_pct"]}%</b></span>'
                f'<span class="miss miss--right">Right<b>{m["right"]}</b></span>'
                f'<span class="miss miss--short">Short<b>{m["short"]}</b></span></div>\n'
                f'    <p class="vs-note" style="text-align:center">Typical spread ±{disp.get("lateral_sd", "?")} yd across, '
                f'±{disp.get("depth_sd", "?")} yd deep · usual miss: {disp.get("tendency", "?")}</p>')
    tiles = kpi_row([kpi('Greens in regulation', f'{a["gir_pct"]}%', 'on in par minus two strokes'),
                     kpi('Approach shots', sum(v['shots'] for v in a['buckets'].values()), 'from more than 50 yd'),
                     kpi('Proximity, greens hit', f'{a["prox_gir_ft"]} ft', 'median distance to the hole'),
                     kpi('Proximity, all', f'{a["prox_all_ft"]} ft', 'counting the misses')]
                    + leave_tile(a),
                    'Approach numbers')
    mid = card('Strokes gained by starting distance (yd)', f'    <ul class="drows">{rows}</ul>'
               '<p class="vs-note">Contribution per 18 holes, not per shot. Negative means strokes lost; '
               'small samples are marked. Miss-direction counts use eligible approach finishes; GIR is a percentage of holes.</p>', explain=('sg', 'thin'))
    right = card('Where approach shots finish', missgrid, cls='gcard--center',
                 explain=('gir', 'prox', 'dispersion') + (('leave150',) if leave_tile(a) else ()))
    return dash(tiles + pair(mid, right))


def page_short(stats, g):
    s = stats['short']
    ud = s.get('updown_greenside') or s['updown']
    disp = s.get('dispersion') or {}
    rows = ''.join(drow(f'{b}', rbar(abs(v['sg_round']) / 2.5, 'ok' if v['sg_round'] > 0 else ''),
                        f'{v["shots"]} shots', sg(v['sg_round']), v.get('thin')) for b, v in s['buckets'].items())
    pitch = s.get('updown_pitch') or {}
    tiles = [kpi('Strokes gained', sg(stats['sg']['per_round']['short']), 'a round against scratch')]
    if ud.get('of'):
        tiles.append(kpi('Up and down, inside 30 yd', f'{round(ud["made"] / ud["of"] * 100)}%',
                         f'{ud["made"]} of {ud["of"]} chances'))
    if pitch.get('of'):
        tiles.append(kpi('Up and down, 30 to 50 yd', f'{round(pitch["made"] / pitch["of"] * 100)}%',
                         f'{pitch["made"]} of {pitch["of"]} chances'))
    tiles.append(kpi('Usual miss', (disp.get('tendency') or '?').title(), 'where chips finish', text=True))
    right = card('Strokes gained by starting distance (yd)', f'    <ul class="drows">{rows}</ul>'
                 '<p class="vs-note">Contribution per 18 holes, not per chip. Negative means strokes lost.</p>', explain=('updown', 'thin', 'sg'))
    return dash(kpi_row(tiles, 'Short game numbers') + right)


def page_putting(stats, g):
    p = stats['putting']
    solid = {b: v for b, v in p['buckets'].items() if not v.get('thin')}
    supported = {b: v for b, v in solid.items() if v.get('ci') and v['ci'][1] < 0}
    focus = min(supported, key=lambda b: supported[b]['sg_round']) if supported else None
    sg_rows = ''.join(drow(f"{b}'", rbar(abs(v['sg_round']) / 1.5, 'ok' if v['sg_round'] > 0 else ''),
                           f'{v["n"]} putts', sg(v['sg_round']), v.get('thin')) for b, v in p['buckets'].items())
    make_rows = []
    for b, v in p['buckets'].items():
        delta = v['made_pct'] - (v['scratch_pct'] or 0)
        cls = 'pos' if delta > 0 else 'neg'
        make_rows.append(drow(f"{b}'", rbar(v['made_pct'] / 100, 'ok' if delta >= 0 else '', tick=v['scratch_pct']),
                              f'{v["n"]} first putts', f'<span class="{cls}">{v["made_pct"]}% ({delta:+d} pp)</span>',
                              v.get('thin')))
    tiles = kpi_row([
        kpi('Strokes gained', sg(p['sg_round']), 'a round against scratch'),
        kpi('Putts a round', p['putts_round'], 'depends on greens hit, too'),
        kpi('Three-putts a round', round(p['three_putts'] / (stats['holes'] / 18), 1),
            f'{p["three_putts"]} in {stats["rounds_n"]} rounds'),
        kpi('Focus', f'{focus} ft' if focus else 'Keep measuring',
            'first putts lose here; a practice hypothesis' if focus else
            'no distance band is a proven weakness yet', text=not focus)], 'Putting numbers')
    mid = pair(card('First-putt strokes gained by distance', f'<ul class="drows">{sg_rows}</ul>'
                '<p class="vs-note">Contributions per 18 holes from first putts only. Later putts remain in '
                'the overall putting total, so these rows need not add up to it.</p>', explain=('sg', 'range')),
                card('First-putt make rate by distance', f'    <ul class="drows">{"".join(make_rows)}</ul>\n'
                  '    <p class="vs-note">▏ marks the saved scratch reference. pp = percentage points. '
                  'These are first putts, not every putt played. The saved benchmark lacks a traceable distance-matched source, so treat its differences as provisional.</p>',
                  explain=('makerate', 'thin')))
    return dash(tiles + mid)


def band_for(over):
    """The scoring band of one hole. 'dbl' rather than the bands card's 'double+'
    because this one becomes a CSS class."""
    return ('eagle' if over <= -2 else 'birdie' if over == -1 else 'par' if over == 0
            else 'bogey' if over == 1 else 'dbl')


def merge_card(ghin, sensor):
    """One hole-by-hole card from whichever sources exist.

    GHIN is the posted card and wins on par, score and putts; the Arccos round adds strokes
    gained, and stands alone when GHIN holds no hole detail. A hole Arccos missed
    simply has no strokes-gained figure rather than a zero."""
    holes = {}
    for h in (ghin or []):
        holes[h['h']] = {'par': h['par'], 'score': h.get('raw') or h['adj'], 'putts': h.get('putts'),
                         'yds': h.get('yds'), 'sg': None}
    for h in (sensor or []):
        e = holes.get(h['h'])
        if e is None:
            e = holes[h['h']] = {'par': h['par'], 'score': h['score'], 'putts': h.get('putts'), 'sg': None}
        e['sg'] = h.get('sg')
        if e.get('yds') is None:
            e['yds'] = h.get('yds')
    return [dict(holes[k], h=k) for k in sorted(holes)]


def nine(label, rows, show_sg):
    """One half of a scorecard: holes across, yards / par / score / putts / SG down."""
    dash = chr(8211)
    cells = lambda key, fmt=str: ''.join(
        f'<td>{fmt(r[key]) if r.get(key) is not None else dash}</td>' for r in rows)
    tot = lambda key: sum(r[key] for r in rows if r.get(key) is not None)
    head = ''.join(f'<th>{r["h"]}</th>' for r in rows)
    out = [f'<tr class="r-hole"><th class="rl">{label}</th>{head}'
           f'<th class="tot">{"Out" if label == "Front" else "In"}</th></tr>']
    if any(r.get('yds') is not None for r in rows):
        out.append(f'<tr class="r-yds"><th class="rl">Yards</th>{cells("yds", lambda v: f"{v:,}")}'
                   f'<td class="tot">{tot("yds"):,}</td></tr>')
    out.append(f'<tr class="r-par"><th class="rl">Par</th>{cells("par")}'
               f'<td class="tot">{tot("par")}</td></tr>')
    score = ''.join(
        f'<td><span class="mk mk--{band_for(r["score"] - r["par"])}">{r["score"]}</span></td>'
        if r.get('score') is not None else f'<td>{dash}</td>' for r in rows)
    out.append(f'<tr class="r-score"><th class="rl">Score</th>{score}'
               f'<td class="tot">{tot("score")}</td></tr>')
    if any(r.get('putts') is not None for r in rows):
        out.append(f'<tr class="r-putts"><th class="rl">Putts</th>{cells("putts")}'
                   f'<td class="tot">{tot("putts")}</td></tr>')
    if show_sg:
        sgc = ''.join(f'<td>{sg(r["sg"]) if r.get("sg") is not None else dash}</td>' for r in rows)
        out.append(f'<tr class="r-sg"><th class="rl">SG</th>{sgc}'
                   f'<td class="tot">{sg(round(tot("sg"), 1))}</td></tr>')
    return f'    <div class="table-wrap"><table class="scard">{"".join(out)}</table></div>\n'


def tee_line(r, rows):
    """Which tees, how hard they rate, and the card's own totals. Each piece appears only
    when it exists: GHIN carries the tee and rating, the yardages come from the course card."""
    bits = []
    if r.get('tee'):
        bits.append(f'{r["tee"]} tees')
    if r.get('rating') and r.get('slope'):
        bits.append(f'course rating {r["rating"]} · slope {r["slope"]}')
    elif r.get('slope'):
        bits.append(f'slope {r["slope"]}')
    yds = sum(h['yds'] for h in rows if h.get('yds') is not None)
    if yds:
        bits.append(f'{yds:,} yards')
    par = sum(h['par'] for h in rows)
    if par:
        bits.append(f'par {par}')
    line = ' \u00b7 '.join(bits)
    return f'    <p class="scard-tees">{line}</p>\n' if bits else ''


def scorecard(rows, source, holes, sg_total=None):
    if not rows:
        return ''
    show_sg = any(r.get('sg') is not None for r in rows)
    front = [r for r in rows if r['h'] <= 9]
    back = [r for r in rows if r['h'] > 9]
    html = (nine('Front', front, show_sg) if front else '') + (nine('Back', back, show_sg) if back else '')
    total = sum(r['score'] for r in rows if r.get('score') is not None)
    putts = [r['putts'] for r in rows if r.get('putts') is not None]
    bits = [f'Round of {total}']
    if putts:
        bits.append(f'{sum(putts)} putts')
    if show_sg:
        # The round's own total when it is known, so the card and the table below say the same
        # number: summing 18 rounded holes gave −9.9 where the table's four categories gave −10.0.
        total_sg = sg_total if sg_total is not None else sum(r['sg'] for r in rows if r.get('sg') is not None)
        bits.append(f'{sg(round(total_sg, 1))} strokes gained')
    line = ' \u00b7 '.join(bits)
    short = (f' Only {len(rows)} of the {holes} holes have shot data, so this card is '
             'the part that was recorded.') if holes and len(rows) < holes else ''
    return html + f'    <p class="scard-note">{line}. {source}{short}</p>\n'


def page_rounds(stats, g):
    idx = num(g['revisions'][-1]['index'])
    sensor = {r['date']: r for r in stats['rounds']}
    items = []
    for r in (g.get('recent_rounds') or []):
        if not r.get('score'):
            continue
        d = date.fromisoformat(r['date']).strftime('%b %d, %Y')
        diff = r.get('differential')
        dcls = 'pos' if diff is not None and diff <= idx else 'warn'
        dtxt = f'<span class="df {dcls}">{diff:.1f}</span>' if diff is not None else '<span class="df">\u2013</span>'
        tracked = sensor.get(r['date'])
        name = r.get('course') or '\u2013'
        tag = '<small>shots tracked</small>' if tracked else ''
        # A row with nothing to open should say why rather than ignoring the click. `raw` is the
        # sum of GHIN's hole scores, so its absence is the one case where no card can ever exist.
        if not tracked and not r.get('card') and not r.get('raw'):
            tag = '<small class="muted-tag">posted as a total, no hole detail</small>'
        head = (f'<span class="c"><b>{name}</b><small>{d} \u00b7 {r["holes"]} holes</small>{tag}</span>'
                f'<span class="sc num num--md">{r["score"]}</span>{dtxt}')
        rows = merge_card(r.get('card'), (tracked or {}).get('card'))
        if not rows:
            items.append(f'<li class="rnd rnd--flat">{head}<span class="chev chev--none"></span></li>')
            continue
        source = ('Par and score from my GHIN card; strokes gained from the shot data.'
                  if r.get('card') and tracked else 'From my GHIN card, hole by hole.'
                  if r.get('card') else 'From the shot data, hole by hole.')
        items.append(f'<li><details class="rnd"><summary>{head}<span class="chev"></span></summary>'
                     f'<div class="scard-body">\n{tee_line(r, rows)}'
                     f'{scorecard(rows, source, r["holes"], sum(tracked["sg"].values()) if tracked else None)}'
                     '    </div></details></li>')
    ghin_table = card('Latest posted rounds (GHIN)',
                      f'    <ul class="rnds">{"".join(items)}</ul>\n'
                      '    <p class="vs-note">Open a round for the scorecard. Header numbers are GHIN adjusted score '
                      'and Score Differential; colors compare the differential with my current index. '
                      'Rounds without Arccos shot data count for scoring and handicap, '
                      'but not for the strokes-gained pages.</p>',
                      explain=('adjusted', 'differential', 'index'))
    rows = []
    for r in stats['rounds']:
        tot = sum(r['sg'].values())
        d = date.fromisoformat(r['date']).strftime('%b %d, %Y')
        cells = ''.join(f'<td>{sg(r["sg"].get(k, 0))}</td>' for k, _, _ in CATS)
        rows.append(f'<tr><td>{d}</td><td>{r["course"]}</td><td class="num num--md">{r["score"]}{"" if r["holes"] == 18 else " (9)"}</td>'
                    f'<td>{over_par(r["score"] - r["par"])}</td>{cells}<td>{sg(tot)}</td></tr>')
    table = card('Every Arccos-tracked round',
                 '    <div class="table-wrap"><table class="gtable"><thead><tr><th>Date</th><th>Course</th><th>Score</th>'
                 '<th>To par</th><th>Tee</th><th>App</th><th>Short</th><th>Putt</th><th>Total SG</th></tr></thead><tbody>'
                 + ''.join(rows) + '</tbody></table></div>'
                 '<p class="vs-note">Raw scores and actual-round strokes gained; a nine-hole row is not scaled to 18. '
                 'To par: positive is over par. Strokes gained: negative is worse than the model.</p>')
    bypar = ''.join(drow(f'Par {p}s', rbar(abs(v) / 2), '', over_par(v))
                    for p, v in stats['scoring']['by_par'].items())
    bylen = ''.join(drow(b, rbar(abs(v) / 2), '', over_par(v))
                    for b, v in sorted(stats['scoring']['par4_by_length'].items()))
    # Labelled with its sample: the overview's by-par card is GHIN's 21 rounds, this one Arccos's.
    bypar_title = 'Average over par, by hole \u00b7 %d Arccos rounds' % stats['rounds_n']
    small = pair(card(bypar_title, f'    <ul class="drows">{bypar}</ul>'),
                 card('Par 4s by length (yd)', f'    <ul class="drows">{bylen}</ul>'))
    r18 = [r for r in (g.get('recent_rounds') or []) if r.get('holes') == 18 and r.get('score')]
    best = g.get('best_differential')
    tiles = [kpi('Posted, 12 months', g.get('rounds_last_12_months', '\u2013'), '18-hole rounds on GHIN')]
    if r18:
        tiles.append(kpi('Average score', f'{sum(r["score"] for r in r18) / len(r18):.1f}',
                         f'adjusted \u00b7 last {len(r18)} 18-hole posts'))
    if best is not None:
        minus = '\u2212' if best < 0 else ''   # 3.9: no backslash inside an f-string {}
        tiles.append(kpi('Best differential', f'{minus}{abs(best):.1f}', 'my best round on record'))
    raw18 = [r['score'] for r in stats['rounds'] if r['holes'] == 18]
    tiles.append(kpi('Shot-tracked rounds', stats['rounds_n'],
                     f'raw {min(raw18)} to {max(raw18)} on 18s' if raw18 else f'{stats["holes"]} holes'))
    return dash(kpi_row(tiles, 'Rounds numbers') + ghin_table + table + small)


def trackman_data(include_history=False):
    """data/trackman.json, written by Archibald's trackman skill from TPS exports.
    Absent or empty until the first session lands, which is the normal state."""
    path = os.path.join(ROOT, 'data', 'trackman.json')
    if not os.path.exists(path):
        return None
    try:
        with open(path, encoding='utf-8') as source:
            tm = json.load(source)
    except (OSError, ValueError):
        return None
    return tm if tm.get('clubs') or (include_history and tm.get('session_stats')) else None


def tour_data():
    """data/tour.json: PGA and LPGA averages per club, from TrackMan's own figures."""
    path = os.path.join(ROOT, 'data', 'tour.json')
    if not os.path.exists(path):
        return None
    try:
        d = json.load(open(path, encoding='utf-8'))
    except (OSError, ValueError):
        return None
    return d if d.get('metrics') else None


def tour_mark(metric, club, tour='pga'):
    """One tour average, or None where they do not publish that club. Wedges past the
    pitching wedge have no tour number, so nothing is shown rather than invented."""
    d = tour_data()
    if not d:
        return None
    m = ((d['metrics'].get(metric) or {}).get(tour) or {})
    v = (m.get('clubs') or {}).get(club)
    return None if v is None else (v, m.get('unit') or '')


def clubs_data():
    """data/clubs.json: the bag as built. Absent means the card does not render."""
    path = os.path.join(ROOT, 'data', 'clubs.json')
    if not os.path.exists(path):
        return None
    try:
        d = json.load(open(path, encoding='utf-8'))
    except (OSError, ValueError):
        return None
    return d if d.get('clubs') else None


def bag_card(fold=False):
    """What is in the bag, as built. fold=True closes it at the foot of the TrackMan page. Every column that is blank for every club is dropped,
    so the table fills out as the specs arrive rather than showing a grid of dashes."""
    d = clubs_data()
    if not d:
        return ''
    clubs = d['clubs']
    cols = [('club', 'Club'), ('model', 'Model'), ('loft', 'Loft'), ('grind', 'Grind'),
            ('shaft', 'Shaft'), ('flex', 'Flex'), ('length', 'Length'), ('lie', 'Lie'),
            ('grip', 'Grip'), ('swingweight', 'Swing wt')]
    used = [(k, label) for k, label in cols if any(str(c.get(k) or '').strip() for c in clubs)]
    head = ''.join('<th>%s</th>' % label for _, label in used)
    # Clubs built identically in every column (the 4-iron to pitching wedge) share one row,
    # named for the first and last, so the table shows each build once.
    spec = lambda c: tuple(str(c.get(k) or '').strip() for k, _ in used if k != 'club') + (c.get('make'),)
    runs = []
    for c in clubs:
        if runs and spec(runs[-1][-1]) == spec(c):
            runs[-1].append(c)
        else:
            runs.append([c])
    rows = ''
    for run in runs:
        c = run[0]
        cells = ''
        for k, _ in used:
            v = str(c.get(k) or '').strip()
            if k == 'club':
                v = v if len(run) == 1 else '%s to %s' % (v, str(run[-1]['club']).lower())
                if c.get('make') and str(c.get('make')).strip():
                    v = '%s <small>%s</small>' % (v, c['make'])
            cells += '<td>%s</td>' % (v or '\u2013')
        rows += '<tr>%s</tr>' % cells
    blank = lambda c, k: not str(c.get(k) or '').strip()
    absent = [c['club'] for c in clubs if blank(c, 'model')]
    partial = [c['club'] for c in clubs if not blank(c, 'model') and blank(c, 'shaft')]
    notes = ''.join('<li>%s</li>' % n for n in (d.get('build_notes') or []))
    inner = ('    <div class="table-wrap"><table class="gtable bag"><thead><tr>%s</tr></thead>'
             '<tbody>%s</tbody></table></div>\n' % (head, rows))
    if notes:
        inner += '    <p class="lbl" style="margin-top:1.2rem">How it was built</p>\n' \
                 '    <ul class="buildnotes">%s</ul>\n' % notes
    src = d.get('source') or ''
    if absent:
        src += ' Still to add: %s.' % ', '.join(absent)
    if partial:
        src += ' Build details still missing for the %s.' % ', '.join(c.lower() for c in partial)
    if d.get('ball'):
        src = 'Ball: %s. %s' % (d['ball'], src)
    inner += '    <p class="vs-note" style="text-align:left">%s</p>' % src.strip()
    if d.get('fitting_note'):
        inner += '\n    <p class="vs-note" style="text-align:left">%s</p>' % d['fitting_note']
    if fold:
        return fold_section('What is in the bag', '%d clubs, as built' % len(clubs),
                            inner + '\n    ' + glossary('swingweight', 'lie'))
    return card('What is in the bag', inner, explain=('swingweight', 'lie'))


SAMPLE_GAPPING = [('Dr', 282, 9), ('3w', 258, 8), ('2i', 240, 8), ('4i', 222, 7),
                  ('5i', 212, 6), ('6i', 200, 6), ('7i', 188, 5), ('8i', 176, 5),
                  ('9i', 164, 5), ('Pw', 150, 4), ('50°', 136, 4), ('54°', 120, 4), ('58°', 105, 4)]
SAMPLE_DISPERSION = [('Dr', 24, 'right'), ('3w', 19, 'right'), ('5i', 13, 'straight'),
                     ('7i', 9, 'straight'), ('Pw', 6, 'left'), ('58°', 4, 'straight')]


CORRIDOR_HALF = 18     # the practice corridor is 36 yd wide, 18 either side of the line
CORRIDOR_TARGET = 65   # % of drives inside it


def fold_section(title, sub, inner):
    """A section closed by default, its title and a one-line summary of what is inside."""
    return (f'<section class="fold-row">\n  <details class="gfold"><summary><h2 class="gsect">{title}</h2>'
            f'<small>{sub}</small></summary>\n  <div class="gcard">\n{inner}\n  </div>\n  </details>\n</section>\n')


def glossary(*keys, extra=()):
    """Definitions written out once each, for a fold. `extra` adds (title, text) pairs that are
    not in EXPLAIN, such as a goal's own notes."""
    items = [(EXPLAIN[k][0], EXPLAIN[k][1]) for k in keys] + list(extra)
    return ('<div class="tm-gloss">%s</div>'
            % ''.join(f'<p><b>{t}.</b> {x}</p>' for t, x in items))


def terms_fold(extra=()):
    """The page's one definitions fold: every term it used, once. Empties PAGE_TERMS."""
    keys = list(PAGE_TERMS)
    PAGE_TERMS.clear()
    if not keys and not extra:
        return ''
    labels = [EX_LABEL.get(k) or EXPLAIN[k][0].split(',')[0] for k in keys] + [t for t, _ in extra]
    sub = ' \u00b7 '.join(labels) if len(labels) <= 6 else '%d terms, from %s to %s' % (
        len(labels), labels[0], labels[-1])
    return fold_section('How these numbers work', sub, glossary(*keys, extra=extra))


def tm_figures(tm, clubs_by):
    """The four headline numbers. Driver figures read the last 20 drives, as Road to 315 does,
    falling back to the measuring day when there are too few."""
    form = golf_story.driver_form(tm)
    dr = clubs_by.get('Dr') or {}
    d = form or dr
    basis = ('last %d drives' % form['n']) if form else 'measuring day'
    goal = next((x for x in golf_goals.load_goals(ROOT) if x.get('club') == 'Dr' and x.get('target')), None)
    figs = []
    if d.get('carry'):
        pga = tour_mark('Carry', 'Dr')
        bits = [basis] + (['PGA %g' % pga[0]] if pga else []) + (['goal %s' % goal['target']] if goal else [])
        figs.append(('Driver carry', '%.0f yd' % d['carry'], bits, False))
    if d.get('ball_speed'):
        bs = tour_mark('Ball Speed', 'Dr')
        bits = (['PGA %g' % bs[0]] if bs else []) + (['smash %s' % d['smash']] if d.get('smash') else [])
        figs.append(('Driver ball speed', '%g mph' % d['ball_speed'], bits, False))
    if d.get('corridor_pct') is not None:
        pct = d['corridor_pct']
        figs.append(('Drives inside the corridor', '%d%%' % pct,
                     [basis, 'target %d%%' % CORRIDOR_TARGET], pct < CORRIDOR_TARGET))
    if tm.get('balls_30d') is not None:
        drill, _ = golf_story.drill_balls(tm)
        n = tm.get('sessions_30d') or 0
        bits = ['%d session%s' % (n, '' if n == 1 else 's')] + (['%d drill' % drill] if drill else [])
        figs.append(('Last 30 days', '{:,} balls'.format(tm['balls_30d']), bits, False))
    if not figs:
        return ''
    return kpi_row([kpi(lbl, val, ' \u00b7 '.join(bits), flag=flag) for lbl, val, bits, flag in figs],
                   'TrackMan numbers')


def moved_notes(tm):
    """Why a number moved, from trackman.json's `explain`. Jack, 2026-11-02: "this type of
    explanation is what i want to see more of on my site". What the ball did, beside the day it
    is compared with; never how to swing. The sentence stays visible; the numbers sit under it."""
    why = tm.get('explain') or {}
    found = ([why['driver']] if why.get('driver') else []) + list(why.get('clubs') or [])
    def show(v, unit):
        # Degrees to a tenth, everything else whole: 293 yd, 171 mph, 2,596 rpm, 11.6°.
        return ('%.1f°' % v) if unit == '°' else '{:,.0f} {}'.format(v, escape(unit))
    out = ''
    for e in found:
        then = escape(e.get('then_label', '')).replace('your ', '')
        then = then[:1].upper() + then[1:]
        rows = ''.join('<tr><td>%s</td><td class="num">%s</td><td class="num">%s</td></tr>'
                       % (escape(r['label']), show(r['then'], r['unit']), show(r['now'], r['unit']))
                       for r in e.get('rows') or [])
        when = escape(e.get('now_label', ''))
        out += ('<details class="tm-moved" open><summary><span class="tm-pill">Moved</span>'
                '<span class="tm-moved__text"><b>%s%s.</b> %s</span></summary>\n'
                '  <div class="tm-moved__body"><div class="table-wrap"><table class="gtable tm-cmp"><thead><tr><th></th>'
                '<th>%s</th><th>%s</th></tr></thead><tbody>%s</tbody></table></div>\n'
                '  <p class="vs-note">%sCarry comes from ball speed, launch and spin. '
                'This says what the ball did, not how to swing.</p></div></details>\n'
                % (escape(e['club']), (', ' + when) if when else '', escape(e['sentence']), then, when, rows,
                   (escape(e['short']) + ' ') if e.get('short') else ''))
    return out


def _driver_leak(stats):
    """The on-course leak the driver corridor answers, and whether it is the biggest one."""
    for i, leak in enumerate(((stats or {}).get('leaks') or [])[:3]):
        name = leak['name'].lower()
        if 'penalt' in name or 'driv' in name or 'tee' in name:
            return leak, i == 0
    return None, False


def latest_session(stats, days, plans):
    """The newest practice night: each check and whether it was met, the plan it answered, why
    the corridor matters on the course, and what is planned next."""
    ran = [d for d in days if d['ran']]
    if not ran:
        return ''
    last = ran[0]
    checks = ''
    for line in last['lines']:
        res = 'Met' if line.endswith('. Met.') else 'Not met' if line.endswith('. Not met.') else ''
        text = line[:-len(' %s.' % res)] if res else line
        what, _, rest = text.partition(': ')
        body = f'<b>{escape(what)}</b> {escape(rest)}' if rest else escape(text)
        cls = {'Met': 'tm-met', 'Not met': 'tm-unmet'}.get(res, 'tm-info')
        checks += (f'<li class="{cls}"><span class="tm-dot" aria-hidden="true"></span><span>{body}</span>'
                   f'<span class="tm-res">{res}</span></li>')
    inner = (f'    <div class="tm-latest__head"><div><b>{last["kind"]}</b><small>{last["sub"]}</small></div>'
             f'<span class="tm-score">{last["status"]}</span></div>\n')
    if checks:
        inner += f'    <ul class="tm-checks">{checks}</ul>\n'
    leak, top = _driver_leak(stats)
    if leak and any(l.startswith('Driver corridor') for l in last['lines']):
        inner += ('    <p class="tm-why">The corridor matters because %s cost <b>%.1f strokes a round</b> on '
                  'the course%s.</p>\n' % (escape(leak['name'].lower()), abs(leak['per_round']),
                                           ', my biggest leak' if top else ''))
    nxt = plans[0] if plans and str(plans[0]['date']) > last['day'] else None
    if nxt:
        when = date.fromisoformat(str(nxt['date']))
        where = f' at {nxt["location"]}' if nxt.get('location') else ''
        if when >= date.today():
            inner += (f'    <p class="tm-next">Next: {nxt["type"].title()} session '
                      f'{when.strftime("%A, %b %-d")}{where}.</p>\n')
        else:
            inner += f'    <p class="tm-next">Planned for {when.strftime("%b %-d")}{where}. No session recorded.</p>\n'
    if last['plan']:
        inner += ('    <div class="ex-row"><details class="ex"><summary>The plan for this session</summary>'
                  f'<div>{plan_list(last["plan"])}</div></details></div>\n')
    return card('Latest session', inner, cls='tm-latest')


def club_table(tm):
    """Carry, gapping and left-right spread for every club in one table: the Gapping, Dispersion
    and Wedge carries cards listed the same 13 clubs three times (Jack, 2026-11-06)."""
    measured = {c['club'] for c in tm['clubs']}
    real = [c for c in tm['clubs'] if c.get('carry')]
    # Clubs not yet measured keep their labeled sample values. They are presentation-only:
    # never added to the ledger or to practice grades, and a measured club never borrows one.
    side_sample = {club: (spread, bias) for club, spread, bias in SAMPLE_DISPERSION}
    rows_src = [dict(c) for c in real]
    rows_src += [{'club': club, 'carry': carry, 'carry_spread': spread, 'sample': True,
                  'side_spread': side_sample.get(club, (None,))[0],
                  'side_bias': side_sample.get(club, (None, None))[1]}
                 for club, carry, spread in SAMPLE_GAPPING if club not in measured]
    order = {club: i for i, (club, _, _) in enumerate(SAMPLE_GAPPING)}
    rows_src.sort(key=lambda c: (order.get(c['club'], 99), -c['carry']))
    marks = [tour_mark('Carry', c['club']) for c in rows_src]
    longest = max([c['carry'] for c in rows_src] + [m[0] for m in marks if m] or [1])
    dash = '–'
    rows = more = ''
    for i, (c, pga) in enumerate(zip(rows_src, marks)):
        nxt = rows_src[i + 1] if i + 1 < len(rows_src) else None
        gap = round(c['carry'] - nxt['carry']) if nxt else None
        tick = min(pga[0] / longest, 1.0) * 100 if pga else None
        name = golf_story.club_name(c['club'])
        if c.get('sample'):
            name += ' <small>sample</small>'
        elif c.get('thin'):
            name += ' <small>too few to read</small>'
        side = c.get('side_spread')
        bias = c.get('side_bias')
        # The table shows what picks a club: carry, total, gap to the next one. Tour carry and the
        # spreads open on tap underneath (Jack, 2026-11-09: "shrink the club table to the most
        # important columns ... and put the rest behind a tap").
        tr = '<tr%s>' % (' class="tm-sample"' if c.get('sample') else '')
        rows += ('%s<td>%s</td><td class="tm-barcol">%s</td><td class="r num">%s</td><td class="r">%s</td>'
                 '<td class="r">%s</td></tr>'
                 % (tr, name, rbar(c['carry'] / longest, 'neu', tick), c['carry'],
                    c['total'] if c.get('total') else dash, gap if gap is not None else dash))
        more += ('%s<td>%s</td><td class="r">%s</td><td class="r">%s</td><td class="r%s">%s</td><td>%s</td></tr>'
                 % (tr, name, pga[0] if pga else dash,
                    c['carry_spread'] if c.get('carry_spread') is not None else dash,
                    ' tm-flag' if side is not None and side > CORRIDOR_HALF else '',
                    side if side is not None else dash,
                    bias if bias in ('left', 'right') else dash))
    table = ('    <div class="table-wrap"><table class="gtable tm-clubs"><thead><tr><th>Club</th>'
             '<th class="tm-barcol">Carry</th><th class="r">Carry</th><th class="r">Total</th>'
             '<th class="r">Gap to next</th></tr></thead><tbody>%s</tbody></table></div>\n' % rows)
    table += ('    <details class="tm-more"><summary>Spread and tour comparison</summary>\n'
              '    <div class="table-wrap"><table class="gtable tm-clubs tm-clubs--more"><thead><tr><th>Club</th>'
              '<th class="r">PGA carry</th><th class="r">Carry ±</th><th class="r">Left/right ±</th>'
              '<th>Miss</th></tr></thead><tbody>%s</tbody></table></div>\n'
              '    <p class="vs-note tm-note">PGA carry is the Tour average, published only through pitching '
              'wedge. Gold: wider than the ±%d yd practice corridor.</p></details>\n' % (more, CORRIDOR_HALF))
    lasts = sorted({str(c['last']) for c in real if c.get('last')})
    shots = sorted({c['n'] for c in real if c.get('n')})
    note = ['Yards. Median of each club’s latest swings on measuring days'
            + (' (%s)' % golf_story.and_join(golf_story.day(x) for x in lasts) if lasts else '')
            + (', %d shots per club' % shots[0] if len(shots) == 1 else
               ', %d to %d shots per club' % (shots[0], shots[-1]) if shots else '') + '.',
            'Total adds TrackMan\u2019s estimate of roll on its default fairway; on the course roll depends on '
            'how firm the ground is.',
            'The tick on each bar is the PGA Tour average carry, published only through pitching wedge.',
            golf_story.gap_line(real)]
    if tm.get('wedges') and not any(w.get('inferred') for w in tm['wedges']):
        note.append('Half- and three-quarter wedge distances are not measured yet.')
    u = tm.get('units') or {}
    if (u.get('dist'), u.get('speed')) != ('yd', 'mph'):
        note.append('Distances read as %s and speeds as %s.' % (u.get('dist', 'unknown'), u.get('speed', 'unknown')))
    note.append('Club summaries use the last %d days. Clubs under 8 shots are marked and never set a '
                'practice plan.' % tm.get('window_days', 180))
    probs = tm.get('problems') or []
    if probs:
        note.append('Flagged on import: ' + '; '.join(probs[:3]) + '.')
    samples = [club for club, _, _ in SAMPLE_GAPPING if club not in measured]
    chip = ('<p><span class="sample-chip">Real measurements for %d clubs. Not hit yet, so still showing '
            'sample numbers: %s.</span></p>\n' % (len(measured), ', '.join(samples))) if samples else ''
    return card('By club', chip + table + '    <p class="vs-note tm-note">%s</p>' % ' '.join(n for n in note if n))


def wedge_fold(tm):
    """The inferred half / three-quarter / full matrix, when the importer could read one."""
    wedges = tm.get('wedges') or []
    if not any(w.get('inferred') for w in wedges):
        return ''
    rows = ''.join('<tr><td>%s</td><td>%s</td><td>%s</td><td class="num num--md">%s</td></tr>'
                   % (w['club'], w.get('half', '—'), w.get('three_q', '—'), w.get('full', '—'))
                   for w in wedges)
    inner = ('    <div class="table-wrap"><table class="gtable"><thead><tr><th>Club</th><th>1/2</th><th>3/4</th>'
             '<th>Full</th></tr></thead><tbody>%s</tbody></table></div>\n    <p class="vs-note">Carries in yards. '
             'Swing lengths inferred from carry clusters: the export records no swing length, so this is a '
             'reading of the numbers.</p>' % rows)
    return fold_section('Wedge swing lengths', '%d wedges, inferred' % len(wedges), inner)


def page_trackman_real(tm, stats):
    """The TrackMan tab on real measurements: four numbers, what moved, the latest session, one
    table by club, and everything else folded. Jack, 2026-11-06: the old tab was "busy and not
    ergonomic"; the driver appeared seven times and carry was defined three times."""
    clubs_by = {c['club']: c for c in tm['clubs']}
    plans = plans_data()
    days = session_days(plans, limit=7)
    ran = [d for d in days if d['ran']]
    older = [d for d in days if d is not (ran[0] if ran else None)]
    moved = moved_notes(tm)
    out = dash(tm_figures(tm, clubs_by)
               + pair(f'<section class="tm-moved-col"><h2 class="gsect">What moved</h2>{moved}</section>' if moved else '', latest_session(stats, days, plans))
               + club_table(tm))
    if older:
        balls = sum(x.get('balls') or 0 for d in older for x in d['ran'])
        sub = '%d earlier day%s' % (len(older), '' if len(older) == 1 else 's') + (
            ' · {:,} balls'.format(balls) if balls else '')
        out += fold_section('Session history', sub, '    <ul class="rounds-list" style="margin-top:0">%s</ul>'
                            % ''.join(session_row(d) for d in older))
    out += wedge_fold(tm)
    out += bag_card(fold=True)
    for k in ['carry', 'gapping', 'spread', 'corridor', 'smash', 'tour', 'practicegrade', 'plans'] + (
            ['swinglen'] if any(w.get('inferred') for w in tm.get('wedges') or []) else []):
        ex(k)
    return out


def page_practice(stats, g):
    """The TrackMan tab. Real measurements once data/trackman.json exists; until
    then SAMPLE numbers, clearly flagged on the page."""
    tm = trackman_data()
    if tm:
        return page_trackman_real(tm, stats)
    gap = SAMPLE_GAPPING
    # The carries here are sample numbers, but the PGA marks beside them are real, so the
    # preview shows the same comparison the live page will.
    def sample_gap(c, v, sp):
        pga = tour_mark('Carry', c)
        tick = min(pga[0] / 300, 1.0) * 100 if pga else None
        note = '\u00b1%s yd' % sp + (' \u00b7 PGA %s' % pga[0] if pga else '')
        return drow(c, rbar(v / 300, 'neu', tick), note, str(v))

    gap_rows = ''.join(sample_gap(c, v, sp) for c, v, sp in gap)
    disp = SAMPLE_DISPERSION
    disp_rows = ''.join(drow(c, rbar(v / 30, '' if v > 15 else 'ok'), f'misses {t}', f'\u00b1{v}')
                        for c, v, t in disp)
    wedge = ('    <div class="table-wrap"><table class="gtable"><thead><tr><th>Club</th><th>1/2</th><th>3/4</th><th>Full</th></tr></thead><tbody>'
             '<tr><td>Pw</td><td>96</td><td>124</td><td class="num num--md">150</td></tr>'
             '<tr><td>50\u00b0</td><td>88</td><td>114</td><td class="num num--md">136</td></tr>'
             '<tr><td>54\u00b0</td><td>76</td><td>101</td><td class="num num--md">120</td></tr>'
             '<tr><td>58\u00b0</td><td>62</td><td>88</td><td class="num num--md">105</td></tr>'
             '</tbody></table></div>\n    <p class="vs-note">Carries in yards; the matrix my 75\u2013125 yd approach bucket trains against</p>')
    sessions = [('Nov 12', 'Wedge block', '84 balls'), ('Nov 8', 'Driver corridor', '52 balls'),
                ('Nov 5', 'Gapping check', '96 balls'), ('Nov 2', 'Wedge block', '74 balls')]
    sess_rows = ''.join(f'<li><span class="course"><b>{t}</b><small>{d} \u00b7 {b}</small></span>'
                        f'<span class="score"><span class="num num--md">\u2192</span></span></li>'
                        for d, t, b in sessions)
    loop = ('    <ul class="leaks">'
            '<li><span class="leak__rank">1</span><div><p class="leak__name">Driving penalties \u2194 driver corridor</p>'
            '<p class="leak__gain">On-course leak: 2.4 strokes a round. Practice target: two-thirds of drives inside \u00b118 yd.</p>'
            + rbar(0.75) + '<p class="leak__basis">Currently \u00b124 yd \u00b7 sample</p></div></li>'
            '<li><span class="leak__rank">2</span><div><p class="leak__name">Short game \u2194 wedge matrix</p>'
            '<p class="leak__gain">On-course leak: 3.2 strokes inside 50 yd. Practice target: half-swing carries within \u00b14 yd.</p>'
            + rbar(0.55) + '<p class="leak__basis">Currently \u00b16 yd \u00b7 sample</p></div></li></ul>')
    tour_strip = ''
    bs, sm = tour_mark('Ball Speed', 'Dr'), tour_mark('Smash Factor', 'Dr')
    if bs and sm:
        tour_strip = ('\n    <p class="vs-note" style="text-align:left">PGA average driver '
                      'ball speed %g mph, smash %g</p>' % (bs[0], sm[0]))
    left = (card('', statpair('Sessions, 30 days', '6', 'Balls hit', '412')
                 + '\n    ' + statpair('Driver ball speed', '167 mph', 'Smash factor', '1.48').replace('statpair', 'statpair" style="margin-top:1rem')
                 + tour_strip,
                 explain=('smash', 'preview'))
            + card('Session log', f'    <ul class="rounds-list" style="margin-top:0">{sess_rows}</ul>'
                   '\n    <p class="vs-note">Each session will open its own page, like a round</p>')
            + card('Practice against play', loop, explain=('practicegrade',)))
    mid = card('Gapping: carry per club', f'    <ul class="drows">{gap_rows}</ul>'
               '\n    <p class="vs-note">Median carry \u00b7 spread across recorded swings '
               '\u00b7 \u258f marks the PGA average</p>',
               explain=('gapping', 'carry', 'tour'))
    right = (card('Dispersion: left-right spread', f'    <ul class="drows">{disp_rows}</ul>'
                  '\n    <p class="vs-note">Clubs open their own pages: every swing, drawn out</p>',
                  explain=('corridor', 'spread'))
             + card('Wedge matrix', wedge, explain=('swinglen',)))
    chip = '<p><span class="sample-chip">Preview \u00b7 sample numbers until my first TrackMan session lands</span></p>'
    return (plans_cards() + chip
            + f'<div class="ggrid3"><div class="gcol">{left}</div><div class="gcol">{mid}</div>'
              f'<div class="gcol">{right}</div></div>'
            + bag_card())


def plans_data():
    """data/golf-plans.json, newest first (Archibald's practice-plan skill). [] when absent."""
    path = os.path.join(ROOT, 'data', 'golf-plans.json')
    if not os.path.exists(path):
        return []
    return json.load(open(path, encoding='utf-8')) or []


def session_days(plans, limit=6):
    """One entry per practice day, newest first: the plan it answered, every session that night
    added together, and how each was graded.

    Status is derived from the TrackMan sessions, not read from the plan file: the file says
    "planned" forever because nothing writes back to it, and a plan that was hit the same evening
    showed as planned all night (2026-10-30). A Plan log and a Session log listed the same nights
    twice, and the plan row matched only one of two sessions: Nov 2 read 41 balls when he hit 77.
    """
    tm = trackman_data(include_history=True) or {}
    nights = {}
    for s in tm.get('sessions') or []:
        g = s.get('grade') if isinstance(s.get('grade'), dict) else {}
        nights.setdefault(str(g.get('plan_date') or s.get('date')), []).append(s)
    dot = ' \u00b7 '
    by_plan = {str(p['date']): p for p in reversed(plans)}  # the newest plan for a date wins
    days = sorted(set(nights) | set(sorted(by_plan, reverse=True)[:limit]), reverse=True)[:limit]
    out = []
    for day_ in days:
        p, ran = by_plan.get(day_), nights.get(day_, [])
        labels = ' + '.join(escape(str(x.get('label') or 'Session')) for x in ran)
        kind = (p['type'].title() + (dot + 'benchmark' if p.get('benchmark') else '')) if p else labels
        sub = [date.fromisoformat(day_).strftime('%b %-d')]
        if p and ran:
            sub.append(labels)
        lines = []
        if ran:
            balls = sum(x.get('balls') or 0 for x in ran)
            drill = sum(((x.get('drill') or {}).get('balls') or 0) for x in ran if isinstance(x.get('drill'), dict))
            sub.append(f'{balls} balls' + (f', {drill} of them drill' if drill else ''))
            tallies = list(dict.fromkeys(golf_story.grade_tally(x.get('grade')) for x in ran))
            if len(tallies) > 1 and 'not graded' in tallies:
                tallies.remove('not graded')  # the night was graded; its drill session alone was not
            status = dot.join(tallies)
            # What each check was and how it did, in words (2026-11-02: "missed all 2" said neither).
            every = list(dict.fromkeys(l for x in ran for l in golf_story.grade_lines(x.get('grade'))))
            lines = [l for l in every if not l.startswith('Nothing graded')] or every
        elif date.fromisoformat(day_) < date.today():
            status = 'no session'
        else:
            status = 'planned'
        out.append({'day': day_, 'kind': kind, 'sub': dot.join(sub), 'status': status,
                    'lines': lines, 'plan': p, 'ran': ran})
    return out


def session_row(d):
    checks = ''.join(f'<small class="gline">{escape(l)}</small>' for l in d['lines'])
    return (f'<li><span class="course"><b>{d["kind"]}</b><small>{d["sub"]}</small>{checks}</span>'
            f'<span class="score"><span class="n">{d["status"]}</span></span></li>')


def plan_list(p):
    rows = ''.join(f'<li><span class="balls">{b["balls"]}</span><span class="body"><b>{b["title"]}.</b> {b.get("detail", "")}'
                   + (f'<span class="tgt">Target: {b["target"]}</span>' if b.get('target') else '')
                   + '</span></li>' for b in p['blocks'])
    return f'<ul class="plan">{rows}</ul>' + (f'<p class="vs-note">{p["note"]}</p>' if p.get('note') else '')


def plans_cards():
    """The saved plan beside the session log. Used by the sample preview only; the TrackMan page
    on real data shows the latest session instead (Jack, 2026-11-06)."""
    plans = plans_data()
    if not plans:
        return ''
    cur = plans[0]
    d = date.fromisoformat(cur['date']).strftime('%A, %b %-d')
    where = f' at {cur["location"]}' if cur.get('location') else ''
    bench = ' \u00b7 benchmark session' if cur.get('benchmark') else ''
    log = ''.join(session_row(x) for x in session_days(plans))
    current = card(f'Saved plan \u00b7 {d}',
                   f'    <p style="margin:0 0 0.8rem;font-size:0.92rem">{cur["type"].title()} session{where}{bench}. '
                   f'Original focus: {cur.get("focus", "")}.</p>\n'
                   f'<details><summary>Original plan and note</summary>    {plan_list(cur)}</details>')
    loglist = card('Sessions', f'    <ul class="rounds-list" style="margin-top:0">{log}</ul>',
                   explain=('plans', 'practicegrade'))
    return f'<div class="ggrid"><div class="gcol">{current}</div><div class="gcol">{loglist}</div></div>'



# ---------------------------------------------------------------------------
# the story page: what the numbers mean, what connects to what, what to do
# ---------------------------------------------------------------------------

def fold_card(section, inner):
    """A card closed by default: background a reader can open. The My game page ran to 2,300
    words with everything open (Jack, 2026-11-02)."""
    return (f'<section>\n  <details class="gfold"><summary><h2 class="gsect">{section}</h2></summary>\n'
            f'  <div class="gcard">\n{inner}\n  </div>\n  </details>\n</section>\n')


def para(text):
    return f'    <p class="story-p">{text}</p>\n'


def story_where(stats, g):
    idx = g['revisions'][-1]['index']
    r18 = [r for r in (g.get('recent_rounds') or []) if r.get('holes') == 18 and r.get('score')]
    avg = sum(r['score'] for r in r18) / len(r18) if r18 else None
    sc = stats['scoring']
    gap = abs(stats['sg']['total'])
    strip = kpi_row([kpi('Handicap Index', idx, 'official, from GHIN')]
                    + ([kpi('Average score', f'{avg:.1f}', f'adjusted \u00b7 last {len(r18)} 18-hole posts')] if avg else [])
                    + [kpi('Raw average', f'{sc["avg18"]:.1f}', 'complete 18s with every shot tracked'),
                       kpi('Strokes from scratch', f'{gap:.1f}', f'per 18 holes \u00b7 {stats["holes"]} tracked holes')],
                    'Where I stand')
    out = ''
    bits = [f'My index is {idx}']
    if avg:
        bits.append(f'my recent 18-hole GHIN adjusted scores average {avg:.1f}')
    bits.append(f'and the complete 18-hole rounds in my Arccos sample averaged '
                f'{sc["avg18"]:.1f} raw strokes. Separately, the model estimates {gap:.0f} strokes lost per 18 holes '
                f'across all {stats["holes"]} Arccos-tracked holes, including the nine-hole round')
    out += para('. '.join(bits[:1]) + ', ' + ', '.join(bits[1:]) + '.')
    out += para('Those three numbers disagree on purpose, and that is the first thing worth '
                'understanding about my own data.')
    out += '    ' + ex('index') + '\n'
    b = sc['bands']
    holes = sum(b.values()) or 1
    out += para(f'Hole by hole, those rounds were {b["birdie"]} birdies and {b["eagle"]} eagle, '
                f'{b["par"]} pars, {b["bogey"]} bogeys and <b>{b["double+"]} doubles or worse</b> '
                f'across {holes} holes. The doubles are {b["double+"] / holes:.0%} of my holes and they '
                'are where the round actually goes. Nothing on this page matters as much as how those '
                'holes start and end.')
    return dash(strip + pair(card('Where I stand', out), story_leaks(stats)))


def story_chain(stats, g):
    steps = [('Every shot', 'start and end position, recorded by Arccos'),
             ('Expected strokes', 'what a scratch player would need from each of those positions'),
             ('Strokes gained, per shot', 'the difference the shot made, against that standard'),
             ('Four categories', 'driving, approach, short game, putting: every shot lands in one'),
             ('The gap', f'{abs(stats["sg"]["total"]):.0f} strokes a round, which is the four added up'),
             ('Leaks', 'the distance buckets inside those categories that are actually losing strokes'),
             ('Practice', 'the sessions are built from the leak table, in order')]
    items = ''.join(f'<li><span class="step-n">{i}</span><div><b>{n}</b><span>{d}</span></div></li>'
                    for i, (n, d) in enumerate(steps, 1))
    out = para('The on-course analysis follows this chain. Each link is simple; the confusion comes '
               'from meeting them out of order.')
    out += f'    <ol class="chain">{items}</ol>\n'
    out += '    ' + ex('expected') + '\n    ' + ex('sg') + '\n    ' + ex('categories') + '\n'
    out += para('The handicap is a separate chain that runs alongside it, built from scores rather than '
                'shots. That is why rounds I played without Arccos still move my index but never '
                'appear on the strokes gained pages.')
    out += '    ' + ex('differential') + '\n    ' + ex('scratch') + '\n'
    return fold_card('Two records: shot analysis and handicap', out)


def story_parts(stats, g):
    sg_pr, ci = stats['sg']['per_round'], (stats['sg'].get('ci') or {})
    d, a, sh, p = stats['driving'], stats['approach'], stats['short'], stats['putting']
    gs = sh.get('updown_greenside') or sh['updown']
    pitch = sh.get('updown_pitch') or {}
    fw = d.get('fairways') or {}
    blocks = []

    def block(key, name, href, lead, extra=''):
        v = sg_pr[key]
        rng = ci.get(key)
        verdict = ('<span class="tag tag--real">range excludes zero</span>' if decisive(rng)
                   else '<span class="tag">not callable yet</span>')
        return (f'<div class="part"><div class="part-head"><h3><a href="{href}">{name}</a></h3>'
                f'<span class="num num--md">{sg(v)}</span></div>'
                f'<p class="part-rng">{rng_text(rng)} a round {verdict}</p>'
                f'<p class="story-p">{lead}</p>{extra}</div>')

    miss = a.get('miss_dir') or {}
    short_miss = miss.get('short', 0)
    miss_total = sum(miss.values()) or 1
    blocks.append(block(
        'driving', 'Driving', 'golf-driving.html',
        ((f'I hit {fw["hit"]} of {fw["of"]} fairways and my driver goes ' if fw.get('of')
          else 'My driver goes ')
         + f'{d["driver_median_yd"]} yards including roll. The sample also contains '
           f'{d["tee_penalties"]} penalty balls off the tee in {d["tee_shots"]} tee shots. '
           'Keeping more tee shots playable is a practical test; this does not diagnose the swing.'),
        '    ' + ex('penalty')))
    blocks.append(block(
        'approach', 'Approach', 'golf-approach.html',
        f'I hit {a["gir_pct"]}% of greens in regulation, and when I do '
        f'hit one I am {a["prox_gir_ft"]} feet away. {" ".join(golf_story.approach_band_beat(stats))} '
        f'By direction, {short_miss} of my {miss_total} classified misses are <b>short</b> '
        f'({short_miss / miss_total:.0%}).',
        '    ' + ex('gir') + '\n    ' + ex('prox') + '\n    ' + ex('dispersion')))
    short_lead = ('Missed greens create recovery work, but not every miss leaves a short chip or a chance '
                  'to save par. This sample separates the recorded greenside chances from longer pitches. ')
    if gs.get('of'):
        short_lead += (f'I convert {round(gs["made"] / gs["of"] * 100)}% of the ones inside 30 yards, '
                       f'{gs["made"]} of {gs["of"]}.')
        if pitch.get('of'):
            short_lead += f' From 30 to 50 yards I am {pitch["made"]} of {pitch["of"]}.'
    else:
        short_lead += 'No greenside chances have been recorded yet, so there is no conversion rate to show.'
    blocks.append(block('short', 'Short game', 'golf-short-game.html', short_lead, '    ' + ex('updown')))
    blocks.append(block(
        'putting', 'Putting', 'golf-putting.html',
        f'I take {p["putts_round"]:.0f} putts per 18 holes. That total depends on how many greens I hit '
        f'and where first putts start, as well as putting skill. My {p["three_putts"]} '
        f'three-putts followed first putts averaging {p["three_putt_first_ft"]} feet, against '
        f'{p["two_putt_first_ft"]} feet on the holes I two-putted.',
        '    ' + ex('threeputt')))
    out = para('Four parts, in the order the shots happen. Read the estimates alongside their ranges; '
               'even a range that excludes zero depends on the model and this small sample.')
    out += '    ' + ex('range') + '\n'
    out += f'    <div class="parts">{"".join(blocks)}</div>\n'
    return card('The four parts, and how they feed each other', out)


def story_leaks(stats):
    leaks = stats.get('leaks') or []
    if not leaks:
        return ''
    out = para('Narrowed from the four parts down to the buckets actually losing the strokes, in order, '
               'priced per round.')
    rows = ''.join(f'<li><span class="leak__rank">{i}</span><div><p class="leak__name">{l["name"]}</p>'
                   f'<p class="leak__gain">About <b>{abs(l["per_round"]):.1f} strokes a round</b>, '
                   f'{l["share"]}% of the three displayed estimates. {l["basis"]}.</p>'
                   + rbar(l['share'] / 100) + '</div></li>'
                   for i, l in enumerate(leaks, 1))
    out += f'    <ol class="leaks">{rows}</ol>\n'
    out += '    ' + ex('leak') + '\n    ' + ex('thin') + '\n    ' + ex('plans') + '\n'
    return card('Where the strokes actually go', out)


def story_plan(stats, g):
    d, a, sh = stats['driving'], stats['approach'], stats['short']
    gs = sh.get('updown_greenside') or sh['updown']
    miss = a.get('miss_dir') or {}
    goals = [
        ('Keep tee shots playable',
         f"The sample contains {d['tee_penalties']} tee penalty strokes in {d['tee_shots']} tee shots. "
         'Track penalty frequency alongside distance, and choose targets with room for the usual miss.'),
        ('Practise greenside finishes',
         f"From inside 30 yards, I finished in two strokes or fewer {gs['made']} times in {gs['of']} chances. "
         'Practise chips from different lies followed by the putt, and record the combined outcome.'),
        ('Test approach club selection',
         f"{miss.get('short', 0)} of {sum(miss.values())} classified approach misses finished short. "
         'Check measured carry, strike, wind and elevation before choosing more club. The pattern alone '
         'does not prove a club-selection habit or a swing fault.'),
    ]
    items = ''.join(f'<li><span class="step-n">{i}</span><div><b>{title}</b><span>{text}</span></div></li>'
                    for i, (title, text) in enumerate(goals, 1))
    return card('What I am testing next',
                para('These are practice hypotheses based on the current sample. They are not promises of '
                     'recoverable strokes; improvements can overlap, and the next rounds may change the priorities.')
                + f'<ol class="chain chain--goals">{items}</ol>'
                + para('Driver carry is a separate goal: <a href="golf-driving.html#road-to-315">Road to 315</a> '
                       'tracks launch-monitor carry, while this section tracks scoring on the course.'))


def story_limits(stats, g):
    q = stats.get('quality') or {}
    out = para(f'This is built on {stats["rounds_n"]} rounds and {stats["holes"]} holes. That is enough to '
               'be useful and not enough to be certain, and the honest version of this page says which is '
               'which.')
    limits = [
        ('A small and selected sample',
         'Only rounds recorded in Arccos can supply shot analysis. This sample may not represent my recent form '
         'or all the conditions I play in. An interval crossing zero means the result is inconclusive.'),
        ('Some lies are inferred',
         'Tee and putter positions are recognized. The first shot after a par-4/5 tee shot uses the fairway '
         'flag to infer fairway or rough; other non-putting lies are assumed fairway. Sand and recovery '
         'situations are not reliably distinguished, which can move strokes between categories.'),
        ('Distances answer different questions',
         'On-course driver distances include roll and omit penalty drives. TrackMan carry is distance to '
         'landing. Neither should be substituted for the other.'),
        ('First-putt data is limited',
         'Distance-band tables use first putts. Later-putt positions are not reliable enough to diagnose '
         'lag leaves, even though later strokes contribute to overall putting totals.'),
        ('The scratch model was calibrated on this sample',
         'Expected-strokes tables were assembled locally and tuned to match the Arccos category dashboard '
         'on the first five rounds. Matching those totals is not independent validation of each bucket, '
         'causal explanation or confidence interval.'),
    ]
    if q.get('excluded_rounds'):
        limits.append(('A round was thrown out',
                       f'{", ".join(q["excluded_rounds"])}: the shot data disagreed with the scorecard, '
                       'so it is excluded from every number here.'))
    out += '    <dl class="limits">' + ''.join(f'<dt>{t}</dt><dd>{b}</dd>' for t, b in limits) + '</dl>\n'
    out += para('When any of that changes, these pages change with it. They rebuild from the data every '
                'morning when the pipeline runs. Rebuilding does not make old rounds current; coaching and goals need review.')
    return fold_card('What this data cannot tell me', out)


def story_tour(stats, g):
    """How his game sits against the PGA Tour, where the numbers are comparable.

    Every figure on the left is his own, measured the same way the tour stat is
    where that is possible, and the ones that are not strictly comparable say so.
    """
    d = tour_data()
    tour = ((d or {}).get('on_course') or {})
    t = tour.get('stats') or {}
    if not t:
        return ''
    dr, ap, pt = stats['driving'], stats['approach'], stats['putting']
    fw = dr.get('fairways') or {}
    holes = [h for r in stats['rounds'] for h in (r.get('card') or [])]
    missed = [h for h in holes if not h.get('gir')]
    saved = [h for h in missed if h.get('score') is not None and h['score'] <= h['par']]
    r18 = [r for r in (g.get('recent_rounds') or []) if r.get('holes') == 18 and r.get('score')]
    avg = sum(r['score'] for r in r18) / len(r18) if r18 else None

    rows = []

    def row(label, mine, theirs, fmt='%s', note='', good=None):
        if mine is None or theirs is None:
            return
        gap = mine - theirs
        if good is None:
            good = abs(gap) < max(abs(theirs) * 0.02, 0.5)
        rows.append({'label': label, 'mine': fmt % mine, 'theirs': fmt % theirs,
                     'gap': gap, 'note': note, 'level': good})

    row('Driver, off the tee', dr.get('driver_median_yd'), t.get('driving_distance_yd'), '%.0f yd',
        'Mine is the median of my measured drives, start to rest. The tour stat is two holes a '
        'round with whatever club, in all weather, so this is close but not identical.')
    if fw.get('of'):
        row('Fairways hit', round(fw['hit'] / fw['of'] * 100), t.get('driving_accuracy_pct'), '%.0f%%')
    row('Greens in regulation', ap.get('gir_pct'), t.get('gir_pct'), '%.0f%%')
    if missed:
        row('Scrambling', round(len(saved) / len(missed) * 100), t.get('scrambling_pct'), '%.0f%%',
            'Par or better after missing the green, counted the way the tour counts it: '
            '%d of %d.' % (len(saved), len(missed)))
    row('Putts per round', pt.get('putts_round'), t.get('putts_per_round'), '%.1f',
        'A descriptive total, affected by greens hit, chipping and first-putt distances. '
        'It cannot isolate putting skill on its own.')
    if avg:
        row('Scoring average', avg, t.get('scoring_average'), '%.1f',
            'Mine is the adjusted-score average of recent 18-hole GHIN posts. The tour scoring statistic uses its own adjustment and competition sample; these are not directly comparable.')

    cells = ''
    for r in rows:
        cls = 'tour-row'
        sign = '+' if r['gap'] > 0 else '\u2212'
        cells += ('<li class="%s"><span class="k">%s%s</span>'
                  '<span class="mine">%s</span><span class="sep">vs</span>'
                  '<span class="theirs">%s</span></li>'
                  % (cls, r['label'],
                     '<small>%s</small>' % r['note'] if r['note'] else '',
                     r['mine'], r['theirs']))
    out = para('A reference comparison, not a claim of tour-level skill. These are stored tour figures from '
               'the date below; the samples, courses and some measurement definitions differ. The on-course tour snapshot could not be independently rechecked in this audit; it is not a live feed.')
    out += '    <ul class="tourlist">%s</ul>\n' % cells
    out += ('    <p class="vs-note" style="text-align:left">%s, read %s. Different courses, '
            f'different setups, and {stats["rounds_n"]} tracked rounds against a tour sample, so this is a yardstick '
            'rather than a verdict.</p>' % (tour.get('source', ''), tour.get('read', '')))
    return fold_card('Against the tour', out)


def page_story(stats, g):
    return (story_where(stats, g) + story_chain(stats, g) + story_parts(stats, g)
            + story_tour(stats, g) + story_plan(stats, g)
            + story_limits(stats, g))


def us_map(courses):
    """The life list as pins on the lower 48.

    The outlines and the pins go through the same Albers projection, generated by
    scripts/build_usmap.py from Census geometry, so a pin cannot drift from its state.
    Pins are placed by city: at this scale one pixel is about three miles, so several
    courses in one town land on the same dot, which is what the count is for.
    """
    mpath = os.path.join(ROOT, 'data', 'us-states.json')
    cpath = os.path.join(ROOT, 'data', 'cities.json')
    if not (os.path.exists(mpath) and os.path.exists(cpath)):
        return ''
    try:
        m = json.load(open(mpath, encoding='utf-8'))
        cities = json.load(open(cpath, encoding='utf-8'))['cities']
    except (OSError, ValueError, KeyError):
        return ''
    def projector(spec):
        p1, p2 = math.radians(spec['parallels'][0]), math.radians(spec['parallels'][1])
        n = (math.sin(p1) + math.sin(p2)) / 2
        cc = math.cos(p1) ** 2 + 2 * n * math.sin(p1)
        rho0 = math.sqrt(cc - 2 * n * math.sin(math.radians(spec.get('ref', 37.5)))) / n

        def go(lat, lon):
            lam = math.radians(lon - spec['lon0']) * n
            rho = math.sqrt(cc - 2 * n * math.sin(math.radians(lat))) / n
            x, y = rho * math.sin(lam), rho0 - rho * math.cos(lam)
            return ((x - spec['x0']) * spec['k'] + spec.get('dx', 0),
                    (spec['y1'] - y) * spec['k'] + spec.get('dy', 0))
        return go

    main_proj = projector(m['projection'])
    # Hawaii sits in its own corner of the map on its own projection, so its pins
    # have to go through that one or they land in the Pacific off Mexico.
    insets = {'HI': projector(m['insets']['Hawaii'])} if m.get('insets', {}).get('Hawaii') else {}

    spots = {}
    for c in courses:
        key = '%s, %s' % (c.get('city') or '', c.get('state') or '')
        if key not in cities:
            continue
        spots.setdefault(key, []).append(c)

    shapes = ''.join('<path d="%s"/>' % d for d in m['states'].values())
    pins = ''
    for key, here in sorted(spots.items(), key=lambda kv: -len(kv[1])):
        state = key.rsplit(', ', 1)[-1]
        x, y = insets.get(state, main_proj)(*cities[key])
        ranked = [c for c in here if c.get('rank') or c.get('state_rank')]
        r = 4 + min(len(here), 12) * 0.9
        names = ', '.join(sorted(c['name'] for c in here)[:6])
        if len(here) > 6:
            names += ' and %d more' % (len(here) - 6)
        cls = 'pin pin--ranked' if ranked else 'pin'
        pins += ('<g class="%s"><circle cx="%.1f" cy="%.1f" r="%.1f"/>'
                 '<title>%s \u00b7 %d course%s%s</title></g>'
                 % (cls, x, y, r, key, len(here), '' if len(here) == 1 else 's',
                    ': ' + names if names else ''))
    labels = ''.join('<text x="%g" y="%g">%s</text>' % (l['x'], l['y'], l['text'])
                     for l in (m.get('labels') or []))
    return ('    <svg class="usmap" viewBox="%s" role="img" aria-label="Map of the United '
            'States with a pin on every town I have played a course in">'
            '<g class="states">%s</g><g class="maplabels">%s</g><g class="pins">%s</g></svg>\n'
            % (m['viewBox'], shapes, labels, pins))


def courses_data():
    """data/courses.json: the life list. Absent means the page does not render."""
    path = os.path.join(ROOT, 'data', 'courses.json')
    if not os.path.exists(path):
        return None
    try:
        d = json.load(open(path, encoding='utf-8'))
    except (OSError, ValueError):
        return None
    return d if d.get('courses') else None


def played_on(c):
    """The dates in one line, where there are any. Most of the old ones have none."""
    first, last = c.get('first'), c.get('last')
    if first and last and first != last:
        return '%s to %s' % (month(first), month(last))
    if first or last:
        return month(first or last)
    return ''


def page_courses(stats, g):
    d = courses_data()
    if not d:
        return '<section><p class="story-p">No course list yet.</p></section>'
    cs = d['courses']
    states = sorted({c['state'] for c in cs if c.get('state')})
    ranked = [c for c in cs if c.get('rank') or c.get('state_rank')]
    figs = kpi_row([kpi('Courses played', len(cs), 'my recorded life list'),
                    kpi('States', len(states), ', '.join(states)),
                    kpi('Ranked by Golf Digest', len(ranked), 'national or state lists')], 'Course numbers')
    mp = us_map(cs)
    top = figs + card('The life list', mp + '    <p class="vs-note" style="text-align:left">'
               'My recorded list of courses played. Pins sit on the town, not the '
               'clubhouse, and a bigger pin is more courses in one place. Gold means Golf Digest '
               'ranks it. Dates exist only where I recorded them at the time.</p>')

    rows = ''
    for c in sorted(ranked, key=lambda c: (c.get('rank') or 999, c.get('state_rank') or 999)):
        badges = ''
        if c.get('rank'):
            badges += '<span class="rk rk--nat">#%d</span><small>%s</small>' % (c['rank'], c.get('list') or '')
        if c.get('state_rank'):
            sep = '<br>' if badges else ''
            badges += '%s<span class="rk">#%d</span><small>%s</small>' % (sep, c['state_rank'], c.get('state_list') or '')
        rows += ('<tr><td><b>%s</b><small>%s</small></td><td>%s</td><td>%s</td></tr>'
                 % (c['name'], ', '.join(x for x in (c.get('city'), c.get('state')) if x),
                    badges + ('<br><small><a href="%s">Ranking source</a></small>' % escape(c['rank_source'], quote=True) if c.get('rank_source') else ''), played_on(c) or '\u2013'))
    ranked_card = card('The ranked ones',
                       '    <div class="table-wrap"><table class="gtable ranked"><thead><tr>'
                       '<th>Course</th><th>Ranking</th><th>Played</th></tr></thead><tbody>%s</tbody>'
                       '</table></div>' % rows,
                       explain=('bestinstate',))

    blocks = ''
    for st in states + ([''] if any(not c.get('state') for c in cs) else []):
        here = [c for c in cs if (c.get('state') or '') == st]
        items = ''
        for c in sorted(here, key=lambda c: c['name']):
            marks = ''
            if c.get('rank'):
                marks += '<span class="rk rk--nat">#%d</span>' % c['rank']
            if c.get('state_rank'):
                marks += '<span class="rk">#%d %s</span>' % (c['state_rank'], st)
            times = '<small>%d times</small>' % c['times'] if c.get('times', 1) > 1 else ''
            items += ('<li><span class="c"><b>%s</b><small>%s</small>%s</span>'
                      '<span class="marks">%s</span></li>'
                      % (c['name'], c.get('city') or '', times, marks))
        ranked_here = sum(1 for c in here if c.get('rank') or c.get('state_rank'))
        blocks += fold_section(st or 'Elsewhere',
                               '%d course%s%s' % (len(here), '' if len(here) == 1 else 's',
                                                  ' \u00b7 %d ranked' % ranked_here if ranked_here else ''),
                               '    <ul class="courselist">%s</ul>' % items)
    return top + ranked_card + blocks


SUBPAGES = {
    'golf-story.html': ('My game', 'The whole picture in plain language: what every number means, what connects to what, and what I am working on.', page_story),
    'golf-courses.html': ('Courses', 'Selected courses I have played, including Golf Digest-ranked courses.', page_courses),
    'golf-driving.html': ('Driving', 'Off the tee: distance, penalties and the misses that cost strokes.', page_driving),
    'golf-approach.html': ('Approach', 'Approach play by distance: strokes gained, proximity and greens hit, against scratch.', page_approach),
    'golf-short-game.html': ('Short game', 'Inside 50 yards: up and down rate and where strokes leak around the green.', page_short),
    'golf-putting.html': ('Putting', 'Make rates by distance against a scratch player, and what precedes a three-putt.', page_putting),
    'golf-rounds.html': ('Rounds & scoring', 'Arccos-recorded rounds, and scoring by hole type and length.', page_rounds),
    'golf-trackman.html': ('TrackMan', 'Imported TrackMan sessions: speeds, carries, gapping and dispersion per club.', page_practice),
}


def write_page(fname, title, ogtitle, desc, content, g, stats, extra_terms=()):
    index = g['revisions'][-1]['index']
    note = (f'{stats["source"]} ' if stats else '')
    excluded = ((stats or {}).get('quality') or {}).get('excluded_rounds') or []
    if excluded:
        note += (f'{len(excluded)} round{"" if len(excluded) == 1 else "s"} '
                 f'({", ".join(excluded)}) {"is" if len(excluded) == 1 else "are"} left out because the '
                 f'shot data does not match the scorecard. ')
    dates = sorted(r['date'] for r in (stats or {}).get('rounds', []))
    sample = (f'On-course analysis: {stats["rounds_n"]} rounds / {stats["holes"]} holes, '
              f'{dates[0]} to {dates[-1]}. ' if dates else 'No Arccos round sample available. ')
    note = sample + note
    note += (f'GHIN data checked {g["updated"]}; shot analysis built {(stats or {}).get("updated", "unknown")}. '
             f'<a href="index.html">jackraney.com</a> · <a href="about.html">about me</a>')
    introductions = {
        'golf.html': ('Road to scratch', 'The goal is a 0.0 Handicap Index. Start with the scoring picture, then follow a goal or a part of the game into the detail.'),
        'golf-story.html': ('My game, explained', 'How the measurements fit together, what they suggest, and what I am testing next.'),
        'golf-driving.html': ('Driving', 'Two different questions: how far my driver carries in practice, and how well tee shots help me score on the course.'),
        'golf-approach.html': ('Approach play', 'Shots toward the green from more than 50 yards, including par-3 tee shots. Start with greens hit, then examine distance bands and misses.'),
        'golf-short-game.html': ('Short game', 'Non-putting shots from 50 yards or closer. The aim is to finish the hole efficiently, not simply to hit a good-looking chip.'),
        'golf-putting.html': ('Putting', 'Overall putting includes every putt. The distance tables below use first putts only, because later-putt positions are less reliable.'),
        'golf-rounds.html': ('Rounds and scoring', 'GHIN totals are handicap-adjusted; Arccos scorecards show raw strokes. The two can differ without either record being wrong.'),
        'golf-courses.html': ('Courses played', 'A personal course log, separate from the smaller set of rounds with scores or Arccos data. Ranking lists and editions are labeled.'),
        'golf-trackman.html': ('TrackMan practice', 'Carry means distance to landing. Yardages come from measuring days; practice nights add balls hit, not yardages.'),
    }
    heading, intro = introductions[fname]
    # The full guide lives on the overview; every other page links to it. The same four
    # paragraphs folded at the top of all nine pages were clutter (Jack, 2026-11-02).
    guide = ('<details class="reading-guide" id="reading-guide"><summary>How to read these pages</summary>'
             '<p><b>Three records:</b> GHIN supplies posted scores and the official Handicap Index; '
             'Arccos supplies shot data for a local scratch comparison; TrackMan supplies practice measurements.</p>'
             '<p><b>Strokes gained (SG):</b> +1 means one stroke better than the scratch model; −1 means one worse. '
             'Summary rates are per 18 holes unless labeled per shot or actual round. Scratch means a 0.0 handicap.</p>'
             '<p><b>Median:</b> the middle result. <b>Carry:</b> flight to landing. <b>Total distance:</b> includes roll. '
             '<b>Dispersion:</b> how widely shots scatter. Each page ends with the exact definition of every term it uses.</p>'
             '<p><b>Evidence:</b> samples are labeled, small groups are flagged, and uncertainty ranges do not account '
             'for every model assumption. A daily rebuild does not mean the underlying rounds are recent.</p></details>')
    if fname != 'golf.html':
        guide = '<p class="reading-link"><a href="golf.html#reading-guide">How to read these pages</a></p>'
    content = (f'<header class="golf-intro"><h1>{heading}</h1><p>{intro}</p>{guide}</header>' + content
               + terms_fold(extra_terms))
    html = SHELL.format(title=title, ogtitle=ogtitle, desc=desc, slug=fname.replace('.html', ''),
                        index=index, nav=nav_links(fname),
                        rounds_pill=f'{g["rounds_last_12_months"]} 18-hole posts \u00b7 12 mo',
                        content=content, note=note)
    path = os.path.join(ROOT, fname)
    old = open(path, encoding='utf-8').read() if os.path.exists(path) else ''
    if html != old:
        open(path, 'w', encoding='utf-8').write(html)
        print(fname, 'updated')


def main():
    golf_privacy.apply(ROOT)
    gpath = os.path.join(ROOT, 'data', 'golf.json')
    if not os.path.exists(gpath):
        print('no data/golf.json; nothing to do')
        return
    g = json.load(open(gpath, encoding='utf-8'))
    spath = os.path.join(ROOT, 'data', 'golf-stats.json')
    stats = json.load(open(spath, encoding='utf-8')) if os.path.exists(spath) else None
    goals = golf_goals.load_goals(ROOT)
    tm = trackman_data(include_history=True)
    if stats:
        goal_cards, story = golf_goals.index(goals, tm, intro=False), story_lines(stats, g)
        last_row = ''.join(x for x in (goal_cards, story) if x)
        last_cls = 'dash-row' if goal_cards and story else 'dash-row dash-row--one'
        hub = ('<div class="dash">'
               + kpi_strip(stats, g)
               + handicap_card(g)
               + f'<div class="dash-row">{sg_card(stats)}{work_card(stats)}</div>'
               + f'<div class="dash-row">{rounds_card(stats, g)}{holes_card(stats, g)}</div>'
               + stat_strip(stats)
               + (f'<div class="{last_cls}">{last_row}</div>' if last_row else '')
               + '</div>' + trend_card(stats))
    else:
        hub = f'<div class="ggrid"><section class="span2">{handicap_card(g)}</section><div class="gcol">{bypar_card(g)}</div></div>'
    write_page('golf.html', 'Road to scratch · Jack Raney', 'Road to scratch',
               'Jack Raney’s golf: working toward scratch, with recorded scores, selected Arccos rounds and measured practice sessions.',
               hub, g, stats)
    if stats:
        tour = tour_data()
        stories = {
            'golf-driving.html': lambda: golf_story.driving(stats, tm),
            'golf-approach.html': lambda: golf_story.approach(stats),
            'golf-short-game.html': lambda: golf_story.short_game(stats, tour),
            'golf-putting.html': lambda: golf_story.putting(stats),
            'golf-rounds.html': lambda: golf_story.rounds(stats, g),
            'golf-courses.html': lambda: golf_story.courses(courses_data()),
        }
        for fname, (title, desc, render) in SUBPAGES.items():
            content = render(stats, g)
            goal_content = golf_goals.for_page(fname, goals, tm)
            if goal_content:
                content = goal_content + '<h2 class="gsect">On the course · Arccos</h2>' + content
            if fname in stories:   # numbers first, the story below them (Jack, 2026-11-09)
                content = content + story_card(stories[fname]())
            if fname == 'golf-trackman.html':
                content = golf_goals.related(goals) + content
            write_page(fname, f'{title} · Road to scratch · Jack Raney', title, desc, content, g, stats,
                       golf_goals.terms(fname, goals))


if __name__ == '__main__':
    main()
