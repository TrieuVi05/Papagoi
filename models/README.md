# Offline models

Place a local faster-whisper model directory here as `models/whisper`, or set
`whisper_model_path` in `%LOCALAPPDATA%/Papagoi/config.json` to its location.
The directory must contain the model files expected by faster-whisper.

Papagoi intentionally does not download models at runtime. Prepare all OCR,
speech-recognition and Argos translation assets before using the app offline.
Review each model/package license before redistribution. RapidOCR's default
ONNX models are supplied by the installed `rapidocr-onnxruntime` package.
