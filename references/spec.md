# spec.json

Canvas is 360 x 640. Floor line y=450, captions y=510, side badge y=52.
Keep content between y=90 and y=470 (with `side:"both"`, below y=165).

Top level: `labels {a,b}`, `voice` (am_michael, am_adam, af_heart, bf_emma...), `speed` (1.1), `scenes[]`.

Scene: `say` (narration and captions; write money as "$75"), `side` a|b|both|omit,
`bg` none|floor|shelves|garage, `hold` (extra seconds, 0.25), `badge` false to hide, `elements[]` (drawn in order).

Element common keys: `type, x, y, scale, side, alpha`, `at` (seconds, or a word from `say`),
`until`, `anim` pop|slide_left|slide_right|drop|fade|none, `move_to [x,y]`, `move_dur`,
`repeat [cols,rows]` + `gap [dx,dy]` + `stagger` (queues, rows of shops, piles), `sfx` false.

| type | anchor | keys |
|------|--------|------|
| figure | feet (height ~165) | pose stand/hips/up/hold/sit/think/kneel; mood happy/sad/neutral/smirk; vest true (hi-vis, for work settings) |
| shop | bottom centre, 108x130 | text (sign) |
| counter | bottom centre, 132x78 | |
| phone | centre, 160x260 | title, rows[] ("" draws a scribble), every (s per row) |
| text | centre | text ("\n" ok), size, color a/b/ink, outline |
| tag, card, stamp, badge | centre | text, size, side (fills with side colour) |
| check, cross, number | centre | number needs text |
| clock, bulb | centre | |
| calendar | centre | text, side |
| money | first row centre | n, symbol |
| arrow | start point | to [dx,dy] |
| shape | your origin | items[] |

`shape` items: `{"k":"rect","at":[l,t,w,h],"r":3,"fill":"white"}`, `{"k":"circle","at":[cx,cy,r]}`,
`{"k":"poly","pts":[[x,y],...]}`, `{"k":"line","pts":[...],"dash":[6,4]}`,
`{"k":"text","at":[cx,cy],"text":"OIL","size":14}`. `fill`: a, b, white, muted, ink or #rrggbb.
