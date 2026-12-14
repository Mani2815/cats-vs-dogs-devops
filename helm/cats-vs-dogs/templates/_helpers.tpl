{{/*
Expand the name of the chart.
*/}}
{{- define "cats-vs-dogs.name" -}}
{{- default .Chart.Name .Values.nameOverride | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Create a default fully qualified app name.
If release name contains chart name, use release name directly (e.g. "cats-vs-dogs").
*/}}
{{- define "cats-vs-dogs.fullname" -}}
{{- if .Values.fullnameOverride }}
{{- .Values.fullnameOverride | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- $name := default .Chart.Name .Values.nameOverride }}
{{- if contains $name .Release.Name }}
{{- .Release.Name | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- printf "%s-%s" .Release.Name $name | trunc 63 | trimSuffix "-" }}
{{- end }}
{{- end }}
{{- end }}

{{/*
Create chart name and version as used by the chart label.
*/}}
{{- define "cats-vs-dogs.chart" -}}
{{- printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Common labels
*/}}
{{- define "cats-vs-dogs.labels" -}}
helm.sh/chart: {{ include "cats-vs-dogs.chart" . }}
app: {{ include "cats-vs-dogs.name" . }}
app.kubernetes.io/name: {{ include "cats-vs-dogs.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/version: {{ .Values.config.appVersion | quote }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- end }}

{{/*
Selector labels (kept compatible with manual k8s manifests for smooth migration)
*/}}
{{- define "cats-vs-dogs.selectorLabels" -}}
app: {{ include "cats-vs-dogs.name" . }}
{{- end }}
