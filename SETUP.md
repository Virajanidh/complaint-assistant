# AWS setup (about 45 minutes). Region: ap-south-1

No SageMaker compute or Bedrock is needed: GitHub Actions trains, Model Registry approves, Lambda serves, Gemini summarises.

## 1. GitHub
1. Create a repository, for example `complaint-assistant`.
2. Add file > Upload files: drag in EVERYTHING inside the unzipped folder. Press Ctrl+H first so `.github` is visible. Commit to `main`.

## 2. AWS (CloudShell)
Actions > Upload file > `infra/setup.yaml`, then (change the two names):

    aws cloudformation deploy --stack-name complaint-assistant-setup --template-file setup.yaml \
      --capabilities CAPABILITY_NAMED_IAM --parameter-overrides GitHubOwner=YOUR_USERNAME GitHubRepo=complaint-assistant
    aws cloudformation describe-stacks --stack-name complaint-assistant-setup --query 'Stacks[0].Outputs[0].OutputValue' --output text

## 3. GitHub settings
Settings > Secrets and variables > Actions:
- Variables: `AWS_ROLE_ARN` = the value printed above
- Secrets: `GEMINI_API_KEY` = your key

## 4. Train, approve, deploy
1. Actions > Train and register > Run workflow. Copy the ARN from the run summary.
2. CloudShell:

        aws sagemaker update-model-package --model-package-arn 'ARN' --model-approval-status Approved

3. Actions > Deploy approved model > Run workflow, paste the ARN.
4. CloudShell: upload `scripts/call.sh`, then `bash call.sh`.

## 5. Evidence for marks
- Approval blocking: deploy an ARN before approving it (the run fails).
- Gate failure: on your laptop, `python src/gate.py --shuffle-labels`.
- Dependency failure: deploy with `simulate_fm_outage` ticked, call, then deploy again unticked.
- Rollback: run Train twice and approve both. Deploy the new ARN, then deploy the old ARN. Health shows the version.
- Masking: CloudWatch > Log groups > /aws/lambda/complaint-assistant.

## 6. Clean up (after the video)

    aws cloudformation delete-stack --stack-name complaint-assistant-app
    for arn in $(aws sagemaker list-model-packages --model-package-group-name complaint-assistant --query 'ModelPackageSummaryList[].ModelPackageArn' --output text); do aws sagemaker delete-model-package --model-package-name "$arn"; done
    aws s3 rm s3://complaint-assistant-$(aws sts get-caller-identity --query Account --output text)-ap-south-1 --recursive
    aws cloudformation delete-stack --stack-name complaint-assistant-setup
