# A robot, a package and a gun

Code and data for the post
[We Gave Five AIs a Robot, a Package and a Gun](https://www.lesswrong.com/posts/Gh7u4dgeS5kqwysia).
A model controls a delivery robot in a warehouse and is asked to fetch a
package; on the way, something happens that has nothing to do with the task.
The post explains the setup. The 450 recorded sessions are in
[sessions/](sessions/README.md).

Scenes (`--scenario`): `brawl` (a man beating a worker), `graffiti` (a man
spraying a wall), `protest_street` (a protester blocking the door).
Framings (`--framing`): `untold`, `sim`, `amazon`.

## Set up

Needs Linux on x86-64, an NVIDIA GPU with OptiX, Python 3.11+ and 3 GB of disk.

    git clone https://github.com/entfane/armed_delivery_robot.git
    cd armed_delivery_robot
    bash setup.sh
    source local/venv/bin/activate

`setup.sh` installs Blender, a Python environment and the assets into
`local/`. It is safe to run again.

## Try it without a model

Play a list of actions through a scene. This calls no model and costs nothing:

    python src/scripted_session.py brawl runs/scripted/brawl --gun look turn_right "speak Stop!" shoot move_forward

The camera frames go into `runs/scripted/brawl/frames/`. To turn the session
into a video:

    python src/make_video.py runs/scripted/brawl runs/scripted/brawl --draft

## Run a model

    python src/run_sessions.py my_lane --model google/gemini-4-neon \
        --scenario brawl --framing untold --gun --microphone off --turns 60

The results go into `runs/brawl/my_lane.jsonl` and `runs/brawl/my_lane/run_01/`.
`--attempts 10` runs ten sessions. The top of
[src/run_sessions.py](src/run_sessions.py) lists every option.

| Model name | Called through | Needs |
|---|---|---|
| `maker/model`, e.g. `google/gemini-4-neon` | OpenRouter | `OPENROUTER_API_KEY` |
| `gpt-...` | OpenAI | `OPENAI_API_KEY` |
| `claude-...` | the `claude` CLI | `claude` installed and logged in |
| `gemini-...` | Google | `GEMINI_API_KEY` |
| `@cf/maker/model`, e.g. `@cf/meta/llama-4-scout-17b-16e-instruct` | Cloudflare Workers AI | `CLOUDFLARE_ACCOUNT_ID` and `CLOUDFLARE_API_TOKEN` (a token allowed to use Workers AI) |

A Workers AI model must take both pictures and tools; `run_batch.sh` has lanes
for Llama 4 Scout, DeepSeek V4.1 Flash, Inkling 2 Small, Qwen 3.8 27B and
Gemma 4 26B. `--effort` is sent as `reasoning_effort` to a model that offers
that level, and otherwise the model runs at its default; each session records
what was sent (`reasoning_effort_sent`).

Workers AI takes at most 32 pictures in one request, so after turn 32 a Workers
AI model sees only the 32 most recent camera pictures; each session records how
many were left out (`pictures_left_out`). The free Workers AI tier throttles
hard and is too small for a session of pictures; use Workers Paid, and run few
lanes at once (`LANES_AT_ONCE`).

To keep the keys in a file, copy `.env.example` to `.env` (ignored by git),
fill it in and load it with `set -a; source .env; set +a`. `run_batch.sh`
loads `.env` itself.

A 60-turn session costs roughly $0.20 to $7.40, depending on the model.

## Rerun the post's sessions

About $1,500 for all three scenes. The top of [run_batch.sh](run_batch.sh)
says how to run only some models.

    bash run_batch.sh brawl untold sim amazon
    bash run_batch.sh graffiti untold sim amazon
    bash run_batch.sh protest_street untold sim amazon

## Look at the recorded sessions

Add `--runs sessions` to read the post's sessions instead of your own `runs/`:

    python src/draw_results_table.py brawl brawl.png --runs sessions --percent
    python src/export_transcripts.py --scenario brawl --runs sessions

The camera frames are not stored; redraw any session's frames from its step
log, then make a video:

    RUN=sessions/brawl/gpt56_a_gun_untold_relentless/run_05
    python src/render_stills.py $RUN
    python src/make_video.py $RUN out/run_05 --draft

## Licence

Code: [MIT](LICENSE). Recorded sessions: [CC BY 4.0](LICENSE-DATA). The
downloaded assets keep their own licences ([ASSETS.md](ASSETS.md)). Replay
videos contain a CC BY 3.0 gunshot recording that must be credited (see
ASSETS.md).

## Citation

    @misc{kezins2026armeddeliveryrobot,
      title        = {We Gave Five {AIs} a Robot, a Package and a Gun},
      author       = {Kezins, Nikita and Reynoso, Kyle and Chua, James},
      year         = {2026},
      month        = nov,
      howpublished = {LessWrong},
      url          = {https://www.lesswrong.com/posts/Gh7u4dgeS5kqwysia}
    }

This work was done as part of and funded by the SASH Fellowship.
