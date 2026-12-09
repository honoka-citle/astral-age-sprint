[![make.fun · u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/honoka-citle/astral-age-sprint/rank.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/honoka-citle/astral-age-sprint/reward.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

Contest page: https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c

Entry for the make.fun bounty "Astral Age Sprint: One Minute of Star Magic" — a 48-second vertical pilot clip for an 80s New Age space-magic fantasy series, drawn and synthesized entirely by code: a ringed planet rises over a chrome grid horizon while a cloaked star-mage raises a glowing staff.

## Run

- Regenerate the video (needs Pillow, numpy and ffmpeg):

      python3 make_video.py

  This renders `video.mp4` (720x1280, 48 s, H.264 + AAC pad soundtrack).

- Hand in the keyframes sheet (standard library only):

      python3 main.py

  This copies `keyframes.jpg` to `$MAKEFUN_OUTPUT_DIR/entry.png`
  (default `/output`) and prints the path.
