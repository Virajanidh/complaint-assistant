"""Upload the gated model to S3 and register it, pending manual approval."""
import json, os, tarfile
import boto3

bucket, image, commit = os.environ["BUCKET"], os.environ["IMAGE"], os.environ["GITHUB_SHA"][:7]
run = os.environ["GITHUB_RUN_NUMBER"]
with tarfile.open("artifacts/model.tar.gz", "w:gz") as tar:
    tar.add("artifacts/complaint_classifier.joblib", "complaint_classifier.joblib")
s3 = boto3.client("s3")
for name in ("model.tar.gz", "evaluation.json"):
    s3.upload_file(f"artifacts/{name}", bucket, f"models/{run}/{name}")
score = json.load(open("artifacts/evaluation.json"))["macro_f1"]
package = boto3.client("sagemaker").create_model_package(
    ModelPackageGroupName="complaint-assistant",
    ModelApprovalStatus="PendingManualApproval",
    CustomerMetadataProperties={"ReleaseVersion": f"v{run}", "Commit": commit, "MacroF1": str(score)},
    InferenceSpecification={
        "Containers": [{"Image": image, "ModelDataUrl": f"s3://{bucket}/models/{run}/model.tar.gz"}],
        "SupportedContentTypes": ["application/json"],
        "SupportedResponseMIMETypes": ["application/json"]},
    ModelMetrics={"ModelQuality": {"Statistics": {
        "ContentType": "application/json", "S3Uri": f"s3://{bucket}/models/{run}/evaluation.json"}}})
line = f"Registered v{run}: {package['ModelPackageArn']}"
print(line)
with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as summary:
    summary.write(line + "\n")
