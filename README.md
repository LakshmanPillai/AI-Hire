# AIHire Classic 1.4

This revision uses the original AIHire React pages, components, Tailwind styling, dashboard layout, timed spoken interview, MediaPipe face landmark processing and PDF report. FastAPI serves the built web app and API together. Use the frontend and server from this ZIP as a pair.

## Updating an existing Windows installation

Extract separately. To compare the new algorithms against 1.3, start Docker Desktop and run Train-Behavior.cmd in the new folder. See BEHAVIOR.md for details. You can run the regular app separately with Update-Windows.cmd after copying your existing .env. Keep a backup of important data and preserve the aihire-classic_data volume.

## Using the changes

- In Profile edit your phone and college, then choose Save Changes. Clear the fields and save to remove them.
- Analyse your resume again. What to add to your resume shows evidence gaps, a suggested bullet structure and skills found or missing from the selected role or job text. Matching uses a vocabulary and synonyms. An unrecognised skill is possible. If no skills are recognised in the job, the role checklist supplies the skill component and is labelled accordingly. Scores are estimates.
- In voice mode the microphone sends partial recordings to the same server after about six seconds, then roughly every twelve seconds. Processing time and model download can delay previews. Whisper revises text when it receives more audio. Finish Answer or the 90-second timer opens an editable transcript. Check names and technical terms. Use Record again for another take.
- Switch to text or code stops recording and retains the last available preview. To skip both devices entirely, choose Type answers or code only before starting. Review and typing are untimed.
- Select Add code if the editor is collapsed. Choose a language and write up to 6,000 characters per question. Hiding the editor retains the code. Clear the editor to exclude it. Select Next question or Submit interview. Code may accompany up to 3,000 characters of answer text or be submitted alone.
- Review answers opens by default. Transcripts and snippets are saved with the report and included in the PDF. Original recordings are not retained. Earlier interviews cannot recover audio or code that was never saved. Cloud review sends confirmed answers and code to configured providers if permission is granted. Never enter credentials. Code is reviewed as text and never run. Local mode does not grade code.
- Reports can be reloaded and reopened from History. The dashboard reflects your saved contact details and uploaded resume.

## Fresh install on Windows

1. If the Studio version is running, open PowerShell in its folder and run `docker compose down`. Leave its files and volumes intact.
2. Extract this ZIP into its own folder. Start Docker Desktop with Linux containers.
3. Double-click Start-Windows.cmd. It creates .env if missing, builds the app, starts MongoDB and opens http://localhost:8001. The first build downloads dependencies.
4. Sign up and log in. Use Chrome or Edge and allow camera and microphone permissions. Try Resume, Interview, then Reports. Use Finish Answer or let the 90-second timer run. Replay starts a fresh take.
5. The first spoken answer downloads the Faster Whisper base model (about 145 MB). Allow time for download and CPU transcription. If no speech is detected or the model cannot load, enter text when prompted or cancel to re-record.

PowerShell equivalent from this folder

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
docker compose up -d --build --wait
docker compose ps
docker compose logs --tail 50 app
```

Run tests with `docker compose exec app python -m unittest -v test_app`. Stop with `docker compose down`. Compose stores data in a project-specific volume, independent of Studio. It intentionally uses an internal MongoDB connection and HTTP on localhost only. Never add -v when stopping if you need the data.

## Reduce Gemini quota usage

Edit .env locally, or set secrets on your host. Keep these values out of Git and frontend code. Relaunch after changing the file.

- GEMINI_API_KEY is enough to use Gemini. GROQ_API_KEY and OPENROUTER_API_KEY are optional alternatives. Get keys from https://aistudio.google.com/apikey, https://console.groq.com/keys or https://openrouter.ai/keys.
- AI_ORDER defaults to groq,gemini,openrouter. Only providers with keys are used. Put gemini first to prioritise it. See .env.example for model overrides. Account limits, supported models and charges can vary.
- With cloud permission, one call generates a full interview and another reviews all answers together. Custom questions skip generation. Individual answer feedback is under Review answers. Resume analysis, matching and tailoring may each use a separate call. Fallback attempts count too.
- DAILY_PROVIDER_CAP defaults to 30 attempts per account per provider per UTC day. Set it to 0 to prevent cloud requests. A successful result is reused for identical input by the same account for up to 10 minutes. Temporary provider cooldowns and caches are per server process. Set spending limits with the providers for site-wide control.
- Cloud processing is opt-in. Accepting covers this tab for the listed providers until sign-out. Cancel to use local processing. Cloud requests may contain resume text, job text and transcripts. Common contact patterns are masked on a best-effort basis. Remove sensitive details first.
- Without available AI, the app uses local questions, writing cues, ATS heuristics and matching resume excerpts. It leaves unassessed technical and communication scores blank. Local reviews do not enter scored averages. AI advice and ATS estimates are for practice. Verify suggested claims.
- Audio is processed on your server without a permanent recording. The database holds extracted resume text, transcripts, report data and aggregate camera measurements. Video stays in the browser. Delete account requires the current password. A resume removal does not delete old reports.

## Behaviour panel

See BEHAVIOR.md for the optional local DAiSEE research trainer. This build includes the MediaPipe landmark model. The four research estimates require separate training and activation. Keep research data private. Only use trusted legacy pickle files if you already have them.

Presence is an approximate camera-facing percentage. Resume alignment is the share of detected answer skills also found in the resume. Missing measurements show a dash. These indicators are separate from technical and communication scoring. The camera panel is omitted in a report if no face measurements exist.

## Deploy

1. Commit the extracted contents to a private GitHub repository with Dockerfile and render.yaml at its root. Exclude .env, databases, real resumes and recordings.
2. Configure a MongoDB Atlas database and a dedicated user with read/write access to aihire_db. Restrict network access to your host's outgoing addresses. Use an encoded connection URI. Back up and test a copy before connecting existing data.
3. Create a Render Blueprint from the repository or use another Docker host. Set MONGODB_URL as a secret, DB_NAME=aihire_db and COOKIE_SECURE=true. Set optional AI keys as backend secrets. The blueprint requests a free plan. Check actual availability and charges. Faster Whisper can exceed a small instance's memory. Use WHISPER_MODEL=tiny for lower resource use or choose a larger instance. A model download needs outbound internet. Avoid exposing local Compose publicly.
4. Verify /health returns {"status":"ok"} and open the HTTPS site. Check signup, login, resume upload, recorded answers, reports and PDF export. Configure backups, edge request limits, upload isolation, privacy disclosures and retention rules before public registration.
5. Original MongoDB bcrypt accounts and userId-linked reports are supported by the new server. It creates a unique email index. Resolve duplicates before migration, log in again and re-upload old shared resumes. No personal database is packaged.

## Run without Docker

Use Python 3.12 in a virtual environment, Node 24 and MongoDB 7. Copy .env.example to .env. For localhost use COOKIE_SECURE=false.

```sh
python -m pip install -r requirements.txt
npm --prefix frontend ci
npm --prefix frontend run build
python -m unittest -v test_app
python -m uvicorn server.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000. Rebuild after frontend edits. The build copies MediaPipe WebAssembly locally. Tests use a temporary database on local MongoDB or TEST_MONGODB_URL. Use a test server only.

## Verification scope

The React production build, MongoDB tests and Chromium interview flow were exercised directly. Audio testing used a synthetic sample and a local Faster Whisper base model. The browser camera feed was simulated. Speech recognition can mishear words. Automated AI tests use simulated provider responses. Docker Desktop, Render, physical devices and live API credentials require verification on the target system.
