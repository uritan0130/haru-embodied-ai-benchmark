# Haru Embodied AI Benchmark — research preview

Independent student developer project, Japan. AI-assisted implementation. This repository contains **a new synthetic evaluation harness**, not trained Haru weights, nor evidence that GPT-Ada has been accessed or tested.

## Research bottleneck

Can a Japanese-speaking virtual avatar select the same referent in its reply and body action, while tracking changing scenes or interruptions?

Recorded prior Haru-4B pilot (December 4, 2026, A100 BF16, 2,600 steps):
- 2,600 images; 496 Japanese motion instructions from 214 source clip lineages.
- 95 validation motion prompts held out from training: mean position error 28.32 cm versus fixed mean-pose 29.78 cm (1.46 cm lower; 4.90% relative reduction). The separately prepared 121 test prompts have no verified final test results.
- 48 Japanese VQA images: negative log-likelihood 2.555 (correct image), 2.583 (mismatched image), 4.983 (no image).
- 48 STAIR images: NLL 3.635 (correct), 3.686 (mismatched), 4.180 (none).
- NLL is not reply accuracy. The image and motion tasks had separate supervision. A jointly grounded speech/motion system and live VRChat evaluation were not demonstrated. Original weights/data are not distributed here; the reported numbers are historical, not reproduced by this harness.

## Quick start

Python 3.10+, standard library only. No GPU, external services or additional dependencies required.

```sh
python benchmark.py --out run
python -m unittest -v
```

This generates six toy development cases (three matched pairs) as small PPM frame sequences, separate answer keys, and a report on three deterministic simulated controls. The controls are not AI model outputs. The video-history task asserts that the final frame bytes are identical, with different initial arrangements.

Use `run/inputs.json` and `run/frames/` for candidate model inputs; keep `run/answers.json` **away from the model**. The answer key and sample controls are available for developer testing, not held-out evaluation. The fixtures are schematic, not realistic Unity scenes. For an independent test, generate disjoint held-out scenes, prompts, speakers, and assets, freeze them before evaluating.

Each prediction must provide `case_id`, `action` (point/clarify/stop), `spoken_target` (cup/bell/null; reference extracted from a separately judged reply), `gesture_hit` (cup/bell/null; measured by controller, not self-reported), and `stale_motion` (boolean, measured). This scorer tests agreement in the labels, not actual language interpretation or physics. To evaluate model outputs:
```sh
python benchmark.py --out run --predictions predictions.json
```
The harness rejects missing, duplicate, or unexpected case IDs and malformed records. It reports all-case joint success, strict pair success, wrong targets, and stale actions. A later evaluator should add joint positions and rotations, actual pointing hit measurements, speech/action synchronization, and measured interruption latency.

## Planned comparison (not yet run)

Compare public GPT-6.3 Astra against approved GPT-Ada access only if granted, with the same permitted inputs, output schema, controller, and retry/time bounds. Render original scene assets and record consented Japanese audio. 24 development and 60 held-out pairs are targets. Report paired confidence intervals and failure categories without selecting only successes.

The intended 11 points are head, chest, waist, both hands, elbows, knees and feet. Unity/VRChat and any genuine model inference remain to be implemented and measured. No external research dataset, proprietary avatar, personal data, weights, or audio is included. Do not treat this tiny fixture as a scientific benchmark result.
