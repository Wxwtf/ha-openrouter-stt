# OpenRouter STT

OpenRouter Speech-to-Text integration for Home Assistant Assist Pipelines.

## Installation

1. In HACS, open **Integrations** and select **Custom repositories**.
2. Add this repository with category **Integration**, then install **OpenRouter STT**.
3. Restart Home Assistant and add **OpenRouter STT** from **Settings → Devices & services**.
4. Enter your OpenRouter API key and choose a transcription model and options.
5. Select the new OpenRouter STT engine in your Assist pipeline.

## Cantonese and language settings

For Cantonese or mixed Cantonese/English speech, leave **Language mode** set to
**Auto**. This omits the language hint so the model can detect speech naturally.
If you prefer an explicit hint, **ISO 639-1** maps Home Assistant locale tags such
as `zh-HK` to `zh`. A custom value such as `yue` can be set with **Custom** mode
when supported by the selected model.

Audio is sent to OpenRouter for transcription. Review OpenRouter's privacy and
Zero Data Retention options before enabling ZDR routing.
