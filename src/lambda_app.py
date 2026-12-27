"""AWS Lambda handler behind an IAM-authenticated function URL."""
import base64, json, os
from pathlib import Path
import joblib
from assistant import call_bedrock, call_gemini, handle

MODEL = joblib.load(Path(__file__).parent / "complaint_classifier.joblib")
VERSION = os.getenv("MODEL_VERSION", "unknown")

def reply(status, body):
    return {"statusCode": status, "headers": {"Content-Type": "application/json"}, "body": json.dumps(body)}

def handler(event, _context):
    if event.get("requestContext", {}).get("http", {}).get("method") == "GET":
        return reply(200, {"status": "ok", "modelVersion": VERSION})
    try:
        body = event.get("body") or ""
        if event.get("isBase64Encoded"):
            body = base64.b64decode(body).decode()
        payload = json.loads(body)
        call = call_bedrock if os.getenv("FM_PROVIDER") == "bedrock" else call_gemini
        result = handle(payload.get("message") if isinstance(payload, dict) else None, MODEL, call)
    except ValueError as error:
        return reply(400, {"error": str(error)})
    # Log the masked text only, never the original complaint.
    print(json.dumps({"modelVersion": VERSION, **result}))
    return reply(200, {**result, "modelVersion": VERSION})
