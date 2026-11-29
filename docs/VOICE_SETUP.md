# Aarohi Hindi female voice (IISc SYSPIN)

Aarohi can use the single-speaker Hindi female VITS voice trained by the IISc SYSPIN project. The source recordings are studio-recorded human speech; generated replies are still TTS, not live recordings or a celebrity voice.

## Licence and attribution

- Voice model: `syspin-hi-female`, converted to ONNX for Bolo.
- Model weights: MIT.
- Training corpus: IISc SYSPIN, CC BY 4.0.
- Credit: SYSPIN project, SPIRE Lab, Indian Institute of Science (IISc), Bengaluru.
- Model provenance: https://huggingface.co/SYSPIN/vits_Hindi_Female
- ONNX package and licence notes: https://huggingface.co/codebucketsolutions/bolo-syspin-hindi-female
- Dataset: https://vaani.iisc.ac.in/dataset/syspindataset

Keep the attribution above when redistributing or documenting this voice integration.

## Install the local speech server

Run these commands as the same Linux account that will run Aarohi:

```bash
python3 -m pip install --user pipx
python3 -m pipx ensurepath
~/.local/bin/pipx install "bolo-speech[all]"
~/.local/bin/bolo pull syspin-hi-female
~/.local/bin/bolo show syspin-hi-female
```

Start the local server in its own terminal:

```bash
~/.local/bin/bolo serve
```

Bolo serves its OpenAI-compatible speech API at `http://127.0.0.1:8000` by default. Keep it running while Aarohi is online. It is local to the VPS; do not expose port 8000 publicly.

## Configure Aarohi

Add these settings to the private `.env` file (do not commit secrets):

```dotenv
TTS_BACKEND=bolo
TTS_API_URL=http://127.0.0.1:8000/v1/audio/speech
TTS_MODEL=syspin-hi-female
TTS_MODEL_VOICE=default
TTS_FALLBACK=edge
```

The bot requests MP3 audio from Bolo and converts it to Telegram's OGG/Opus voice-note format when FFmpeg is installed. If the local server is unavailable, it logs a warning and uses the existing Edge TTS voice so voice notes continue working. Set `TTS_FALLBACK=off` to fail instead of falling back.

## Quick check

After starting Bolo, test its speech endpoint:

```bash
curl -sS http://127.0.0.1:8000/v1/audio/speech \
  -H 'Content-Type: application/json' \
  -d '{"model":"syspin-hi-female","voice":"default","input":"नमस्ते, मैं आरोही हूँ।","response_format":"mp3"}' \
  -o /tmp/aarohi-syspin-test.mp3
file /tmp/aarohi-syspin-test.mp3
```

Then start/restart Aarohi normally. A live VPS test is still required to confirm the model loads and the audio sounds right on that machine.
