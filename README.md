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

### 1. Model Gate Failure

The negative gate test using shuffled labels produced a macro-F1 of 0.156. The model failed the release criteria and was not saved.

![Model gate failure](evidence/01_gate_failure.png)

### 2. Unapproved Model Deployment Blocked

A model version that had not received SageMaker Model Registry approval was submitted for deployment. The deployment workflow rejected the unapproved model.

![Unapproved deployment blocked](evidence/02_unapproved_deployment1.png)

### 3. Authenticated Inference

Unauthenticated access to the Lambda endpoint returned HTTP 403 Forbidden. A valid authenticated request successfully returned the complaint classification with HTTP 200.

![Authenticated inference](evidence/03_authenticated_inference.png)

### 4. PII Masking

Sensitive information is masked before the complaint is processed by the foundation model. CloudWatch evidence shows the email address replaced with `[EMAIL]` rather than the original value.

![PII masking](evidence/04_pii_masking.png)

### 5. Foundation Model Dependency Failure

A simulated Gemini outage was tested. The classifier and routing continued to work while the foundation-model summary was reported as unavailable.

![Gemini dependency failure](evidence/05_gemini_outage.png)

### 6. Model Rollback

A newer model deployment was followed by redeployment of the previous approved model version. The health endpoint confirmed the restored model version, and a known billing complaint was successfully processed after rollback.

![Model rollback](evidence/06_rollback.png)
