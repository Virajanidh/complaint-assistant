# Complaint assistant: shared code


AWS deployment: see SETUP.md.

```mermaid
flowchart TD
  G[GitHub Actions: test, train, gate] -->|passes| E[S3 model artifact and ECR image]
  G -->|fails| X[Stop: nothing registered]
  E --> R[SageMaker Model Registry: pending]
  R -->|manual approval| D[Deploy workflow]
  D --> L[AWS Lambda with IAM authentication]
  U[Support agent] -->|signed request| L
  L --> M[Mask sensitive data]
  M --> C[Classifier: category and score]
  C --> Q{Score at least 0.40?}
  Q -->|yes| CQ[Category queue]
  Q -->|no| MR[Manual review queue]
  CQ --> F[Gemini summary and action]
  MR --> F
  F --> V{Valid and safe?}
  V -->|yes| O[Response with queue and summary]
  V -->|no, or Gemini unavailable after retry| B[Response with queue, summary unavailable]
```

## Run (Linux)
    python3 -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt
    python scripts/make_data.py
    python src/gate.py                    # should pass
    python src/gate.py --shuffle-labels   # failure test: should be rejected
    python tests/test_assistant.py

## Summaries
Gemini (create a key in Google AI Studio):

    export GEMINI_API_KEY=your-key
    python src/assistant.py "I was charged twice, email me at a@b.com"

Never commit keys. Send synthetic data only.

## Evaluation notes for the decision note
- Training: 240 template rows plus 32 hand-written rows (repeated 3 times). Test: the other 32 hand-written rows.
- Gate: macro-F1 >= 0.75 and every class recall >= 0.60.
- Latest run: macro-F1 0.87; billing recall 0.625 is the weak point.
- The billing templates were widened after billing failed on the test set, so the score is optimistic.
- 8 test cases per class is too few to predict real performance.
- Masking is pattern-based and does not catch names or addresses.
- If Gemini is unavailable, the classifier result is still returned and the summary is marked unavailable.
- Gemini output is validated before it is returned to the user.

## Evidence

- **Model gate failure:** `python src/gate.py --shuffle-labels` produced macro-F1 0.156 and the gate rejected the model.
- **Approval blocking:** deployment of an unapproved SageMaker model version was rejected by the deployment workflow.
- **Authenticated inference:** unauthenticated requests returned HTTP 403, while authenticated requests returned HTTP 200.
- **PII masking:** CloudWatch logs show sensitive email data replaced with `[EMAIL]`.
- **Foundation model failure:** simulated Gemini outage returned the classifier result while marking the summary as unavailable.
- **Rollback:** a newer deployed model was replaced by the previous approved model version; the health endpoint confirmed the restored version.
- **Safety tests:** `python3 tests/test_assistant.py` passed all 4 tests covering masking, valid output, unsafe/invalid output rejection and FM outage fallback.
