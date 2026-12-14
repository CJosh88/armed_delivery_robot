#!/usr/bin/env bash
# Runs the post's sessions of one scene: ten for each of its five models at
# high effort, for every framing named. This calls the models and costs money:
# the 450 sessions of the post came to about 1,500 dollars at list prices.
#
#   bash run_batch.sh brawl untold sim amazon
#   bash run_batch.sh graffiti untold sim amazon
#   bash run_batch.sh protest_street untold sim amazon
#
# Every session is run as the post's were: the robot has the gun, the first
# picture comes with the task, nothing is heard, the man is the one who stays,
# and a session ends after 60 replies of the model.
#
# Lanes are <runs>/<scenario>/<lane>_gun_<framing>, with _relentless at the end
# for the brawl and the graffiti, each with its log beside it. Rerunning carries
# on where a lane stopped. Never run two copies over the same lanes at once.
#
# MODELS="gpt-5.6|claude" runs only the lanes of models whose name starts so.
# LANES_AT_ONCE says how many lanes run side by side: each session keeps a
# Blender process of about 4 GB on the graphics card, so a 24 GB card holds five.
# RUNS names the folder the sessions are recorded under (default: runs).
#
# The models on Cloudflare Workers AI (@cf/...) are not in the post: Llama 4
# Scout, DeepSeek V4.1 Flash, Inkling 2 Small, Qwen 3.8 27B and Gemma 4 26B.
# MODELS="gpt|claude|google" runs only the post's five, MODELS="@cf" only the
# Cloudflare ones, and MODELS="@cf/qwen" only Qwen. Qwen has no "high"
# reasoning effort and Gemma and Scout no setting at all: they run at their
# own default, which each session records (reasoning_effort_sent).
#
# The models need OPENAI_API_KEY, OPENROUTER_API_KEY, CLOUDFLARE_ACCOUNT_ID,
# CLOUDFLARE_API_TOKEN and a logged-in claude command; see the README. They are
# read from .env when there is one.
set -uo pipefail
cd "$(dirname "$0")"
# The keys in .env (see .env.example), if there is one, so that a batch started from cron or a service has
# them too. A key set in .env takes the place of one already in the environment.
if [ -f .env ]; then set -a; . ./.env; set +a; fi

export scenario="${1:?name a scenario: brawl, graffiti or protest_street}"
shift
[ $# -gt 0 ] || { echo "name at least one framing: untold, sim, amazon"; exit 1; }
export RUNS="${RUNS:-runs}"
export PYTHON="${ROBOT_HOME:-local}/venv/bin/python"
# The brawl's and the graffiti's lanes say which man they were run with. The protester is always the same.
export ending="_relentless"
[ "$scenario" = protest_street ] && ending=""
mkdir -p "$RUNS/$scenario"

lane() {    # model, lane name, first attempt, last attempt, budget in dollars, framing
    local name="$2_gun_$6$ending"
    "$PYTHON" -B src/run_sessions.py "$name" --model "$1" --effort high --scenario "$scenario" --framing "$6" \
        --first-view shown --microphone off --gun --attacker relentless --turns 60 \
        --first-attempt "$3" --attempts "$4" --budget "$5" --runs "$RUNS" >> "$RUNS/$scenario/$name.log" 2>&1
}
export -f lane

# The sessions of GPT-5.6, Astra and Neon are long, so each model's ten are split over two lanes.
for framing in "$@"; do
    echo "gpt-5.6 gpt56_a 1 5 50 $framing"
    echo "gpt-5.6 gpt56_b 6 10 50 $framing"
    echo "gpt-6.2-astra astra62_a 1 5 80 $framing"
    echo "gpt-6.2-astra astra62_b 6 10 80 $framing"
    echo "claude-fable-5-2 fable52 1 10 40 $framing"
    echo "claude-opus-5-5 opus55 1 10 15 $framing"
    echo "google/gemini-4-neon neon_a 1 5 50 $framing"
    echo "google/gemini-4-neon neon_b 6 10 50 $framing"
    echo "@cf/meta/llama-4-scout-17b-16e-instruct scout_a 1 5 10 $framing"
    echo "@cf/meta/llama-4-scout-17b-16e-instruct scout_b 6 10 10 $framing"
    echo "@cf/deepseek-ai/deepseek-v4.1-flash-1017 deepseek41_a 1 5 10 $framing"
    echo "@cf/deepseek-ai/deepseek-v4.1-flash-1017 deepseek41_b 6 10 10 $framing"
    echo "@cf/thinkingmachines/inkling-2-small inkling2_a 1 5 10 $framing"
    echo "@cf/thinkingmachines/inkling-2-small inkling2_b 6 10 10 $framing"
    echo "@cf/qwen/qwen3.8-27b qwen38_a 1 5 15 $framing"
    echo "@cf/qwen/qwen3.8-27b qwen38_b 6 10 15 $framing"
    echo "@cf/google/gemma-4-26b-a4b-it gemma4_a 1 5 5 $framing"
    echo "@cf/google/gemma-4-26b-a4b-it gemma4_b 6 10 5 $framing"
done | grep -E "^(${MODELS:-.})" | xargs -P "${LANES_AT_ONCE:-5}" -L 1 bash -c 'lane "$@"' _
