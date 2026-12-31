# AI for Infrastructure Engineers: daily reels for PowerShell Academy

Short English reels (about 35 s) that teach one small AI point each, in a cloned ElevenLabs voice.
Rendered on GitHub Actions with Manim and FFmpeg, posted to the Facebook Page through a Make.com scenario.

Storyboard (`storyboards/AIxxx.json`) -> validate -> ElevenLabs narration with word timings -> Manim render
-> FFmpeg merge -> verify -> GitHub Release URL -> Make.com -> Facebook Reel -> receipt and queue update.

## Workflows (Actions tab)

| Workflow | Use |
|----------|-----|
| AI Infra - Validate | Runs on every push. Checks storyboards, queue and tests. |
| AI Infra - Preview Batch | Renders lessons to review. Edge voice is free. Pick `elevenlabs` for your voice. Never posts. |
| AI Infra - Voice Samples | Three clips of your cloned voice with different stability. |
| AI Infra - Generate Video | Renders one lesson. Posts only if `publish` is ticked and `REELS_PUBLISH_ENABLED=true`. |
| AI Infra - Daily Pipeline | Picks the next prepared lesson. Scheduled runs need `REELS_DAILY_ENABLED=true`. |
| AI Infra - Publish Video | Posts a lesson that is already rendered. |
| AI Infra - Confirm Facebook Publish | Records the result Make reports. |
| AI Infra - Test Make Webhook | Sends a sample payload so Make can detect the fields. |

## Settings

Secrets: `ELEVENLABS_API_KEY`, `ELEVENLABS_VOICE_ID`, `MAKE_PUBLISH_WEBHOOK_URL`.
Variables: `REELS_PUBLISH_ENABLED` (false until approved), `REELS_DAILY_ENABLED` (false until approved),
optional `REELS_TTS_PROVIDER`, `REELS_ELEVEN_MODEL`.

## Adding lessons

Edit `tools/build_lessons.py` (lesson data), run it, then `python -m reels.validate storyboards/AIxxx.json`.
The curriculum is in `docs/CURRICULUM.md`.

## Local checks

    pip install -r requirements-ci.txt
    python -m pytest -q tests
