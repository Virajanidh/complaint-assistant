# Technical Decision Note — Complaint Assistant

## 1. Architecture and Implementation Decisions

The Complaint Assistant uses GitHub Actions for testing, training and model evaluation. A successful model is stored in S3, packaged as an ECR image and registered in the Amazon SageMaker Model Registry. A separate deployment workflow requires explicit model approval before deploying the model to an AWS Lambda function with IAM-authenticated access.

The Lambda function masks sensitive information, then classifies and routes the complaint. Only the masked text is sent to Gemini. Predictions with confidence below 0.40 go to manual review.

My new AWS account had a quota of 0 for the SageMaker training machines I checked and for Bedrock Nova Lite. I therefore train in GitHub Actions, serve with Lambda and use Gemini. The trade-off is that masked text leaves AWS, so only synthetic data is used.

## 2. Model Registration and Release Criteria

The release gate requires:

- Macro-F1 >= 0.75
- Recall >= 0.60 for every complaint category

The successful model achieved a macro-F1 of 0.871, with recalls of 0.625 for billing, 1.000 for delivery, 0.875 for service and 1.000 for technical.

A shuffled-label test produced a macro-F1 of 0.156 and was rejected. An unapproved model was also tested and the deployment workflow correctly blocked it.

Macro-F1 treats all categories equally, and the per-category minimum stops one weak queue being hidden by the others. The test set is 32 hand-written workshop complaints, 8 per category, so one error changes recall by 0.125. I added billing training examples after billing failed this test, so the scores are optimistic.

## 3. Foundation Model Safety Controls

Sensitive information is masked before text is sent to Gemini. Pattern-based masking covers emails, phone numbers, NIC-like identifiers, credit-card numbers and passwords. Pattern-based masking does not catch names or addresses.

Gemini output is validated before being returned. Invalid JSON, invalid urgency values, password-requesting actions and any URL are rejected. Gemini safety settings are also enabled.

The implementation uses synthetic data and does not commit API keys to the repository.

## 4. Failure Handling

Gemini is treated as an additional dependency rather than a requirement for core complaint routing. Each call has a 10-second timeout and is tried twice.

If Gemini is unavailable, times out or produces blocked/invalid output, the classifier result is still returned and the summary is reported as unavailable. I tested failure with a non-existent model name.

## 5. Rollback Strategy

Model versions are maintained through the SageMaker Model Registry. Rollback is performed by redeploying a previously approved model version through the deployment workflow.

I verify rollback by checking the health endpoint's reported model version and sending a known billing complaint. The newer deployment was rolled back to the previous model version, and inference continued to work.
