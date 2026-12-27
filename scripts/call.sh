#!/usr/bin/env bash
# Run in CloudShell. Usage: bash call.sh "complaint text"
url=$(aws cloudformation describe-stacks --stack-name complaint-assistant-app --query 'Stacks[0].Outputs[0].OutputValue' --output text)
echo "== Without credentials (should be refused)"
curl -s -w '\nHTTP %{http_code}\n' "$url"
eval "$(aws configure export-credentials --format env)"
sign=(--aws-sigv4 "aws:amz:ap-south-1:lambda" --user "$AWS_ACCESS_KEY_ID:$AWS_SECRET_ACCESS_KEY" -H "x-amz-security-token: $AWS_SESSION_TOKEN")
echo "== Health"
curl -s -w '\nHTTP %{http_code}\n' "${sign[@]}" "$url"
echo "== Complaint"
body=$(python3 -c 'import json,sys; print(json.dumps({"message": sys.argv[1]}))' "${1:-I was charged twice, email me at a@b.com}")
curl -s -w '\nHTTP %{http_code}\n' "${sign[@]}" -H 'Content-Type: application/json' -d "$body" "$url"
