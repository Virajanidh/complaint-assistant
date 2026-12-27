# Complaint assistant: shared code

Adapted around the data from rav94/sagemaker-ai-signal-to-action-workshop (MIT licence). Written with AI help (Claude).

AWS deployment: see SETUP.md.

```mermaid
flowchart LR
  G[GitHub Actions: test, train, gate] --> E[ECR image and S3 model]
  G --> R[SageMaker Model Registry: pending]
  R --> A[Manual approval]
  A --> D[Deploy workflow]
  D --> L[Lambda with IAM-authenticated URL]
  U[Agent] -->|signed request| L
  L --> C[Classifier]
  L --> M[Mask personal data] --> F[Gemini] --> V[Validate output] --> U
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

Bedrock (needs AWS CLI credentials, or run in CloudShell):

    FM_PROVIDER=bedrock python src/assistant.py "I was charged twice"

Never commit keys. Send synthetic data only.

## Evaluation notes for the decision note
- Training: 240 template rows plus 32 hand-written rows (repeated 3 times). Test: the other 32 hand-written rows.
- Gate: macro-F1 >= 0.75 and every class recall >= 0.60.
- Latest run: macro-F1 0.87; billing recall 0.625 is the weak point.
- The billing templates were widened after billing failed on the test set, so the score is optimistic.
- 8 test cases per class is too few to predict real performance.
- Masking is pattern-based and does not catch names or addresses.
