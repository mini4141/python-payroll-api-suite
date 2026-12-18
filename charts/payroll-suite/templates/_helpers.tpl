{{- define "ps.labels" -}}
app.kubernetes.io/part-of: python-payroll-api-suite
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- end }}

{{/* Env shared by the Python services. Secret values come from env (kind) or /secrets/env (EKS). */}}
{{- define "ps.pyEnv" -}}
- { name: KAFKA_BOOTSTRAP, value: "kafka:9092" }
- { name: ES_URL, value: "http://elasticsearch:9200" }
- { name: REDIS_URL, value: "redis://redis:6379/0" }
- { name: S3_BUCKET, value: {{ .Values.aws.bucket | quote }} }
- { name: AWS_REGION, value: {{ .Values.aws.region | quote }} }
{{- if .Values.inCluster.s3 }}
- { name: S3_ENDPOINT, value: "http://s3:4566" }
- { name: AWS_ACCESS_KEY_ID, value: "test" }
- { name: AWS_SECRET_ACCESS_KEY, value: "test" }
{{- end }}
- { name: LLM_URL, value: "http://llm:8080" }
- { name: LLM_TIMEOUT_SECONDS, value: {{ .Values.llm.timeoutSeconds | quote }} }
- { name: INVOICING_GRPC, value: "invoicing:50051" }
- { name: PAYROLL_URL, value: "http://payroll:8000" }
- { name: INVOICING_URL, value: "http://invoicing:8000" }
- { name: SEARCH_URL, value: "http://search:8000" }
{{- end }}

{{/* Secrets: envFrom the chart Secret locally; on EKS an init container writes /secrets/env from Secrets Manager. */}}
{{- define "ps.secretEnvFrom" -}}
{{- if not .Values.secretsManagerId }}
envFrom:
  - secretRef: { name: payroll-suite-env }
{{- end }}
{{- end }}

{{- define "ps.secretInit" -}}
{{- if .Values.secretsManagerId }}
initContainers:
  - name: secrets
    image: public.ecr.aws/aws-cli/aws-cli:2.27.50
    command: ["sh", "-c", "aws secretsmanager get-secret-value --region {{ .Values.aws.region }} --secret-id {{ .Values.secretsManagerId }} --query SecretString --output text > /secrets/env"]
    volumeMounts: [{ name: secrets, mountPath: /secrets }]
{{- end }}
{{- end }}

{{- define "ps.secretVolume" -}}
{{- if .Values.secretsManagerId }}
- { name: secrets, emptyDir: { medium: Memory } }
{{- end }}
{{- end }}

{{- define "ps.secretMount" -}}
{{- if .Values.secretsManagerId }}
- { name: secrets, mountPath: /secrets, readOnly: true }
{{- end }}
{{- end }}

{{/* Source /secrets/env when present, then exec the real command. */}}
{{- define "ps.wrap" -}}
["sh", "-c", "if [ -f /secrets/env ]; then set -a; . /secrets/env; set +a; fi; exec \"$0\" \"$@\""]
{{- end }}
