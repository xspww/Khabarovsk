# runtime/popup_detector/: Popup classification sub-package

This package isolates screenshot to popup-verdict rules. This keeps `runtime/account_worker.py` thin. All functions are pure over sampled frames and import no farm code.

| File | Does what | Connects to |
| ---- | --------- | ----------- |
| `popup_classifier.py` | Verdict entry: maps signals to popup type. | `runtime/account_worker.py`, `runtime/captcha_detector.py`. |
| `popup_confidence.py` | Confidence scoring / thresholds. | `popup_classifier.py`. |
| `popup_sampler.py` | Frame sampling + dedup. | `popup_text_detector.py`, `popup_visual_detector.py`. |
| `popup_text_detector.py` | OCR/text rules. | `popup_classifier.py`. |
| `popup_visual_detector.py` | Template/visual rules. | `popup_classifier.py`. |

### Summary

This package holds pure rules that map screenshots to popup verdicts. The rules are pure functions over sampled frames. The rules import no farm code and keep the account worker thin.
