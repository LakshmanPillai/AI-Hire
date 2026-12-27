# AIHire Classic 1.4 · Local model comparison

## Upgrade from 1.3 on Windows

1. Keep your original AIHire-Classic-1.3 directory in place. Leave the DAiSEE videos, labels, evaluation.json and .features-v1 cache together. Extract 1.4 to a separate directory.
2. Open Docker Desktop. Inside the extracted 1.4 folder containing compose.yaml, double-click Train-Behavior.cmd or run the PowerShell command below. The script looks for the nested 1.3 folder in Downloads. If 1.4 lacks a local .env, it copies your 1.3 .env when available. Keep both private.
3. The initial image build needs internet. The training container runs offline with read-only access to the old dataset. It checks filenames, sizes, modification times, participant separation and counts before comparison. It reads cached features without decoding videos. Missing or mismatched cached features stop the run. Use the unmodified original folder if this happens.
4. Progress appears in the terminal. After completion, results/report.pdf opens. Four PNG figures, results/evaluation.json and results/candidate.json are in the same directory. Rerunning replaces the 1.4 results. Close the PDF before rerunning. The previous app and 1.3 results remain unchanged during comparison.

```powershell
.\Train-Behavior.cmd
```

For a different source location, pass the 1.3 project folder containing compose.yaml.

```powershell
.\Train-Behavior.cmd "D:\Projects\AIHire-Classic-1.3"
```

## Reading the comparison

The trainer fits 18 candidates per behaviour using four algorithms. Logistic regression tests three regularization settings. Random forest, XGBoost and LightGBM each use one fixed configuration. Each is evaluated with equal sample weights, inverse class frequency and its square root. Each model uses the same 30 cached features. Sequence information was discarded during 1.3 extraction and cannot be recovered from the cache.

For each behaviour, the candidate with the highest validation macro F1 wins. Exact ties keep the first candidate. The trainer checks that exported JSON and native predictions agree before publishing results. It compares test accuracy and macro F1 with the original results and the most common training label. Positive delta_f1 means an increase over 1.3. An improvement is not guaranteed. The test split has been seen in the 1.3 report and cannot serve as an independent replication.

Review false positives and rare classes in the confusion matrices. If performance is weak, leave the feature off. Results apply to labelled e-learning clips. They do not validate whole-interview estimates. Use only for private research with consent. Never use these estimates for ranking, hiring or grading.

## Optional activation

After reviewing the report, run .\Enable-Research.cmd in the new folder for private research. This copies the local candidate into ml/active, rebuilds the Classic app on port 8001 and reuses aihire-classic_data. It requires an existing volume and .env. Refresh your browser and start a new camera interview. Older reports are unchanged. To disable, move ml/active/research.json outside the folder and run docker compose restart app. Never publish your .env, research model, cache or dataset.

## First-time research setup only

If starting without version 1.3, obtain the original data under the research agreement at https://people.iith.ac.in/vineethnb/resources/daisee/index.html. Extract all videos and TrainLabels.csv, ValidationLabels.csv and TestLabels.csv under ml/dataset. Run Prepare-Features.cmd once to create the cache and baseline, then Train-Behavior.cmd. Existing 1.3 users should skip Prepare-Features.cmd.

## Feature and prediction details

The comparison entry point is ml/compare.py. Baseline extraction uses ml/train.py. The older scripts in ml/training are retained only for reference. The new trainer verifies that the first six digits of the DAiSEE clip IDs identify disjoint participant groups across the official splits. It samples four frames per second over ten seconds, accepting at least twenty usable observations. It computes means and population standard deviations of 15 MediaPipe blendshapes. The browser uses the same task file and summary calculation with video tracking. Offline extraction detects each sampled frame independently. Live tracking, lighting, camera angle and speaking can change these values.

The local JSON export stores numeric coefficients or trees. The server averages class probabilities across up to 360 complete windows and selects the highest per label. Only the number of windows and the estimates persist alongside normal report measurements. Interview video stays in the browser. Numeric summaries go to the app server when research mode is active.

DAiSEE labels describe observers' impressions in an e-learning setting. They cannot establish a person's feelings, ability or suitability for employment. Never use this experiment for hiring, ranking or grading. The four outputs are separate from interview scores. Any participant must understand and consent to the experiment.

## References

- Gupta, D'Cunha, Awasthi and Balasubramanian, DAiSEE: Towards User Engagement Recognition in the Wild, arXiv:1609.01885.
- Kamath, Biswas and Balasubramanian, A Crowdsourced Approach to Student Engagement Recognition in e-Learning Environments, WACV 2016.
