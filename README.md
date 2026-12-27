# AIHire – AI-Powered Interview Preparation Platform

![Python](https://img.shields.io/badge/Python-3.12-blue?logo=python&logoColor=white)
![React](https://img.shields.io/badge/React-Frontend-61DAFB?logo=react&logoColor=black)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)
![MongoDB](https://img.shields.io/badge/MongoDB-Database-47A248?logo=mongodb&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Containerized-2496ED?logo=docker&logoColor=white)

AIHire helps students and job seekers compare a résumé with a job description, practise a mock interview and review their answers. I built it as my final-year engineering project to explore how speech recognition, computer vision and generative AI can support interview practice.

[Features](#features) · [Architecture](#system-architecture) · [Installation](#installation) · [Model results](#machine-learning-module) · [Deployment](#deployment) · [Author](#author)

## Features

### Résumé analysis

- Upload a PDF or DOCX résumé and review an estimated ATS score with a section-by-section breakdown.
- Compare your résumé with a target role or job description. See matched skills, missing keywords and suggestions for improving project descriptions.
- Generate a tailored draft with an optional AI provider. Check each suggested claim against your actual experience.

### Mock interviews

- Generate questions based on a résumé, role and difficulty level, or enter your own questions.
- Record a spoken answer for up to 90 seconds. Review live transcript previews and correct the final transcript before submission.
- Type answers and code without granting camera or microphone access.
- Include code snippets or SQL queries alongside an explanation. AIHire reviews submitted code as text and never executes it.

### Reports and dashboard

- Review answers, code, feedback, strengths and areas for improvement.
- Track interview history, reopen reports and download PDFs.
- View estimated camera-facing time, blink count, smile frequency, head stability and audio-based speaking activity when measurements are available.
- Update profile details, change your password or delete your account.

## Technology stack

| Component | Technologies |
|---|---|
| Frontend | React, Vite, Tailwind CSS |
| Backend | Python, FastAPI |
| Database | MongoDB, PyMongo |
| AI providers | Gemini, Groq, OpenRouter |
| Machine learning | Scikit-learn, XGBoost, LightGBM, NumPy, Pandas |
| Computer vision | MediaPipe Face Landmarker |
| Speech recognition | Faster Whisper |
| Authentication | Bcrypt, HTTP-only session cookies |
| PDF export | jsPDF |
| Packaging | Docker, Docker Compose |

## System architecture

```mermaid
flowchart TD
    U[User] --> R[React frontend]
    R --> M[MediaPipe in the browser]
    M -->|Numeric summaries| F[FastAPI]
    R -->|Résumé, audio, answers and code| F
    F --> A[Résumé matching and interview engine]
    F --> W[Faster Whisper]
    F --> B[Optional local research classifier]
    A -->|With consent| P[Gemini, Groq or OpenRouter]
    F --> D[(MongoDB)]
    F -->|Results| R
    R --> E[Dashboard and PDF export]
```

FastAPI serves the React build and API from the same origin. Docker Compose runs the application and MongoDB as separate services for local development.

## Installation

Install Git and Docker Desktop. On Windows, start Docker Desktop with Linux containers enabled.

### 1. Clone the repository

```powershell
git clone https://github.com/LakshmanPillai/AI-Hire.git
cd AI-Hire
```

### 2. Create the environment file

In Windows PowerShell, run the following command to preserve any existing configuration.

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

On Linux or macOS, use this command.

```bash
cp -n .env.example .env
```

### 3. Start the application

```powershell
docker compose up -d --build --wait
docker compose ps
```

Open [AIHire on localhost](http://localhost:8001), create an account and sign in. On Windows you can also double-click **Start-Windows.cmd**.

For a quick test, upload a sample résumé, select a target role and start a text-only interview. Submit your answers and reopen the report from History. To try voice mode, use Chrome or Edge and allow access to your microphone and camera. The first spoken answer may take longer while the server downloads the speech model.

### 4. Stop the application

```powershell
docker compose down
```

The MongoDB volume stores local accounts and reports. Avoid removing the volume if you want to keep your data.

## Environment configuration

The following example shows the main settings. See [.env.example](.env.example) for model overrides. Keep API keys and database credentials out of Git.

```dotenv
MONGODB_URL=mongodb://127.0.0.1:27017
DB_NAME=aihire_db
COOKIE_SECURE=false
AI_ORDER=groq,gemini,openrouter
DAILY_PROVIDER_CAP=30
GEMINI_API_KEY=
GROQ_API_KEY=
OPENROUTER_API_KEY=
WHISPER_MODEL=base
```

Docker Compose sets the database connection and cookie settings for local use. For HTTPS deployment, set **COOKIE_SECURE** to **true** and provide a hosted database connection string.

### Generative AI integration

Add a key from [Google AI Studio](https://aistudio.google.com/apikey), [Groq Console](https://console.groq.com/keys) or [OpenRouter](https://openrouter.ai/keys) to enable cloud features.

- AIHire tries configured providers in the order specified by **AI_ORDER**. It temporarily pauses requests to unavailable providers.
- The application generates a set of interview questions in one request and reviews submitted answers together. Custom questions skip question generation.
- **DAILY_PROVIDER_CAP** limits attempts per account, per provider, per UTC day. Set it to zero to turn off cloud requests. Configure provider spending limits separately.
- Local practice includes a question bank, résumé matching and writing suggestions. Technical and communication scores remain blank when AI review is unavailable.

## Machine learning module

I used the [DAiSEE dataset from IIT Hyderabad](https://people.iith.ac.in/vineethnb/resources/daisee/index.html) to study whether facial movement features could predict four levels of observer-assigned labels in e-learning videos.

### Dataset

| Split | Usable clips | Participants |
|---|---:|---:|
| Training | 5,357 | 69 |
| Validation | 1,429 | 19 |
| Testing | 1,784 | 21 |
| **Total** | **8,570** | **109** |

The pipeline checks that participants do not appear in multiple splits. It samples four frames per second over ten-second windows and computes the mean and standard deviation of 15 MediaPipe blendshape signals. Each usable window produces 30 numerical features.

### Model selection and results

I evaluated 18 configurations per target, covering logistic regression, random forest, XGBoost and LightGBM with three class-weighting strategies. Across the four targets, the pipeline evaluated 72 configurations. It selected each model using validation macro F1, which gives equal weight to each label level.

| Target | Selected model | Test accuracy | Test macro F1 |
|---|---|---:|---:|
| Engagement | LightGBM | 52.9% | 35.0% |
| Boredom | Logistic regression | 48.1% | 32.0% |
| Confusion | Random forest | 65.6% | 28.9% |
| Frustration | LightGBM | 56.1% | 28.3% |

**Limitations.** Rare labels were difficult to predict. For example, the confusion classifier missed all 21 test clips labelled very high confusion. These results describe the DAiSEE test clips. They do not establish how an interviewee feels or how well they would perform in a job. The optional classifier is for private academic research with consent and must not be used for hiring, ranking or grading.

### Training the optional classifier

1. Review the [DAiSEE research agreement](https://people.iith.ac.in/vineethnb/resources/daisee/index.html) and obtain the dataset from the authors.
2. Extract the original clips and label files under **ml/dataset/**.
3. Start Docker Desktop and run the following commands from the project root in PowerShell.

```powershell
.\Prepare-Features.cmd
.\Train-Behavior.cmd
```

Skip the first command if you already have a compatible feature cache and baseline evaluation. The comparison script produces the following files in **results/**.

| File | Contents |
|---|---|
| candidate.json | Exported model parameters |
| evaluation.json | Per-class metrics, confusion matrices and model comparisons |
| report.pdf | Performance report |
| comparison.png | Baseline and selected model results |
| selection.png | Validation results by algorithm |
| confusion.png | Confusion matrices |
| metrics.png | Macro precision, recall and F1 |

After reviewing the results, an existing local installation can enable the research model.

```powershell
.\Enable-Research.cmd
.\Check-Behavior.cmd
```

The public repository excludes the research dataset, feature cache, trained classifier and generated reports. See [BEHAVIOR.md](BEHAVIOR.md) for detailed setup instructions.

## Project structure

| Path | Purpose |
|---|---|
| frontend/src/components/ | Reusable screens and interface elements |
| frontend/src/pages/ | Dashboard, résumé, interview and report pages |
| frontend/src/hooks/ | Interview session and recording logic |
| frontend/src/services/ | API requests, computer vision and PDF export |
| server/main.py | API routes, authentication and persistence |
| server/ai.py | Provider selection, caching and AI requests |
| server/ats_service.py | Résumé analysis |
| server/matcher_service.py | Job description matching |
| server/voice.py | Speech recognition and classifier loading |
| server/research.py | Research model inference |
| ml/train.py | Feature extraction and baseline training |
| ml/compare.py | Model comparison and selection |
| ml/charts.py | Evaluation charts and PDF generation |
| compose.yaml | Local Docker services |
| render.yaml | Render deployment configuration |

## Testing

Run the backend integration tests against the local Docker environment.

```powershell
docker compose exec app python -m unittest -v test_app
```

The tests cover authentication, account isolation, profile updates, résumé matching, interview submissions, code snippets, reports and provider fallback. The separate machine learning tests require the corresponding training dependencies. Use a dedicated test database when running tests outside Docker Compose.

## Deployment

AIHire can run as a single Docker web service on Render with MongoDB Atlas for persistent storage.

1. Connect the GitHub repository to Render and select the Docker runtime.
2. Create a dedicated MongoDB Atlas database user with read and write permissions for **aihire_db**. Restrict network access to the hosting service's outbound addresses.
3. Set **MONGODB_URL**, **DB_NAME** and **COOKIE_SECURE** in the hosting environment. Store API keys as server-side secrets.
4. On memory-constrained instances, try **WHISPER_MODEL=tiny** and test speech recognition under load.
5. Deploy and verify that **GET /health** returns the following response.

```json
{"status":"ok"}
```

Test account creation, résumé uploads, voice and text interviews, report history and PDF downloads over HTTPS before sharing the site. The standard deployment excludes the local research classifier.

## Security and privacy

- Passwords are hashed with bcrypt. The server uses HTTP-only session cookies.
- Résumés and interview reports are associated with the signed-in user.
- Video stays in the browser. The server processes audio for transcription without retaining the original recording.
- The database stores extracted résumé text, transcripts, submitted code, reports and aggregate measurements.
- Cloud processing requires user consent. Avoid including credentials or confidential information in résumés, interview answers or code.
- Removing a résumé leaves earlier reports intact. Account deletion removes the user's saved records.

## Future enhancements

- Adaptive interview difficulty based on previous sessions.
- Multilingual interview practice.
- Isolated execution environments for coding exercises.
- Personalised learning plans and long-term progress tracking.
- Research on temporal models and better handling of rare labels.

## References

- Gupta, A., D'Cunha, A., Awasthi, K., & Balasubramanian, V. (2018). [DAiSEE: Towards User Engagement Recognition in the Wild](https://arxiv.org/abs/1609.01885).
- Kamath, A., Biswas, A., & Balasubramanian, V. (2016). *A Crowdsourced Approach to Student Engagement Recognition in e-Learning Environments*. IEEE Winter Conference on Applications of Computer Vision.
- [MediaPipe](https://ai.google.dev/edge/mediapipe) · [Faster Whisper](https://github.com/SYSTRAN/faster-whisper) · [Scikit-learn](https://scikit-learn.org/) · [XGBoost](https://xgboost.readthedocs.io/) · [LightGBM](https://lightgbm.readthedocs.io/)

## Author

**Lakshman Pillai**  
B.E. in Computer Science and Engineering (Data Science)  
CMR Institute of Technology, Bengaluru  
VTU · Class of 2027

[GitHub](https://github.com/LakshmanPillai) · [LinkedIn](https://www.linkedin.com/in/lakshman-pillai-b31212290/)

