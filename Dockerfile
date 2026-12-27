FROM public.ecr.aws/lambda/python:3.13
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src/assistant.py src/lambda_app.py artifacts/complaint_classifier.joblib ${LAMBDA_TASK_ROOT}/
CMD ["lambda_app.handler"]
