# Campaign kit

| Folder | Contents |
|---|---|
| `stories/` | Full film scripts: on-screen text, narration, scene, transition and music |
| `music/` | AudioStudio scores |
| `copy/` | Posts, emails, press release, maker one-pager and rollout plan |
| `out/` | Films, captions and reproduction manifests |

## Change a film
Edit the script, preview it, then build:

    source ~/.smartfamily/etc/host.env          # the stack must be running, and VideoStudio on port 8766
    python campaign/build_video.py campaign/stories/short-9x16.story.json --preview
    python campaign/build_video.py campaign/stories/short-9x16.story.json

- **Words:** `on_screen` and `voiceover`. With `"seconds": "auto"` each scene fits its narration.
- **Transition:** `fade`, `slideleft`, `slideup`, `wipeleft`, `circleopen`, `zoomin`, `pixelize`, `none`, and the others VideoStudio lists.
- **Music:** edit `music/*.json` (tempo, key, chords, energy), or pass `--music track.mp3`. Use only music you hold the rights to.
- **Scenes:** `places`, `rack`, `router`, `blink`, `coverage`, `measure`, `contain`, `pieces`, `code`, `form`, `end`, `rackend`. In `measure`, `rows` changes the list.
- **Link, voice, colours, fonts:** `brand.json`. `speed` 1.25 is the average pace and `wave` how much it moves. With `"profile": "name"` the films speak in your own voice,
  once that profile has your verified consent. `"voice_engine": "videostudio"` goes back to the plain voice.

The narration comes from AudioStudio's flow engine (0.3.2 or later, `speech.flow_model` built once). The whole film is said in one go, and scenes change in the pauses between lines. Write AI as "AI". Mark a word with `*stars*` to stress it. The builder cuts each scene where something starts or stops moving, which keeps rendering quick. The voice speaks English only.

## Reproduction manifest
Each film gets a `.repro.json`: checksums of the script, brand, music and builder, scene timings, and the VideoStudio project and render.

    python campaign/build_video.py --verify campaign/out/short-9x16.repro.json

The scripts are Story Studio storyboards (`hitl_storyboard/1`). VideoStudio's own `story.import` opens them as plain cards; this builder adds the drawn scenes, transitions and music.

If VideoStudio asks for approval, the build stops and prints the command. It never approves on its own.
